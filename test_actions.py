"""Tests for actions.py using a fake mouse. Run:  python test_actions.py"""
from actions import DesktopController, POINTER_BOX, map_to_screen


class FakeBackend:
    def __init__(self):
        self.calls = []

    def screen_size(self):
        return (1920, 1080)

    def move(self, x, y):
        self.calls.append(("move", round(x), round(y)))

    def mouse_down(self):
        self.calls.append(("down",))

    def mouse_up(self):
        self.calls.append(("up",))

    def double_click(self):
        self.calls.append(("double",))

    def press(self, key):
        self.calls.append(("press", key))


def fresh():
    backend = FakeBackend()
    controller = DesktopController(backend)
    controller.set_armed(True)
    return backend, controller


def landmarks(x, y, tip=None):
    """21 landmarks. The index knuckle (5) is at (x, y); `tip` optionally
    moves the index fingertip (8) somewhere else."""
    pts = [(0.5, 0.5, 0.0)] * 21
    pts[5] = (x, y, 0.0)
    pts[8] = (tip if tip else (x, y)) + (0.0,)
    return pts


def test_nothing_happens_when_not_armed():
    backend = FakeBackend()
    controller = DesktopController(backend)
    controller.update("pinch", landmarks(0.5, 0.5), 0.0)
    controller.update("peace", landmarks(0.5, 0.5), 1.0)
    assert backend.calls == []


def test_pointer_maps_the_box_to_the_whole_screen():
    left, right, top, bottom = POINTER_BOX
    # the middle of the box is the middle of the screen
    cx, cy = map_to_screen((left + right) / 2, (top + bottom) / 2, 1920, 1080)
    assert round(cx) == 960 and round(cy) == 540
    # the box corners reach the screen corners, and beyond the box is clamped
    assert map_to_screen(left, top, 1920, 1080) == (2, 2)
    assert map_to_screen(right, bottom, 1920, 1080) == (2 + 1915, 2 + 1075)
    assert map_to_screen(0.0, 0.0, 1920, 1080) == (2, 2)
    assert map_to_screen(1.0, 1.0, 1920, 1080) == (2 + 1915, 2 + 1075)


def test_pointing_moves_the_cursor_and_catches_up_fast():
    backend, c = fresh()
    c.update("pointing", landmarks(0.5, 0.5), 0.0)
    c.update("pointing", landmarks(0.88, 0.5), 0.1)       # big move to the right
    first, second = backend.calls
    assert second[1] > first[1] + 800                     # far target: most of the way in one frame
    assert second[1] <= 1917


def test_small_jitter_is_filtered_out():
    backend, c = fresh()
    c.update("pointing", landmarks(0.5, 0.5), 0.0)
    c.update("pointing", landmarks(0.505, 0.5), 0.1)      # tiny shake of the hand
    first, second = backend.calls
    assert abs(second[1] - first[1]) <= 3                 # barely moves


def test_closing_the_fingers_does_not_move_the_cursor():
    """Aim with the knuckle, then bring the fingertip to the thumb: the
    cursor must stay where it was aimed."""
    backend, c = fresh()
    c.update("pointing", landmarks(0.5, 0.5), 0.0)
    c.update("pointing", landmarks(0.5, 0.5, tip=(0.4, 0.3)), 0.1)
    c.update("pinch", landmarks(0.5, 0.5, tip=(0.45, 0.55)), 0.2)
    moves = [call for call in backend.calls if call[0] == "move"]
    assert len(set(moves)) == 1                           # always the same spot


def test_pinch_holds_and_releases_the_mouse_button():
    backend, c = fresh()
    c.update("pinch", landmarks(0.5, 0.5), 0.0)
    c.update("pinch", landmarks(0.5, 0.5), 0.1)
    c.update("fist", landmarks(0.5, 0.5), 0.2)
    kinds = [call[0] for call in backend.calls]
    assert kinds.count("down") == 1 and kinds.count("up") == 1
    assert kinds.index("down") < kinds.index("up")


def test_peace_presses_next_slide_once_with_cooldown():
    backend, c = fresh()
    for t in (0.0, 0.2, 0.4, 0.6):        # held: fires once after 0.3 s, no repeat
        c.update("peace", None, t)
    c.update("fist", None, 0.7)
    for t in (0.8, 1.0, 1.2):             # held again but inside the 1 s cooldown
        c.update("peace", None, t)
    c.update("fist", None, 1.3)
    for t in (1.5, 1.7, 1.9):             # cooldown over
        c.update("peace", None, t)
    assert backend.calls.count(("press", "right")) == 2


def test_three_fingers_press_previous_slide():
    backend, c = fresh()
    for t in (0.0, 0.2, 0.4, 0.6):
        c.update("three", None, t)
    assert backend.calls == [("press", "left")]


def test_passing_through_peace_does_not_flip_a_slide():
    backend, c = fresh()
    c.update("fist", None, 0.0)
    c.update("peace", None, 0.1)          # only 0.1 s on the way to three fingers
    c.update("three", None, 0.2)
    c.update("three", None, 0.3)
    c.update("three", None, 0.6)
    assert backend.calls == [("press", "left")]


