"""Keep the gesture name steady instead of changing it on every frame."""

from collections import Counter, deque

from src.gestures import NO_GESTURE

WINDOW_FRAMES = 7    # how many recent frames to remember
NEEDED_FRAMES = 5    # how many of them must agree before we switch


class GestureSmoother:
    """Switch to a new gesture only when most recent frames agree on it."""

    def __init__(self, window=WINDOW_FRAMES, needed=NEEDED_FRAMES):
        self._recent = deque(maxlen=window)
        self._needed = needed
        self.current = NO_GESTURE

    def update(self, gesture):
        """Add the latest frame's gesture and return the steady one."""
        self._recent.append(gesture)
        winner, votes = Counter(self._recent).most_common(1)[0]

        if votes >= self._needed:
            self.current = winner
        elif self.current not in self._recent:
            # The old gesture is gone and nothing clear has replaced it.
            self.current = NO_GESTURE
        return self.current