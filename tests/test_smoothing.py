"""Check that the smoother ignores flicker but still reacts."""

from src.smoothing import GestureSmoother


def feed(smoother, gestures):
    """Send gestures one by one and return the last steady result."""
    for gesture in gestures:
        result = smoother.update(gesture)
    return result


def test_starts_after_five_frames():
    smoother = GestureSmoother()
    assert feed(smoother, ["pinch"] * 4) == "none"
    assert feed(smoother, ["pinch"]) == "pinch"


def test_ignores_a_short_flicker():
    smoother = GestureSmoother()
    feed(smoother, ["pinch"] * 7)
    assert feed(smoother, ["pointing"] * 2) == "pinch"
    assert feed(smoother, ["pinch"]) == "pinch"


def test_switches_to_a_held_gesture():
    smoother = GestureSmoother()
    feed(smoother, ["pinch"] * 7)
    assert feed(smoother, ["open_palm"] * 5) == "open_palm"


def test_clears_when_the_hand_is_gone():
    smoother = GestureSmoother()
    feed(smoother, ["pinch"] * 7)
    assert feed(smoother, ["none"] * 5) == "none"


def test_does_not_stay_stuck_when_frames_disagree():
    smoother = GestureSmoother()
    feed(smoother, ["pinch"] * 7)
    mixed = ["peace", "pointing", "peace", "pointing", "peace", "pointing", "peace"]
    assert feed(smoother, mixed) == "none"