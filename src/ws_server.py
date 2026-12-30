from __future__ import annotations

import asyncio
import json
import threading
import time
from typing import Any, Dict, Optional, Set, Tuple

import websockets

from src.gesture_recognizer import GestureResult


class ActionMapper:
    """Maps stabilized Week 2 GestureResult frames into clutch-based 3D events."""

    def __init__(self) -> None:
        self._prev_gesture: str = "NONE"
        self._prev_pos: Optional[Tuple[float, float]] = None
        self._prev_palm: Optional[float] = None
        self._seq: int = 0

    def _extract_anchor(
        self, result: GestureResult, frame_w: int, frame_h: int
    ) -> Tuple[float, float, float]:
        """Return normalized (x, y, palm_scale) in [0, 1] space."""
        if result.smoothed_pts is None:
            return 0.5, 0.5, 0.0

        pts = result.smoothed_pts
        w = max(float(frame_w), 1.0)
        h = max(float(frame_h), 1.0)

        if result.gesture == "POINTING":
            x, y = float(pts[8][0] / w), float(pts[8][1] / h)
        elif result.gesture == "PINCH":
            x = float((pts[4][0] + pts[8][0]) * 0.5 / w)
            y = float((pts[4][1] + pts[8][1]) * 0.5 / h)
        else:
            x = float((pts[0][0] + pts[9][0]) * 0.5 / w)
            y = float((pts[0][1] + pts[9][1]) * 0.5 / h)

        palm_norm = float(result.metrics.get("palm_scale", 0.0) / max(w, h))
        return (
            min(max(x, 0.0), 1.0),
            min(max(y, 0.0), 1.0),
            palm_norm,
        )

    def map(self, result: GestureResult, frame_w: int, frame_h: int) -> Dict[str, Any]:
        self._seq += 1
        cx, cy, palm = self._extract_anchor(result, frame_w, frame_h)
        active = result.gesture if result.state == "CONFIRMED" else "NONE"

        action = "IDLE"
        dx = dy = dz = 0.0

        # Release grab cleanly whenever leaving PINCH
        if self._prev_gesture == "PINCH" and active != "PINCH":
            action = "GRAB_END"
        elif active == "POINTING":
            action = "POINT_MOVE"
        elif active == "PINCH":
            if self._prev_gesture != "PINCH":
                action = "GRAB_START"
            else:
                action = "GRAB_MOVE"
                if self._prev_pos is not None and self._prev_palm is not None:
                    dx = cx - self._prev_pos[0]
                    dy = cy - self._prev_pos[1]
                    dz = palm - self._prev_palm
        elif active == "OPEN_PALM":
            if self._prev_gesture != "OPEN_PALM":
                action = "ROTATE_START"
            else:
                action = "ROTATE_MOVE"
                if self._prev_pos is not None:
                    dx = cx - self._prev_pos[0]
                    dy = cy - self._prev_pos[1]
        elif active == "PEACE_SIGN":
            if self._prev_gesture != "PEACE_SIGN":
                action = "SCALE_START"
            else:
                action = "SCALE_MOVE"
                if self._prev_pos is not None:
                    dy = cy - self._prev_pos[1]
        elif active == "THUMBS_UP" and result.just_triggered:
            action = "FINALIZE"

        if active != "NONE":
            self._prev_pos = (cx, cy)
            self._prev_palm = palm
        else:
            self._prev_pos = None
            self._prev_palm = None

        self._prev_gesture = active

        return {
            "type": "gesture_frame",
            "seq": self._seq,
            "t_py": round(time.perf_counter() * 1000.0, 3),
            "gesture": active,
            "state": result.state,
            "confidence": round(result.confidence, 3),
            "action": action,
            "cursor": {"x": round(cx, 4), "y": round(cy, 4)},
            "delta": {"dx": round(dx, 5), "dy": round(dy, 5), "dz": round(dz, 5)},
        }


class GestureWebSocketServer:
    """Non-blocking WebSocket broadcaster running on a background daemon thread."""

    def __init__(self, host: str = "127.0.0.1", port: int = 8765) -> None:
        self.host = host
        self.port = port
        self._clients: Set[Any] = set()
        self._loop: Optional[asyncio.AbstractEventLoop] = None
        self._server: Any = None
        self._thread: Optional[threading.Thread] = None
        self._ready = threading.Event()
        self.last_rtt_ms: float = 0.0

    @property
    def client_count(self) -> int:
        return len(self._clients)

    async def _handler(self, websocket: Any, *args: Any) -> None:
        self._clients.add(websocket)
        try:
            async for raw in websocket:
                try:
                    data = json.loads(raw)
                except (json.JSONDecodeError, TypeError):
                    continue

                msg_type = data.get("type")
                if msg_type == "ack" and "t_py" in data:
                    self.last_rtt_ms = max(
                        0.0, time.perf_counter() * 1000.0 - float(data["t_py"])
                    )
                elif msg_type == "ping":
                    await websocket.send(
                        json.dumps({"type": "pong", "t": data.get("t", 0.0)})
                    )
        except Exception:
            pass
        finally:
            self._clients.discard(websocket)

    async def _broadcast(self, message: str) -> None:
        if not self._clients:
            return
        await asyncio.gather(
            *(ws.send(message) for ws in list(self._clients)),
            return_exceptions=True,
        )

    def _run_loop(self) -> None:
        self._loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self._loop)

        async def _serve() -> None:
            self._server = await websockets.serve(self._handler, self.host, self.port)
            self._ready.set()

        self._loop.run_until_complete(_serve())
        try:
            self._loop.run_forever()
        finally:
            if self._server is not None:
                self._server.close()
                self._loop.run_until_complete(self._server.wait_closed())
            pending = asyncio.all_tasks(self._loop)
            for task in pending:
                task.cancel()
            if pending:
                self._loop.run_until_complete(
                    asyncio.gather(*pending, return_exceptions=True)
                )
            self._loop.close()

    def start(self) -> None:
        self._thread = threading.Thread(target=self._run_loop, daemon=True)
        self._thread.start()
        self._ready.wait(timeout=3.0)

    def publish(self, payload: Dict[str, Any]) -> None:
        if self._loop is None or not self._clients or self._loop.is_closed():
            return
        message = json.dumps(payload, separators=(",", ":"))
        self._loop.call_soon_threadsafe(
            lambda: asyncio.create_task(self._broadcast(message))
        )

    def stop(self) -> None:
        if self._loop is not None and not self._loop.is_closed():
            self._loop.call_soon_threadsafe(self._loop.stop)
        if self._thread is not None:
            self._thread.join(timeout=2.0)