"""Measurements taken from the 21 hand landmarks.

MediaPipe landmark numbering (memorise the tips!):
    0 = wrist
    thumb : 1 CMC, 2 MCP, 3 IP,  4 TIP
    index : 5 MCP, 6 PIP, 7 DIP, 8 TIP
    middle: 9 MCP, 10 PIP, 11 DIP, 12 TIP
    ring  : 13 MCP, 14 PIP, 15 DIP, 16 TIP
    pinky : 17 MCP, 18 PIP, 19 DIP, 20 TIP

Both thresholds below were chosen from ~330 recorded readings (see
evaluate.py), not guessed.
"""
import math

WRIST = 0
THUMB_TIP, INDEX_TIP = 4, 8
MIDDLE_MCP = 9

# (name, PIP joint, fingertip) for the four non-thumb fingers
FINGERS = [
    ("index", 6, 8),
    ("middle", 10, 12),
    ("ring", 14, 16),
    ("pinky", 18, 20),
]

# A finger is "extended" when its tip is more than this many times as far
# from the wrist as its middle joint (PIP). Straight fingers measured about
# 1.3-1.45, curled ones about 0.5-0.9, so 1.1 sits safely in the gap.
EXTENDED_RATIO = 1.1

# Thumb tip and index tip count as "pinching" when closer than this fraction
# of the hand size (measured in the camera image).
PINCH_RATIO = 0.33
# While a pinch is already held, tips this close together keep it a pinch even if
# the finger shape looks like a fist. Chosen from the recordings: 3 of 6 misread
# pinches are rescued, 1 of 32 real fists is wrongly kept, nothing else.
HOLD_PINCH_RATIO = 0.20

# A pinch made with the other fingers curled is only accepted if the index
# finger is still partly extended (a fist has the index clearly curled, at
# most about 0.81, while a real pinch measured about 1.06 on average).
INDEX_PINCH_MIN = 0.88


def distance(a, b):
    """Straight-line distance between two points (2D or 3D)."""
    return math.dist(a, b)


def extension_ratio(world, pip, tip):
    """How much farther the fingertip is from the wrist than the PIP joint.
    Uses 3D world coordinates, so it works however the hand is turned."""
    return distance(world[tip], world[WRIST]) / distance(world[pip], world[WRIST])


def fingers_extended(world):
    """Return {'index': True/False, ...} for the four non-thumb fingers.
    The thumb is deliberately left out: it was too unreliable to measure
    from a single webcam."""
    return {
        name: extension_ratio(world, pip, tip) > EXTENDED_RATIO
        for name, pip, tip in FINGERS
    }


def pinch_ratio(norm, width, height):
    """Thumb-tip to index-tip distance divided by hand size, measured in the
    flat camera image (more accurate than 3D for this particular distance).

    `norm` holds landmarks as 0-1 fractions of the image, so they are scaled
    to pixels first to keep x and y distances comparable."""
    px = [(x * width, y * height) for x, y, _ in norm]
    hand_size = distance(px[WRIST], px[MIDDLE_MCP])
    if hand_size == 0:
        return 1.0
    return distance(px[THUMB_TIP], px[INDEX_TIP]) / hand_size