def test_open_palm_plays_or_pauses_only_after_a_hold_and_only_once():
    backend, c = fresh()
    c.update("open_palm", None, 5.0)
    c.update("open_palm", None, 5.8)
    assert ("press", "playpause") not in backend.calls      # not held long enough
    c.update("open_palm", None, 6.6)
    c.update("open_palm", None, 8.0)
    assert backend.calls.count(("press", "playpause")) == 1  # fired once only
    c.update("fist", None, 8.1)
    c.update("open_palm", None, 8.2)
    c.update("open_palm", None, 9.8)
    assert backend.calls.count(("press", "playpause")) == 2  # a new hold fires again


def test_no_play_pause_while_switching_from_pointing_to_a_pinch():
    """The reported bug: the hand passes through an open shape between
    pointing and pinching, and play/pause fired in another window."""
    backend, c = fresh()
    c.update("pointing", landmarks(0.5, 0.5), 0.0)
    for i in range(1, 12):                       # 1.1 s of open palm right after pointing
        c.update("open_palm", landmarks(0.5, 0.5), i * 0.1)
    assert ("press", "playpause") not in backend.calls
    c.update("open_palm", landmarks(0.5, 0.5), 2.0)
    c.update("open_palm", landmarks(0.5, 0.5), 3.6)  # a long deliberate open palm still works
    assert ("press", "playpause") in backend.calls


def test_cursor_freezes_when_pointing_stops():
    backend, c = fresh()
    c.update("pointing", landmarks(0.5, 0.5), 0.0)
    spot = [call for call in backend.calls if call[0] == "move"][-1]
    c.update("open_palm", landmarks(0.8, 0.6), 0.1)     # hand moves while changing shape
    c.update("unknown", landmarks(0.9, 0.2), 0.2)
    moves = [call for call in backend.calls if call[0] == "move"]
    assert moves[-1] == spot and len(moves) == 1


def test_quick_pinch_clicks_where_you_were_pointing():
    backend, c = fresh()
    c.update("pointing", landmarks(0.5, 0.5), 0.0)
    c.update("pinch", landmarks(0.7, 0.3), 0.1)          # the hand shifts while pinching
    c.update("pinch", landmarks(0.7, 0.3), 0.2)
    c.update("fist", landmarks(0.7, 0.3), 0.3)           # released after 0.2 s
    kinds = [call[0] for call in backend.calls]
    assert kinds == ["move", "down", "up"]               # one move (aim), then click


def test_holding_a_pinch_drags():
    backend, c = fresh()
    c.update("pointing", landmarks(0.5, 0.5), 0.0)
    c.update("pinch", landmarks(0.5, 0.5), 0.1)
    c.update("pinch", landmarks(0.8, 0.5), 0.3)          # before drag_delay: no move
    assert backend.calls[-1] == ("down",)                # pressed, and the hand shift did not move the cursor
    c.update("pinch", landmarks(0.8, 0.5), 0.7)          # held 0.6 s: dragging
    assert backend.calls[-1][0] == "move"
    c.update("fist", landmarks(0.8, 0.5), 0.8)
    assert backend.calls[-1] == ("up",)


def test_losing_the_hand_or_disarming_lets_go_of_the_mouse():
    backend, c = fresh()
    c.update("pinch", landmarks(0.5, 0.5), 0.0)
    c.update("no hand", None, 0.1)
    assert backend.calls[-1] == ("up",)
    backend.calls.clear()
    c.update("pinch", landmarks(0.5, 0.5), 5.0)          # much later: an ordinary pinch again
    c.set_armed(False)
    assert backend.calls[-1] == ("up",)


def test_fist_does_nothing():
    backend, c = fresh()
    c.update("fist", landmarks(0.5, 0.5), 0.0)
    c.update("fist", landmarks(0.5, 0.5), 5.0)
    assert backend.calls == []


def quick_pinch(c, start, length=0.25, pos=(0.5, 0.5)):
    c.update("pinch", landmarks(*pos), start)
    c.update("pinch", landmarks(*pos), start + length / 2)
    c.update("fist", landmarks(*pos), start + length)


def test_two_quick_pinches_are_a_double_click():
    backend, c = fresh()
    c.update("pointing", landmarks(0.5, 0.5), 0.0)
    quick_pinch(c, 0.2)                                  # first click
    backend.calls.clear()
    quick_pinch(c, 0.9)                                  # 0.7 s later: too slow for Windows, fine for us
    assert ("double",) in backend.calls
    assert ("down",) not in backend.calls and ("up",) not in backend.calls


def test_a_slow_second_pinch_is_just_another_click():
    backend, c = fresh()
    c.update("pointing", landmarks(0.5, 0.5), 0.0)
    quick_pinch(c, 0.2)
    backend.calls.clear()
    quick_pinch(c, 2.0)                                  # a second and more later
    assert ("double",) not in backend.calls
    assert ("down",) in backend.calls and ("up",) in backend.calls


