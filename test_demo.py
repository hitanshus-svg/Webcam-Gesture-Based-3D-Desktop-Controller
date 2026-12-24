"""Tests for the combined demo (demo.py), using fake trackers, a fake mouse and a fake server.
Run:  python test_demo.py"""
import numpy as np

import demo
from demo import DESKTOP, SCENE, Demo
from gestures import FIST, PEACE, PINCH, POINTING
from test_actions import FakeBackend
from test_gestures import hand


class FakeServer:
    url = "http://127.0.0.1:8000/"

    def __init__(self):
        self.sent = []

    def send(self, message):
        self.sent.append(message)


class FakeTracker:
    """Pretends to find a hand with the given landmarks."""

    def __init__(self, norm):
        self.norm = norm

    def find_hands(self, frame):
        return object()

    def draw(self, frame, results):
        pass

    def get_world_landmarks(self, results):
        return self.norm

    def get_norm_landmarks(self, results):
        return self.norm


FRAME = np.zeros((480, 640, 3), dtype=np.uint8)


def make(readings, norm=None, start_mode=DESKTOP):
    """A demo whose classifier returns the given gestures, one per frame."""
    norm = norm or hand(0.9)
    backend, server, opened = FakeBackend(), FakeServer(), []
    sequence = iter(readings)
    demo.classify_gesture = lambda *args: next(sequence)
    d = Demo(server, backend, FakeTracker(norm), FakeTracker(norm), start_mode=start_mode,
             open_page=opened.append)
    return d, backend, server, opened


def run(d, gesture_count, start=0.0, step=0.05):
    """Feed frames; returns the time after the last one."""
    now = start
    for _ in range(gesture_count):
        d.process(FRAME, now)
        now += step
    return now


def test_desktop_mode_controls_the_desktop_only_when_armed():
    d, backend, server, _ = make([PEACE] * 30)
    run(d, 10)
    assert backend.calls == []                       # starts disarmed
    d.handle_key(ord("a"))
    run(d, 15, start=1.0)
    assert ("press", "right") in backend.calls


def test_desktop_mode_tells_the_page_and_does_not_move_the_cube():
    d, _, server, _ = make([PEACE] * 5)
    run(d, 5)
    assert server.sent and all(m.get("mode") == "desktop" and m["hand"] is False for m in server.sent)


def test_scene_mode_streams_gestures_and_leaves_the_mouse_alone():
    d, backend, server, _ = make([PEACE] * 40)
    d.handle_key(ord("a"))                            # armed in desktop mode ...
    d.handle_key(ord("m"))                            # ... then switch to the scene
    assert d.mode == SCENE and not d.controller.armed
    run(d, 30)
    assert backend.calls == [] or all(c[0] == "up" for c in backend.calls)
    assert server.sent[-1]["gesture"] == "peace" and "mode" not in server.sent[-1]


def test_switching_lets_go_of_the_mouse():
    d, backend, _, _ = make([PINCH] * 40)
    d.handle_key(ord("a"))
    run(d, 10)
    assert ("down",) in backend.calls and ("up",) not in backend.calls
    d.handle_key(ord("m"))
    assert ("up",) in backend.calls


def test_arm_key_does_nothing_in_scene_mode_and_desktop_restarts_disarmed():
    d, _, _, _ = make([POINTING] * 5, start_mode=SCENE)
    d.handle_key(ord("a"))
    assert not d.controller.armed
    d.handle_key(ord("m"))
    assert d.mode == DESKTOP and not d.controller.armed


def test_the_page_opens_once_and_only_when_the_scene_is_first_used():
    d, _, _, opened = make([FIST] * 5)
    assert opened == []
    d.handle_key(ord("m")); d.handle_key(ord("m")); d.handle_key(ord("m"))
    assert opened == [FakeServer.url]


def test_starting_in_scene_mode_opens_the_page_at_once():
    _, _, _, opened = make([FIST], start_mode=SCENE)
    assert opened == [FakeServer.url]


def test_held_pinch_rule_is_used_in_scene_mode_but_not_in_desktop_mode():
    touching = hand(0.10)                             # thumb and index tips touching
    # scene: pinch, pinch, pinch, then fist readings with the tips still touching -> still a pinch
    d, _, server, _ = make([PINCH] * 6 + [FIST] * 8, norm=touching, start_mode=SCENE)
    run(d, 14)
    assert server.sent[-1]["gesture"] == "pinch"
    # desktop: the same readings stay a fist (the desktop controller is unchanged)
    d, _, _, _ = make([PINCH] * 6 + [FIST] * 8, norm=touching)
    run(d, 14)
    assert d.stable == "fist"


def test_each_mode_uses_its_own_tracker():
    norm = hand(0.9)
    calls = []
    d, _, _, _ = make([FIST] * 4, norm=norm)
    d.trackers = {DESKTOP: FakeTracker(norm), SCENE: FakeTracker(norm)}
    d.trackers[DESKTOP].find_hands = lambda f: calls.append("desktop")
    d.trackers[SCENE].find_hands = lambda f: calls.append("scene")
    run(d, 1)
    d.handle_key(ord("m"))
    run(d, 1)
    assert calls == ["desktop", "scene"]


def test_q_quits_and_other_keys_do_not():
    d, _, _, _ = make([FIST])
    assert d.handle_key(ord("q")) is True
    assert d.handle_key(ord("x")) is False


if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for t in tests:
        t()
        print("ok  ", t.__name__)
    print(f"\nAll {len(tests)} tests passed.")
