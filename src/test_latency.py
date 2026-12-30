from __future__ import annotations

import argparse
import asyncio
import json
import statistics
import time
from typing import List

import numpy as np
import websockets

from src.gesture_recognizer import GestureResult
from src.ws_server import ActionMapper, GestureWebSocketServer


def _make_pts(cx: float, cy: float, palm: float = 120.0) -> np.ndarray:
    pts = np.zeros((21, 2), dtype=np.float32)
    pts[0] = [cx, cy + palm * 0.5]
    pts[9] = [cx, cy - palm * 0.5]
    pts[4] = [cx - 5.0, cy]
    pts[8] = [cx + 5.0, cy]
    return pts


async def run_sim_test(host: str, port: int) -> None:
    server = GestureWebSocketServer(host=host, port=port)
    server.start()
    mapper = ActionMapper()

    # Scripted sequence covering every mapped event
    sequence = [
        ("POINTING",  640, 360, 120, False),
        ("PINCH",     640, 360, 120, True),
        ("PINCH",     700, 340, 132, False),
        ("NONE",      700, 340, 132, False),
        ("OPEN_PALM", 640, 360, 120, True),
        ("OPEN_PALM", 720, 380, 120, False),
        ("PEACE_SIGN", 640, 360, 120, True),
        ("PEACE_SIGN", 640, 300, 120, False),
        ("THUMBS_UP", 640, 360, 120, True),
    ]

    received_actions: List[str] = []
    one_way_ms: List[float] = []
    rtt_ms: List[float] = []

    try:
        async with websockets.connect(f"ws://{host}:{port}") as ws:
            # 1. Verify all gesture-to-action transitions
            for gesture, x, y, palm, triggered in sequence:
                res = GestureResult(
                    gesture=gesture,
                    state="CONFIRMED" if gesture != "NONE" else "IDLE",
                    confidence=0.92 if gesture != "NONE" else 0.0,
                    just_triggered=triggered,
                    smoothed_pts=_make_pts(x, y, palm),
                    metrics={"palm_scale": float(palm)},
                )
                payload = mapper.map(res, 1280, 720)
                server.publish(payload)

                raw = await asyncio.wait_for(ws.recv(), timeout=1.0)
                t_recv = time.perf_counter() * 1000.0
                msg = json.loads(raw)
                received_actions.append(msg["action"])
                one_way_ms.append(max(0.0, t_recv - msg["t_py"]))

            # 2. Measure 50 WebSocket ping/pong round-trips
            for _ in range(50):
                t0 = time.perf_counter() * 1000.0
                await ws.send(json.dumps({"type": "ping", "t": t0}))
                pong = json.loads(await asyncio.wait_for(ws.recv(), timeout=1.0))
                if pong.get("type") == "pong":
                    rtt_ms.append(time.perf_counter() * 1000.0 - t0)
    finally:
        server.stop()

    expected = [
        "POINT_MOVE",
        "GRAB_START",
        "GRAB_MOVE",
        "GRAB_END",
        "ROTATE_START",
        "ROTATE_MOVE",
        "SCALE_START",
        "SCALE_MOVE",
        "FINALIZE",
    ]

    assert received_actions == expected, f"Mismatch!\nGot:      {received_actions}\nExpected: {expected}"

    rtt_sorted = sorted(rtt_ms)
    p95 = rtt_sorted[int(0.95 * (len(rtt_sorted) - 1))]
    print("[PASS] All 9 gesture-to-3D lifecycle events verified in order.")
    print(f"One-way publish latency | avg: {statistics.mean(one_way_ms):.2f} ms | max: {max(one_way_ms):.2f} ms")
    print(
        f"WebSocket RTT (50 pings)| min: {min(rtt_ms):.2f} ms | "
        f"avg: {statistics.mean(rtt_ms):.2f} ms | p95: {p95:.2f} ms | max: {max(rtt_ms):.2f} ms"
    )


async def run_live_benchmark(host: str, port: int, seconds: float) -> None:
    uri = f"ws://{host}:{port}"
    print(f"Connecting to live stream at {uri} for {seconds:.0f}s...")
    timestamps: List[float] = []
    rtts: List[float] = []
    actions_seen = set()

    async with websockets.connect(uri) as ws:
        deadline = time.perf_counter() + seconds
        next_ping = time.perf_counter()

        while time.perf_counter() < deadline:
            if time.perf_counter() >= next_ping:
                await ws.send(json.dumps({"type": "ping", "t": time.perf_counter() * 1000.0}))
                next_ping = time.perf_counter() + 0.25

            try:
                raw = await asyncio.wait_for(ws.recv(), timeout=0.5)
            except asyncio.TimeoutError:
                continue

            msg = json.loads(raw)
            if msg.get("type") == "pong":
                rtts.append(time.perf_counter() * 1000.0 - float(msg["t"]))
            elif msg.get("type") == "gesture_frame":
                timestamps.append(time.perf_counter() * 1000.0)
                actions_seen.add(msg["action"])

    if len(timestamps) < 2:
        print("No frames received. Make sure `python -m src.main` is running.")
        return

    intervals = [timestamps[i] - timestamps[i - 1] for i in range(1, len(timestamps))]
    hz = len(timestamps) / seconds
    print(f"Received {len(timestamps)} frames ({hz:.1f} Hz) | Actions seen: {sorted(actions_seen)}")
    print(f"Frame interval | avg: {statistics.mean(intervals):.1f} ms | jitter (stdev): {statistics.stdev(intervals):.1f} ms")
    if rtts:
        print(f"Live WS RTT    | avg: {statistics.mean(rtts):.2f} ms | max: {max(rtts):.2f} ms")


def main() -> None:
    parser = argparse.ArgumentParser(description="Week 3 gesture WebSocket test harness")
    parser.add_argument("--live", action="store_true", help="Benchmark a running src.main server")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--seconds", type=float, default=5.0)
    args = parser.parse_args()

    if args.live:
        asyncio.run(run_live_benchmark("127.0.0.1", args.port, args.seconds))
    else:
        asyncio.run(run_sim_test("127.0.0.1", 8766))


if __name__ == "__main__":
    main()