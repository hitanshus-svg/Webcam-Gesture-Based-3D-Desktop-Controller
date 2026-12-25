"""Global hotkeys: keys that work even when the camera window is not in front.

OpenCV only sees key presses while its own window has focus. In the combined
demo you click PowerPoint or YouTube, so the camera window loses focus and the
plain a / m / q keys stop working. These three key combinations are read
straight from Windows instead, so they work from any window:

  Ctrl + Alt + A   arm / disarm desktop control      (same as  a)
  Ctrl + Alt + S   switch Desktop <-> 3D scene mode  (same as  m)
  Ctrl + Alt + Q   quit                              (same as  q)

(Ctrl+Alt+M is avoided on purpose: PowerPoint uses it to insert a comment.)

The keys are only read, not blocked, so the window in front also receives them.
On other systems than Windows nothing happens and the plain keys still work.
No extra package is needed: Windows is asked through ctypes.
"""
import collections
import sys
import threading
import time

VK_CONTROL = 0x11
VK_ALT = 0x12            # Windows calls the Alt key VK_MENU

# letter to press -> the plain key the demo already understands
CHORDS = {"a": ord("a"), "s": ord("m"), "q": ord("q")}


def _windows_is_down(virtual_key):
    import ctypes
    return bool(ctypes.windll.user32.GetAsyncKeyState(virtual_key) & 0x8000)


NAMES = {ord("a"): "arm / disarm", ord("m"): "switch mode", ord("q"): "quit"}


class GlobalHotkeys:
    """poll() returns the key code of a combination that was just pressed, or
    None. Holding a combination fires only once.

    With threaded=True a small background thread looks at the keyboard every
    10 ms and queues the presses, so a quick tap is never missed, however slow
    the camera loop is at that moment. Without it, poll() looks at the keyboard
    itself (used by the tests, where everything must happen in order)."""

    def __init__(self, is_down=None, threaded=False, interval=0.01):
        if is_down is None and sys.platform == "win32":
            is_down = _windows_is_down
        self.is_down = is_down
        self.available = is_down is not None
        self.threaded = threaded
        self.interval = interval
        self._was_down = {letter: False for letter in CHORDS}
        self._queue = collections.deque()
        self._running = False
        self._thread = None

    def start(self):
        if self.available and self.threaded and self._thread is None:
            self._running = True
            self._thread = threading.Thread(target=self._watch, daemon=True)
            self._thread.start()

    def stop(self):
        self._running = False
        if self._thread is not None:
            self._thread.join(timeout=1)
            self._thread = None

    def _watch(self):
        while self._running:
            fired = self._sample()
            if fired is not None:
                self._queue.append(fired)
            time.sleep(self.interval)

    def poll(self):
        if not self.available:
            return None
        if self.threaded:
            return self._queue.popleft() if self._queue else None
        return self._sample()

    def _sample(self):
        modifiers = self.is_down(VK_CONTROL) and self.is_down(VK_ALT)
        fired = None
        for letter, key_code in CHORDS.items():
            down = modifiers and self.is_down(ord(letter.upper()))
            if down and not self._was_down[letter] and fired is None:
                fired = key_code
            self._was_down[letter] = down
        return fired


if __name__ == "__main__":
    # Checker: run  python hotkeys.py  , click another window, and press the keys.
    # It prints whenever Windows reports one of them as held down.
    hotkeys = GlobalHotkeys(threaded=True)
    if not hotkeys.available:
        raise SystemExit("Global hotkeys need Windows.")
    hotkeys.start()
    print("Click any other window, then press Ctrl+Alt+A / S / Q. Press Ctrl+C here to stop.")
    names = {"a": "A (arm)", "s": "S (switch mode)", "q": "Q (quit)"}
    try:
        was = ""
        while True:
            state = [n for n, vk in (("Ctrl", VK_CONTROL), ("Alt", VK_ALT)) if hotkeys.is_down(vk)]
            state += [letter.upper() for letter in names if hotkeys.is_down(ord(letter.upper()))]
            line = "+".join(state)
            if line and line != was:
                print("keys held:", line)
            was = line
            key = hotkeys.poll()
            if key is not None:
                print(f"  -> hotkey recognised: {NAMES[key]}")
            time.sleep(0.01)
    except KeyboardInterrupt:
        hotkeys.stop()
