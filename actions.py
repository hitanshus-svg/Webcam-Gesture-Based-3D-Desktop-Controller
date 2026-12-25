"""Day 5: turn stable gestures into desktop actions.

Mapping (only active when armed, press 'a' in the demo window):
    pointing   -> the cursor follows your index KNUCKLE
    pinch      -> left mouse button: a quick pinch is a click at the spot you
                  were pointing at, two quick pinches in a row are a double-click,
                  holding the pinch and then moving the hand starts a drag (a pinch held still stays a click)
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
import collections

from gestures import OPEN_PALM, PEACE, PINCH, POINTING, THREE

INDEX_MCP = 5   # index knuckle: does not move when the fingers pinch

# The part of the camera image (as fractions) that covers the WHOLE screen:
# (left, right, top, bottom) for the knuckle position. Bigger box = steadier
# but you must reach farther; smaller box = easier to reach the edges but
# twitchier. The bottom is high up because your hand needs room below the
# knuckle to stay in view.
POINTER_BOX = (0.12, 0.88, 0.15, 0.78)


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

    def double_click(self):
        self._pg.doubleClick()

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
                 drag_delay=0.4, palm_guard=1.2, slide_hold=0.3,
                 double_window=1.0, double_distance=40, drag_slop=0.03,
                 aim_back=(0.15, 0.35), aim_max_jump=120):
        self.backend = backend
        self.slide_cooldown = slide_cooldown
        self.slide_hold = slide_hold        # slide gesture held this long before it counts
        self.palm_hold = palm_hold          # seconds of open palm before play/pause
        self.drag_delay = drag_delay        # a drag can start only after the pinch was held this long ...
        self.drag_slop = drag_slop          # ... AND the knuckle moved this far (fraction of the picture)
        self.double_window = double_window  # 2nd quick pinch within this many seconds = double-click
        self.double_distance = double_distance   # ... and within this many pixels of the 1st click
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
        self._last_click_time = -1e9
        self._last_click_pos = None
        self.aim_back = aim_back            # a click lands where you aimed this many seconds ago (from, to) ...
        self.aim_max_jump = aim_max_jump    # ... unless that is further than this many pixels away
        self._aim_history = collections.deque()   # (time, target x, target y) while pointing
        self._now = 0.0
        self._dragging = False
        self._pinch_origin = None           # where the knuckle was when the pinch began
        self._swallow_pinch = False         # this pinch already did its job (a double-click)
        self._last_pointer_time = -1e9

    def set_armed(self, on):
        """Turn actions on or off. Turning off always lets go of the mouse."""
        if not on:
            self._release_mouse()
        self.armed = on
        self._aim_history.clear()
        self._prev_gesture = None
        self.last_action = "armed" if on else "disarmed"

    def update(self, gesture, norm, now):
        """Call once per frame with the stable gesture, the normalised
        landmarks (or None) and the current time in seconds."""
        if not self.armed:
            return
        self._now = now

        # 1. The pointer follows the index knuckle ONLY while pointing.
        #    Any other gesture leaves the cursor exactly where it was.
        if gesture == POINTING and norm is not None:
            self._move_pointer(norm[INDEX_MCP][0], norm[INDEX_MCP][1])
            self._last_pointer_time = now

        # 2. Pinch presses the mouse button at the frozen cursor position.
        #    If the pinch is held for drag_delay, the cursor follows the hand
        #    (a drag); a quick pinch-and-release is a plain click.
        if gesture == PINCH:
            if self._swallow_pinch:
                pass                                         # already double-clicked: wait for the let-go
            elif not self._mouse_is_down:
                if self._pos is None and norm is not None:   # pinched before ever pointing
                    self._move_pointer(norm[INDEX_MCP][0], norm[INDEX_MCP][1])
                aim_changed = self._return_to_aim(now)
                if self._is_second_click(now):
                    # Two quick pinches take longer than Windows allows for a double-click
                    # (about half a second), so send a real double-click ourselves.
                    self.backend.move(self._pos[0], self._pos[1])
                    self.backend.double_click()
                    self._swallow_pinch = True
                    self._last_click_time = -1e9             # a third pinch starts fresh
                    self.last_action = "double click"
                else:
                    if aim_changed:
                        self.backend.move(self._pos[0], self._pos[1])   # make sure the click lands on the aim
                    self.backend.mouse_down()
                    self._mouse_is_down = True
                    self._pinch_start = now
                    self._dragging = False
                    self._pinch_origin = (norm[INDEX_MCP][0], norm[INDEX_MCP][1]) if norm is not None else None
                    self.last_action = "mouse down"
            elif norm is not None:
                x, y = norm[INDEX_MCP][0], norm[INDEX_MCP][1]
                if not self._dragging and self._pinch_origin is not None and now - self._pinch_start >= self.drag_delay:
                    moved = max(abs(x - self._pinch_origin[0]), abs(y - self._pinch_origin[1]))
                    self._dragging = moved > self.drag_slop      # held AND really moved: a drag
                if self._dragging:
                    self._move_pointer(x, y)
                    self.last_action = "dragging"
            self._last_pointer_time = now
        else:
            self._swallow_pinch = False
            self._release_mouse(now)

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
        self._aim_history.append((self._now, tx, ty))
        while self._aim_history and self._now - self._aim_history[0][0] > 1.0:
            self._aim_history.popleft()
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

    def _return_to_aim(self, now):
        """Closing the fingers to pinch moves the knuckle a little, and for a few
        frames the gesture is still read as pointing, so the cursor drifts off
        the target right before the click (small icons get missed). Put the
        cursor back where it was while you were still aiming: the average
        position from 0.15 to 0.35 s ago."""
        if self._pos is None:
            return False
        newest, oldest = now - self.aim_back[0], now - self.aim_back[1]
        window = [(x, y) for t, x, y in self._aim_history if oldest <= t <= newest]
        if not window:
            return False
        ax = sum(x for x, _ in window) / len(window)
        ay = sum(y for _, y in window) / len(window)
        if ((ax - self._pos[0]) ** 2 + (ay - self._pos[1]) ** 2) ** 0.5 <= self.aim_max_jump:
            self._pos = (ax, ay)
            return True
        return False

    def _is_second_click(self, now):
        if self._last_click_pos is None or self._pos is None:
            return False
        near = (abs(self._pos[0] - self._last_click_pos[0]) <= self.double_distance
                and abs(self._pos[1] - self._last_click_pos[1]) <= self.double_distance)
        return near and now - self._last_click_time <= self.double_window

    def _release_mouse(self, now=None):
        if self._mouse_is_down:
            if now is not None and not self._dragging:
                self._last_click_time = now                  # a pinch without a drag = a click: remember it
                self._last_click_pos = self._pos
            self.backend.mouse_up()
            self._dragging = False
            self._mouse_is_down = False
            self._pinch_start = None
            self.last_action = "mouse up"
