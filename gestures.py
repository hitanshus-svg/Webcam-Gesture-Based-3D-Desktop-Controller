"""Rule-based gesture recognition from MediaPipe hand landmarks.

Landmark indices (21 points):
    0 wrist
    thumb:  1-4   (tip = 4)
    index:  5-8   (tip = 8)
    middle: 9-12  (tip = 12)
    ring:   13-16 (tip = 16)
    pinky:  17-20 (tip = 20)
"""
import math

WRIST = 0
THUMB_TIP = 4
INDEX_TIP = 8
MIDDLE_MCP = 9

# --- Tunable settings -------------------------------------------------
PINCH_THRESHOLD = 0.40   # thumb-index distance / palm size; smaller = stricter
DEBOUNCE_FRAMES = 5      # frames a gesture must stay the same before it counts
SMOOTHING_ALPHA = 0.4    # 0-1; smaller = smoother but slower to follow the hand
# ----------------------------------------------------------------------

# (tip, pip) pairs for the four non-thumb fingers
FINGER_JOINTS = {
    "index": (8, 6),
    "middle": (12, 10),
    "ring": (16, 14),
    "pinky": (20, 18),
}


def _dist(a, b):
    return math.hypot(a.x - b.x, a.y - b.y)


def get_finger_states(landmarks):
    """Return a dict like {'thumb': False, 'index': True, ...}.

    A finger counts as extended when its tip is farther from the wrist
    than its middle joint. This works even if the hand is rotated.
    """
    states = {}

    # Thumb: compare tip and joint distance to the base of the pinky
    states["thumb"] = _dist(landmarks[4], landmarks[17]) > _dist(landmarks[3], landmarks[17])

    wrist = landmarks[WRIST]
    for name, (tip, pip) in FINGER_JOINTS.items():
        states[name] = _dist(landmarks[tip], wrist) > _dist(landmarks[pip], wrist)

    return states


def palm_size(landmarks):
    """Wrist to middle-finger base. Used so distances work at any camera range."""
    return _dist(landmarks[WRIST], landmarks[MIDDLE_MCP])


def pinch_ratio(landmarks):
    """Thumb-tip to index-tip distance divided by palm size."""
    size = palm_size(landmarks)
    if size == 0:
        return 1.0
    return _dist(landmarks[THUMB_TIP], landmarks[INDEX_TIP]) / size


def is_pinch(landmarks):
    return pinch_ratio(landmarks) < PINCH_THRESHOLD


def classify_gesture(landmarks):
    """Return one of: 'Pinch', 'Open Palm', 'Pointing', 'Peace Sign', 'Unknown'.

    Pinch is checked first so it is not confused with the other shapes.
    The thumb is ignored for the finger-based gestures because its
    position is less reliable.
    """
    if is_pinch(landmarks):
        return "Pinch"

    s = get_finger_states(landmarks)
    index, middle, ring, pinky = s["index"], s["middle"], s["ring"], s["pinky"]

    if index and middle and ring and pinky:
        return "Open Palm"
    if index and not middle and not ring and not pinky:
        return "Pointing"
    if index and middle and not ring and not pinky:
        return "Peace Sign"
    return "Unknown"


def hand_position(landmarks):
    """Return the hand's position as the midpoint of thumb tip and index tip.

    The point stays between the two fingers, which is where a grab happens.
    """
    t, i = landmarks[THUMB_TIP], landmarks[INDEX_TIP]
    return (t.x + i.x) / 2, (t.y + i.y) / 2


class GestureDebouncer:
    """Only change the reported gesture after it stays the same for N frames."""

    def __init__(self, frames=DEBOUNCE_FRAMES):
        self.frames = frames
        self.stable = "None"
        self._candidate = "None"
        self._count = 0

    def update(self, raw_gesture):
        if raw_gesture == self._candidate:
            self._count += 1
        else:
            self._candidate = raw_gesture
            self._count = 1

        if self._count >= self.frames:
            self.stable = self._candidate
        return self.stable


class PositionSmoother:
    """Exponential moving average of an (x, y) position."""

    def __init__(self, alpha=SMOOTHING_ALPHA):
        self.alpha = alpha
        self._pos = None

    def update(self, x, y):
        if self._pos is None:
            self._pos = (x, y)
        else:
            px, py = self._pos
            self._pos = (
                px + self.alpha * (x - px),
                py + self.alpha * (y - py),
            )
        return self._pos

    def reset(self):
        self._pos = None
