"""Day 4: turn noisy per-frame guesses into a stable gesture.

Each frame the classifier gives a raw guess. A single bad frame (hand
blurred, finger half-bent) could flip the label for a split second. The
smoother keeps the last few guesses and only changes the label when one
gesture clearly wins a vote.
"""
from collections import Counter, deque

NO_HAND = "no hand"
UNKNOWN = "unknown"


class GestureSmoother:
    def __init__(self, window=5, needed=3, max_stale=8):
        """window: how many recent frames to look at.
        needed: how many of them must agree before the label changes.
        At ~25 FPS the defaults add about 0.1 s before a new gesture shows.
        max_stale: if no gesture wins the vote for this many frames in a row
        (the hand is between poses, or the guesses keep disagreeing), stop
        showing the old label and show "unknown" instead.
        Bigger numbers are steadier but slower to react."""
        self.history = deque(maxlen=window)
        self.needed = needed
        self.max_stale = max_stale
        self.stale = 0
        self.current = NO_HAND

    def update(self, raw_gesture):
        """Feed in this frame's raw guess (or NO_HAND). Returns
        (stable_gesture, confidence) where confidence is the fraction of
        recent frames that agree with the stable gesture."""
        self.history.append(raw_gesture)
        counts = Counter(self.history)
        winner, votes = counts.most_common(1)[0]
        if votes >= self.needed:
            self.current = winner
            self.stale = 0
        else:
            self.stale += 1
            if self.stale >= self.max_stale:
                self.current = UNKNOWN
        confidence = counts[self.current] / len(self.history)
        return self.current, confidence
