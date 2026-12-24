"""Tests for the held-pinch rule in gestures.keep_pinch. Run:  python test_gestures.py"""
from gestures import FIST, OPEN_PALM, PINCH, POINTING, UNKNOWN, keep_pinch


def hand(tip_gap):
    """21 landmarks (0-1 image fractions): wrist to middle knuckle is 0.3 tall,
    and the thumb and index tips are tip_gap apart (as a fraction of that)."""
    pts = [(0.5, 0.5, 0.0)] * 21
    pts = list(pts)
    pts[0] = (0.5, 0.8, 0.0)                     # wrist
    pts[9] = (0.5, 0.5, 0.0)                     # middle knuckle
    pts[4] = (0.40, 0.50, 0.0)                   # thumb tip
    pts[8] = (0.40 + tip_gap * 0.3 * 480 / 640, 0.50, 0.0)   # index tip
    return pts


def test_touching_tips_keep_a_held_pinch_through_a_fist_reading():
    assert keep_pinch(FIST, True, hand(0.10), 640, 480) == PINCH
    assert keep_pinch(UNKNOWN, True, hand(0.10), 640, 480) == PINCH


def test_a_pinch_that_is_not_held_is_not_created_by_the_rule():
    assert keep_pinch(FIST, False, hand(0.10), 640, 480) == FIST


def test_tips_apart_mean_a_real_let_go():
    assert keep_pinch(FIST, True, hand(0.45), 640, 480) == FIST


def test_clear_gestures_are_never_overridden():
    for g in (OPEN_PALM, POINTING):
        assert keep_pinch(g, True, hand(0.05), 640, 480) == g


def test_no_hand_data_is_safe():
    assert keep_pinch(FIST, True, None, 640, 480) == FIST


if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for t in tests:
        t()
        print("ok  ", t.__name__)
    print(f"\nAll {len(tests)} tests passed.")