def test_a_second_pinch_somewhere_else_is_not_a_double_click():
    backend, c = fresh()
    c.update("pointing", landmarks(0.3, 0.4), 0.0)
    quick_pinch(c, 0.2, pos=(0.3, 0.4))
    for i in range(30):                                  # point somewhere far away
        c.update("pointing", landmarks(0.8, 0.6), 0.6 + i * 0.02)
    backend.calls.clear()
    quick_pinch(c, 1.0, pos=(0.8, 0.6))
    assert ("double",) not in backend.calls
    assert ("down",) in backend.calls


def test_a_third_pinch_after_a_double_click_starts_fresh():
    backend, c = fresh()
    c.update("pointing", landmarks(0.5, 0.5), 0.0)
    quick_pinch(c, 0.2)
    quick_pinch(c, 0.8)                                  # double-click
    backend.calls.clear()
    quick_pinch(c, 1.4)
    assert ("double",) not in backend.calls
    assert ("down",) in backend.calls


def test_a_held_pinch_after_a_click_is_never_a_double_click_and_still_drags():
    backend, c = fresh()
    c.update("pointing", landmarks(0.5, 0.5), 0.0)
    quick_pinch(c, 0.2)
    backend.calls.clear()
    c.update("pinch", landmarks(0.5, 0.5), 0.9)          # quick second pinch starts: double-click
    assert ("double",) in backend.calls
    c.update("pinch", landmarks(0.7, 0.5), 1.6)          # even if held on, no drag starts from it
    assert ("down",) not in backend.calls


def test_a_pinch_held_still_never_drags():
    backend, c = fresh()
    c.update("pointing", landmarks(0.5, 0.5), 0.0)
    c.update("pinch", landmarks(0.5, 0.5), 0.1)
    for i in range(1, 40):                               # held for 3 s with only a little tremor
        c.update("pinch", landmarks(0.5 + 0.004 * (i % 3), 0.5 + 0.003 * (i % 2)), 0.1 + i * 0.08)
    c.update("fist", landmarks(0.5, 0.5), 3.4)
    kinds = [call[0] for call in backend.calls]
    assert kinds[-2:] == ["down", "up"]                  # no cursor movement while the button is held
    assert c.last_action == "mouse up"


def test_a_slow_click_still_counts_for_a_double_click():
    backend, c = fresh()
    c.update("pointing", landmarks(0.5, 0.5), 0.0)
    c.update("pinch", landmarks(0.5, 0.5), 0.1)
    c.update("pinch", landmarks(0.5, 0.5), 0.9)          # a slow, still pinch
    c.update("fist", landmarks(0.5, 0.5), 1.0)
    backend.calls.clear()
    quick_pinch(c, 1.3)
    assert ("double",) in backend.calls


def test_a_drag_starts_only_after_the_hand_really_moves_and_then_follows():
    backend, c = fresh()
    c.update("pointing", landmarks(0.5, 0.5), 0.0)
    c.update("pinch", landmarks(0.5, 0.5), 0.1)
    c.update("pinch", landmarks(0.52, 0.5), 0.6)         # held long enough but moved only 0.02: no drag
    assert c.last_action == "mouse down"
    c.update("pinch", landmarks(0.6, 0.5), 0.7)          # moved 0.1: the drag starts
    assert c.last_action == "dragging"
    c.update("pinch", landmarks(0.5, 0.5), 0.8)          # once started it keeps following
    assert c.last_action == "dragging"
    c.update("fist", landmarks(0.5, 0.5), 0.9)
    assert backend.calls[-1] == ("up",)


def test_the_click_lands_where_you_aimed_not_where_the_hand_drifted_while_pinching():
    backend, c = fresh()
    for i in range(16):                                  # aiming steadily at the middle for 0.5 s
        c.update("pointing", landmarks(0.5, 0.5), i * 0.033)
    for i in range(4):                                   # closing the fingers moves the knuckle,
        c.update("pointing", landmarks(0.53, 0.54), 0.55 + i * 0.033)   # still read as pointing
    drifted = backend.calls[-1]
    aim = map_to_screen(0.5, 0.5, 1920, 1080)
    assert abs(drifted[1] - aim[0]) > 30                 # the cursor really did drift (about 75 px)
    c.update("pinch", landmarks(0.53, 0.54), 0.70)
    down = backend.calls.index(("down",))
    before = backend.calls[down - 1]
    assert before[0] == "move" and abs(before[1] - aim[0]) < 8 and abs(before[2] - aim[1]) < 8


def test_a_deliberate_move_just_before_the_pinch_is_not_undone():
    backend, c = fresh()
    c.update("pointing", landmarks(0.2, 0.3), 0.0)
    for i in range(1, 12):                               # sweep to a far target in 0.4 s, then pinch
        c.update("pointing", landmarks(0.2 + 0.05 * i, 0.3 + 0.03 * i), i * 0.035)
    before = len(backend.calls)
    c.update("pinch", landmarks(0.75, 0.63), 0.45)
    assert backend.calls[before:] == [("down",)]         # pressed where the cursor is, no jump back


if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for t in tests:
        t()
        print("ok  ", t.__name__)
    print(f"\nAll {len(tests)} tests passed.")
