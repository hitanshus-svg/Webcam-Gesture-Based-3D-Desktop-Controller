"""Name a hand gesture from its finger and pinch measurements."""

# Chosen from clips of one person (p1), both hands, in bright light.
STRAIGHT_FINGER = 1.05   # curled fingers reached 0.93, straight ones started at 1.17
PINCH_START = 0.25       # relaxed hands were named pinch at 0.30, but not at 0.25
PINCH_HOLD = 0.45        # other straight-index gestures started at 0.68

NO_GESTURE = "none"

# Which fingers are straight: (index, middle, ring, little)
PATTERNS = {
    (True, False, False, False): "pointing",
    (True, True, False, False): "peace",
    (True, True, True, True): "open_palm",
}


def pinch_limit(current):
    """Be strict about starting a pinch, but relaxed about keeping one."""
    return PINCH_HOLD if current == "pinch" else PINCH_START


def classify(features, pinch_gap=PINCH_START):
    """Return the gesture name for one hand, or "none" if nothing matches."""
    fingers = tuple(
        features[name] > STRAIGHT_FINGER
        for name in ("index", "middle", "ring", "little")
    )
    index_straight = fingers[0]

    # Check pinch first, because it can have the same fingers as pointing.
    if index_straight and features["pinch"] < pinch_gap:
        return "pinch"
    return PATTERNS.get(fingers, NO_GESTURE)