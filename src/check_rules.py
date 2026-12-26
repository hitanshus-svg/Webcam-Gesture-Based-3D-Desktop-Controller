"""Show which gesture names the rules give for every recorded clip."""

from collections import Counter

from src.check_data import DATA_DIR, load_clip
from src.gestures import classify, pinch_limit
from src.smoothing import NEEDED_FRAMES, GestureSmoother


def name_frames(frames):
    """Return the smoothed gesture name for each frame of one clip."""
    smoother = GestureSmoother()
    names = [smoother.update(classify(features, pinch_limit(smoother.current)))
             for features in frames]
    # The smoother needs a few frames before it can give any name.
    return names[NEEDED_FRAMES - 1:]


def main():
    paths = sorted(DATA_DIR.glob("*.csv"))
    if not paths:
        print(f"No clips found in {DATA_DIR}")
        return

    print(f"{'recorded as':<12} {'hand':<6} {'time':<7} names given")
    for path in paths:
        label, frames = load_clip(path)
        names = name_frames(frames)
        if not names:
            print(f"{path.name}: too short")
            continue
        hand = path.stem.split("_")[1]
        parts = [f"{name} {100 * count / len(names):.0f}%"
                 for name, count in Counter(names).most_common()]
        print(f"{label:<12} {hand:<6} {path.stem[-6:]:<7} {', '.join(parts)}")


if __name__ == "__main__":
    main()