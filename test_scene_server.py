"""Tests for scene_server.py. Run:  python test_scene_server.py"""
import asyncio
import json
import urllib.request

from websockets.asyncio.client import connect

from scene_server import SceneServer, make_message

PORTS = dict(web_port=18000, ws_port=18765)


def landmarks():
    pts = [(0.5, 0.5, 0.0)] * 21
    pts[0] = (0.50, 0.80, 0.0)      # wrist
    pts[5] = (0.40, 0.55, 0.0)      # index knuckle
    pts[9] = (0.50, 0.50, 0.0)      # middle knuckle
    return pts


def test_message_has_knuckle_position_and_hand_size():
    m = make_message("pinch", landmarks())
    assert m["hand"] is True and m["gesture"] == "pinch"
    assert (m["x"], m["y"]) == (0.4, 0.55)
    assert abs(m["size"] - 0.3) < 1e-6          # wrist to middle knuckle, straight up


def test_message_for_no_hand():
    assert make_message("no hand", None) == {"hand": False, "gesture": "no hand"}
    assert make_message(None, landmarks()) == {"hand": False, "gesture": "no hand"}


def test_message_can_carry_the_mode():
    assert make_message(None, None, mode="desktop") == {"hand": False, "gesture": "no hand", "mode": "desktop"}
    assert make_message("peace", landmarks(), mode="scene")["mode"] == "scene"
    assert "mode" not in make_message("peace", landmarks())


def test_hand_size_grows_when_the_hand_comes_closer():
    near = landmarks()
    near[0], near[9] = (0.5, 0.95, 0.0), (0.5, 0.35, 0.0)
    assert make_message("open_palm", near)["size"] > make_message("open_palm", landmarks())["size"]


def test_server_serves_the_page_and_pushes_messages():
    server = SceneServer(**PORTS)
    server.start()
    try:
        page = urllib.request.urlopen(server.url, timeout=3).read().decode()
        assert "<html" in page.lower()

        async def client():
            async with connect(f"ws://127.0.0.1:{PORTS['ws_port']}") as ws:
                for _ in range(50):                     # wait until the server has registered us
                    if server.client_count():
                        break
                    await asyncio.sleep(0.02)
                assert server.client_count() == 1
                server.send({"hand": True, "gesture": "peace", "x": 0.1, "y": 0.2, "size": 0.3})
                return json.loads(await asyncio.wait_for(ws.recv(), 3))

        got = asyncio.run(client())
        assert got["gesture"] == "peace" and got["x"] == 0.1
    finally:
        server.stop()


def test_sending_with_nobody_connected_is_harmless():
    server = SceneServer(web_port=18001, ws_port=18766)
    server.start()
    try:
        server.send({"hand": False})
    finally:
        server.stop()


def test_a_busy_port_gives_a_clear_error():
    first = SceneServer(web_port=18002, ws_port=18767)
    first.start()
    try:
        second = SceneServer(web_port=18003, ws_port=18767)   # same WebSocket port
        try:
            second.start()
            raise AssertionError("expected OSError")
        except OSError:
            pass
    finally:
        first.stop()


if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for t in tests:
        t()
        print("ok  ", t.__name__)
    print(f"\nAll {len(tests)} tests passed.")
