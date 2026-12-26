"""Turn 21 hand landmarks into a few simple measurements."""

import numpy as np

WRIST = 0
THUMB_TIP = 4
INDEX_TIP = 8
MIDDLE_KNUCKLE = 9

# For each finger: (middle joint, tip)
FINGERS = {
    "index": (6, 8),
    "middle": (10, 12),
    "ring": (14, 16),
    "little": (18, 20),
}


def to_pixels(points, width, height):
    """Convert 21 (x, y, z) values from the 0-1 scale to pixel units."""
    # MediaPipe gives z on roughly the same scale as x, so it also uses width.
    return np.asarray(points, dtype=float) * [width, height, width]


def distance(a, b):
    """Straight-line distance between two points."""
    return float(np.linalg.norm(a - b))


def hand_features(points):
    """Return finger and pinch measurements for one hand in pixel units."""
    features = {}
    for name, (joint, tip) in FINGERS.items():
        tip_distance = distance(points[WRIST], points[tip])
        joint_distance = distance(points[WRIST], points[joint])
        features[name] = tip_distance / max(joint_distance, 1e-6)

    hand_size = distance(points[WRIST], points[MIDDLE_KNUCKLE])
    gap = distance(points[THUMB_TIP][:2], points[INDEX_TIP][:2])
    features["pinch"] = gap / max(hand_size, 1e-6)
    return features