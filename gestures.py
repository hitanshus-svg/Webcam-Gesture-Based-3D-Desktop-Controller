"""Turn finger measurements into a gesture name.

Gestures use the four fingers only (the thumb is too noisy), except Pinch,
which uses the thumb-to-index distance.
"""
from hand_features import (INDEX_PINCH_MIN, PINCH_RATIO, extension_ratio,
                           fingers_extended, pinch_ratio)

OPEN_PALM = "open_palm"
POINTING = "pointing"
PEACE = "peace"
THREE = "three"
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

    # Pinch first: thumb and index tips touching. It counts if the other
    # fingers are straight (OK sign) OR the index finger is still partly
    # extended (natural pinch with the other fingers curled). A closed fist
    # has a clearly curled index finger, so it is never mistaken for a pinch.
    if pinch_ratio(norm, width, height) < PINCH_RATIO:
        index_ratio = extension_ratio(world, 6, 8)
        if others_straight >= 2 or index_ratio > INDEX_PINCH_MIN:
            return PINCH

    if all(pattern):
        return OPEN_PALM
    if pattern == (True, False, False, False):
        return POINTING
    if pattern == (True, True, False, False):
        return PEACE
    if pattern == (True, True, True, False):
        return THREE
    if not any(pattern):
        return FIST
    return UNKNOWN
