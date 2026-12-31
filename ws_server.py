"""WebSocket server that sends gesture data to the Three.js page.

It runs in a background thread, so the webcam loop is never blocked.
"""
import asyncio
import json
import threading

from websockets.asyncio.server import broadcast, serve


class GestureServer:
    def __init__(self, host="localhost", port=8765):
        self.host = host
        self.port = port
        self._clients = set()
        self._loop = asyncio.new_event_loop()
        self._thread = threading.Thread(target=self._run, daemon=True)

    def start(self):
        self._thread.start()
        print(f"WebSocket server running on ws://{self.host}:{self.port}")

    def _run(self):
        asyncio.set_event_loop(self._loop)
        try:
            self._loop.run_until_complete(self._serve())
        except OSError as error:
            print(f"Could not start the WebSocket server: {error}")
            print(f"Is another program already using port {self.port}?")

    async def _serve(self):
        async with serve(self._handler, self.host, self.port):
            await asyncio.get_running_loop().create_future()  # run forever

    async def _handler(self, websocket):
        self._clients.add(websocket)
        try:
            await websocket.wait_closed()
        finally:
            self._clients.discard(websocket)

    def broadcast(self, data):
        """Send a dict as JSON to every connected browser. Safe to call from any thread."""
        message = json.dumps(data)
        self._loop.call_soon_threadsafe(broadcast, self._clients, message)
