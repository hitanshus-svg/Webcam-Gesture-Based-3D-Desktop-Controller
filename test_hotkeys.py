"""Tests for the global hotkeys, using a fake keyboard. Run: python test_hotkeys.py"""
from hotkeys import VK_ALT, VK_CONTROL, GlobalHotkeys


class FakeKeyboard:
    def __init__(self):
        self.down = set()

    def is_down(self, virtual_key):
        return virtual_key in self.down

    def press(self, *keys):
        self.down.update(k if isinstance(k, int) else ord(k.upper()) for k in keys)

    def release(self, *keys):
        self.down.difference_update(k if isinstance(k, int) else ord(k.upper()) for k in keys)


def make():
    keyboard = FakeKeyboard()
    return keyboard, GlobalHotkeys(is_down=keyboard.is_down)


def test_ctrl_alt_a_arms_s_switches_q_quits():
    keyboard, hotkeys = make()
    for letter, expected in (("a", ord("a")), ("s", ord("m")), ("q", ord("q"))):
        keyboard.press(VK_CONTROL, VK_ALT, letter)
        assert hotkeys.poll() == expected
        keyboard.release(VK_CONTROL, VK_ALT, letter)
        assert hotkeys.poll() is None


def test_holding_the_keys_fires_only_once():
    keyboard, hotkeys = make()
    keyboard.press(VK_CONTROL, VK_ALT, "s")
    assert hotkeys.poll() == ord("m")
    assert hotkeys.poll() is None
    assert hotkeys.poll() is None


def test_pressing_again_after_release_fires_again():
    keyboard, hotkeys = make()
    keyboard.press(VK_CONTROL, VK_ALT, "a")
    assert hotkeys.poll() == ord("a")
    keyboard.release("a")
    assert hotkeys.poll() is None
    keyboard.press("a")
    assert hotkeys.poll() == ord("a")


def test_plain_letters_and_other_combinations_do_nothing():
    keyboard, hotkeys = make()
    keyboard.press("a")                          # typing normally
    assert hotkeys.poll() is None
    keyboard.release("a")
    keyboard.press(VK_CONTROL, "s")              # Ctrl+S (save) without Alt
    assert hotkeys.poll() is None
    keyboard.release(VK_CONTROL, "s")
    keyboard.press(VK_ALT, "q")                  # Alt+Q without Ctrl
    assert hotkeys.poll() is None
    keyboard.release(VK_ALT, "q")
    keyboard.press(VK_CONTROL, VK_ALT)           # only the modifiers
    assert hotkeys.poll() is None


def test_ctrl_alt_m_is_not_used_so_powerpoint_comments_are_safe():
    keyboard, hotkeys = make()
    keyboard.press(VK_CONTROL, VK_ALT, "m")
    assert hotkeys.poll() is None


def test_letter_held_before_the_modifiers_does_not_fire_until_chord_is_complete():
    keyboard, hotkeys = make()
    keyboard.press("a")
    assert hotkeys.poll() is None
    keyboard.press(VK_CONTROL, VK_ALT)
    assert hotkeys.poll() == ord("a")


def test_a_quick_tap_is_caught_by_the_background_thread():
    import time
    keyboard, _ = make()
    hotkeys = GlobalHotkeys(is_down=keyboard.is_down, threaded=True, interval=0.002)
    hotkeys.start()
    try:
        keyboard.press(VK_CONTROL, VK_ALT, "s")
        time.sleep(0.03)                         # a tap far shorter than a camera frame
        keyboard.release(VK_CONTROL, VK_ALT, "s")
        time.sleep(0.2)                          # the camera loop looks much later
        assert hotkeys.poll() == ord("m")
        assert hotkeys.poll() is None
    finally:
        hotkeys.stop()


def test_when_not_available_nothing_happens():
    keyboard, hotkeys = make()
    hotkeys.available = False                    # what happens on a system other than Windows
    keyboard.press(VK_CONTROL, VK_ALT, "a")
    assert hotkeys.poll() is None


if __name__ == "__main__":
    tests = [(name, fn) for name, fn in sorted(globals().items()) if name.startswith("test_")]
    for name, fn in tests:
        fn()
        print(f"ok   {name}")
    print(f"\nAll {len(tests)} tests passed.")
