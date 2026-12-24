"""Send hand data from Python to the 3D scene in the browser.

Two small servers run in background threads:
    * a web server (port 8000) that serves the page in the scene/ folder
    * a WebSocket server (port 8765) that pushes one JSON message per frame

Both only listen on 127.0.0.1, so nothing outside this computer can connect.
"""
import asyncio
import functools
import http.server
import json
import math
import os
import threading

from websockets.asyncio.server import broadcast, serve

INDEX_MCP = 5      # knuckle of the index finger: it stays still while pinching
WRIST = 0
MIDDLE_MCP = 9

HOST = "127.0.0.1"
WEB_PORT = 8000
WS_PORT = 8765
WEB_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "scene")


def make_message(gesture, norm, aspect=4 / 3, mode=None):
    """Build the small dictionary that is sent to the browser for one frame.

    gesture : stable gesture name, or None / "no hand"
    norm    : 21 landmarks as 0-1 fractions of the (mirrored) image, or None
    aspect  : image width / height, so 'size' is measured in equal units
    mode    : optional. "desktop" tells the page the cube is not being controlled

    x, y  : where the index knuckle is in the image (0-1, mirrored)
    size  : hand size (wrist to middle knuckle). It grows when the hand moves
            closer to the camera, which the scene uses as depth.
    """
    if norm is None or gesture in (None, "no hand"):
        message = {"hand": False, "gesture": "no hand"}
        if mode:
            message["mode"] = mode
        return message
    dx = (norm[MIDDLE_MCP][0] - norm[WRIST][0]) * aspect
    dy = norm[MIDDLE_MCP][1] - norm[WRIST][1]
    message = {
        "hand": True,
        "gesture": gesture,
        "x": round(norm[INDEX_MCP][0], 4),
        "y": round(norm[INDEX_MCP][1], 4),
        "size": round(math.hypot(dx, dy), 4),
    }
    if mode:
        message["mode"] = mode
    return message


class _QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):       # keep the terminal clean
        pass


class SceneServer:
    def __init__(self, web_port=WEB_PORT, ws_port=WS_PORT, web_dir=WEB_DIR):
        self.web_port = web_port
        self.ws_port = ws_port
        self.web_dir = web_dir
        self._clients = set()
        self._loop = None
        self._ws_server = None
        self._http = None
        self._ready = threading.Event()
        self._error = None

    @property
    def url(self):
        return f"http://{HOST}:{self.web_port}/"

    def client_count(self):
        return len(self._clients)

    # ----- start / stop -------------------------------------------------
    def start(self):
        """Start both servers. Raises OSError if a port is already in use."""
        handler = functools.partial(_QuietHandler, directory=self.web_dir)
        self._http = http.server.ThreadingHTTPServer((HOST, self.web_port), handler)
        threading.Thread(target=self._http.serve_forever, daemon=True).start()

        threading.Thread(target=self._run_ws, daemon=True).start()
        self._ready.wait(timeout=5)
        if self._error:
            self._http.shutdown()
            raise self._error

    def stop(self):
        if self._http:
            self._http.shutdown()
            self._http.server_close()
        if self._loop and self._ws_server:
            done = asyncio.run_coroutine_threadsafe(self._stop_ws(), self._loop)
            try:
                done.result(timeout=3)
            except Exception:
                pass
            self._loop.call_soon_threadsafe(self._loop.stop)

    # ----- sending ------------------------------------------------------
    def send(self, message):
        """Send one message to every connected browser. Safe to call from
        the camera loop (a different thread)."""
        if not self._clients or self._loop is None:
            return
        text = json.dumps(message)
        self._loop.call_soon_threadsafe(broadcast, set(self._clients), text)

    # ----- websocket thread --------------------------------------------
    def _run_ws(self):
        self._loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self._loop)
        try:
            self._ws_server = self._loop.run_until_complete(self._start_ws())
        except OSError as error:
            self._error = error
            self._ready.set()
            return
        self._ready.set()
        self._loop.run_forever()

    async def _stop_ws(self):
        self._ws_server.close()
        await self._ws_server.wait_closed()

    async def _start_ws(self):
        # serve() must be created while the event loop is running
        return await serve(self._handler, HOST, self.ws_port)

    async def _handler(self, websocket):
        self._clients.add(websocket)
        try:
            async for _ in websocket:       # the browser sends nothing; just wait
                pass
        finally:
            self._clients.discard(websocket)
