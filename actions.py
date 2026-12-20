"""Day 5: turn stable gestures into desktop actions.

Mapping (only active when armed, press 'a' in the demo window):
    pointing   -> the cursor follows your index KNUCKLE
    pinch      -> left mouse button: a quick pinch is a click at the spot you
                  were pointing at, holding the pinch for 0.4 s starts a drag
    peace      -> next slide (Right arrow key), once per gesture
    three      -> previous slide (Left arrow key), once per gesture
                  (index + middle + ring up, pinky down)
    open palm  -> play/pause media after holding the palm for 1.5 s
    fist       -> does nothing (a safe resting pose)

The cursor only moves while you are pointing (or dragging). The moment you
leave the pointing pose it stays exactly where it was, so changing your hand
shape to click can never push the cursor off its target. Open palm is also
ignored for a moment after pointing, so the in-between hand shapes while you
switch gestures can never trigger play/pause.

The controller never imports PyAutoGUI itself. It talks to a "backend", so
the logic can be tested without moving a real mouse.
"""
from gestures import OPEN_PALM, PEACE, PINCH, POINTING, THREE

INDEX_MCP = 5   # index knuckle: does not move when the fingers pinch

# The part of the camera image (as fractions) that covers the WHOLE screen:
# (left, right, top, bottom) for the knuckle position. Bigger box = steadier
# but you must reach farther; smaller box = easier to reach the edges but
# twitchier. The bottom is high up because your hand needs room below the
# knuckle to stay in view.
POINTER_BOX = (0.12, 0.88, 0.15, 0.70)


class PyAutoGUIBackend:
    """The real thing: moves the mouse and presses keys on your computer."""

    def __init__(self):
        import pyautogui
        pyautogui.PAUSE = 0          # no built-in delay after each call
        # FAILSAFE stays on: slam the mouse into a screen corner to abort.
        self._pg = pyautogui

    def screen_size(self):
        return tuple(self._pg.size())

    def move(self, x, y):
        self._pg.moveTo(x, y)

    def mouse_down(self):
        self._pg.mouseDown()

    def mouse_up(self):
        self._pg.mouseUp()

    def press(self, key):
        self._pg.press(key)


def map_to_screen(x, y, screen_w, screen_h, box=POINTER_BOX):
    """Map a hand position (0-1 across the camera image) to a screen pixel.
    Positions outside `box` are clamped to the screen edge, so you can reach
    every edge and corner without leaving the camera view."""
    left, right, top, bottom = box
    fx = min(max((x - left) / (right - left), 0.0), 1.0)
    fy = min(max((y - top) / (bottom - top), 0.0), 1.0)
    # stay 2 pixels away from the corners so the PyAutoGUI fail-safe
    # is only triggered when you do it on purpose
    return (2 + fx * (screen_w - 5), 2 + fy * (screen_h - 5))


class DesktopController:
    def __init__(self, backend, slide_cooldown=1.0, palm_hold=1.5,
                 drag_delay=0.4, palm_guard=1.2, slide_hold=0.3):
        self.backend = backend
        self.slide_cooldown = slide_cooldown
        self.slide_hold = slide_hold        # slide gesture held this long before it counts
        self.palm_hold = palm_hold          # seconds of open palm before play/pause
        self.drag_delay = drag_delay        # pinch held this long -> drag
        self.palm_guard = palm_guard        # open palm ignored this long after pointing
        self.armed = False
        self.last_action = ""
        self._mouse_is_down = False
        self._prev_gesture = None
        self._pos = None
        self._last_slide = -1e9
        self._slide_gesture = None
        self._slide_start = None
        self._slide_fired = False
        self._palm_start = None
        self._palm_fired = False
        self._pinch_start = None
        self._last_pointer_time = -1e9

    def set_armed(self, on):
        """Turn actions on or off. Turning off always lets go of the mouse."""
        if not on:
            self._release_mouse()
        self.armed = on
        self._prev_gesture = None
        self.last_action = "armed" if on else "disarmed"

    def update(self, gesture, norm, now):
        """Call once per frame with the stable gesture, the normalised
        landmarks (or None) and the current time in seconds."""
        if not self.armed:
            return

        # 1. The pointer follows the index knuckle ONLY while pointing.
        #    Any other gesture leaves the cursor exactly where it was.
        if gesture == POINTING and norm is not None:
            self._move_pointer(norm[INDEX_MCP][0], norm[INDEX_MCP][1])
            self._last_pointer_time = now

        # 2. Pinch presses the mouse button at the frozen cursor position.
        #    If the pinch is held for drag_delay, the cursor follows the hand
        #    (a drag); a quick pinch-and-release is a plain click.
        if gesture == PINCH:
            if not self._mouse_is_down:
                if self._pos is None and norm is not None:   # pinched before ever pointing
                    self._move_pointer(norm[INDEX_MCP][0], norm[INDEX_MCP][1])
                self.backend.mouse_down()
                self._mouse_is_down = True
                self._pinch_start = now
                self.last_action = "mouse down"
            elif now - self._pinch_start >= self.drag_delay and norm is not None:
                self._move_pointer(norm[INDEX_MCP][0], norm[INDEX_MCP][1])
                self.last_action = "dragging"
            self._last_pointer_time = now
        else:
            self._release_mouse()

        # 3. Peace sign = next slide, three fingers = previous slide.
        #    The gesture must be held for slide_hold seconds, so a hand that
        #    only passes through the shape (for example fist -> three fingers
        #    goes through peace) does not flip a slide by accident. It fires
        #    once per appearance, and slide_cooldown spaces out the flips.
        if gesture in (PEACE, THREE):
            if gesture != self._slide_gesture:
                self._slide_gesture = gesture
                self._slide_start = now
                self._slide_fired = False
            elif (not self._slide_fired and now - self._slide_start >= self.slide_hold
                    and now - self._last_slide >= self.slide_cooldown):
                self.backend.press("right" if gesture == PEACE else "left")
                self._last_slide = now
                self._slide_fired = True
                self.last_action = "next slide" if gesture == PEACE else "previous slide"
        else:
            self._slide_gesture = None

        # 4. Open palm held long enough = play/pause, once per hold.
        #    Ignored for a moment after pointing or pinching, because the
        #    hand passes through an open shape while switching gestures.
        if gesture == OPEN_PALM and now - self._last_pointer_time >= self.palm_guard:
            if self._palm_start is None:
                self._palm_start = now
            elif not self._palm_fired and now - self._palm_start >= self.palm_hold:
                self.backend.press("playpause")
                self._palm_fired = True
                self.last_action = "play/pause"
        else:
            self._palm_start = None
            self._palm_fired = False

        self._prev_gesture = gesture

    def _move_pointer(self, x, y):
        w, h = self.backend.screen_size()
        tx, ty = map_to_screen(x, y, w, h)
        if self._pos is None:
            self._pos = (tx, ty)
        else:
            # Adaptive smoothing: far from the target -> catch up quickly
            # (low lag); close to the target -> move only a little each frame
            # (hand jitter is filtered out, so aiming is steady).
            dist = ((tx - self._pos[0]) ** 2 + (ty - self._pos[1]) ** 2) ** 0.5
            a = min(1.0, max(0.10, dist / 70))
            self._pos = (self._pos[0] + a * (tx - self._pos[0]),
                         self._pos[1] + a * (ty - self._pos[1]))
        self.backend.move(self._pos[0], self._pos[1])

    def _release_mouse(self):
        if self._mouse_is_down:
            self.backend.mouse_up()
            self._mouse_is_down = False
            self._pinch_start = None
            self.last_action = "mouse up"
