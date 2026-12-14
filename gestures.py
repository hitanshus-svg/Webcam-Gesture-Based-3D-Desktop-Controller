"""Turn finger measurements into a gesture name.

Gestures use the four fingers only (the thumb is too noisy), except Pinch,
which uses the thumb-to-index distance.
"""
from hand_features import fingers_extended, pinch_ratio, PINCH_RATIO

OPEN_PALM = "open_palm"
POINTING = "pointing"
PEACE = "peace"
PINCH = "pinch"
FIST = "fist"
UNKNOWN = "unknown"


def classify_gesture(world, norm, width, height):
    """Return the gesture name for one frame.

    world : 21 (x, y, z) real-world landmarks
    norm  : 21 (x, y, z) landmarks as 0-1 fractions of the image
    """
    ext = fingers_extended(world)
    pattern = (ext["index"], ext["middle"], ext["ring"], ext["pinky"])
    others_straight = sum((ext["middle"], ext["ring"], ext["pinky"]))

    # Pinch first: thumb and index tips touching, other fingers mostly straight.
    # (Requiring straight fingers keeps a closed fist from looking like a pinch.)
    if pinch_ratio(norm, width, height) < PINCH_RATIO and others_straight >= 2:
        return PINCH

    if all(pattern):
        return OPEN_PALM
    if pattern == (True, False, False, False):
        return POINTING
    if pattern == (True, True, False, False):
        return PEACE
    if not any(pattern):
        return FIST
    return UNKNOWN
