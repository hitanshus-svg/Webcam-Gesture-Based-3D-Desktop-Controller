"""Compare pinch limits: real pinches kept against false pinches."""

from src.check_data import DATA_DIR, load_clip
from src.gestures import classify
from src.smoothing import NEEDED_FRAMES, GestureSmoother

LIMITS = [0.45, 0.40, 0.35, 0.30, 0.25, 0.20]


def pinch_percent(frames, limit):
    """Return how much of a clip is named pinch, after smoothing."""
    smoother = GestureSmoother()
    names = [smoother.update(classify(features, limit)) for features in frames]
    names = names[NEEDED_FRAMES - 1:]
    return 100 * names.count("pinch") / len(names)


def main():
    clips = []
    for path in sorted(DATA_DIR.glob("*.csv")):
        label, frames = load_clip(path)
        if len(frames) >= NEEDED_FRAMES:
            clips.append((label, path.stem.split("_")[1], path.stem[-6:], frames))

    print("Percent of each clip named pinch, for each limit")
    print(f"{'recorded as':<12} {'hand':<6} {'time':<7}"
          + "".join(f"{limit:>7.2f}" for limit in LIMITS))
    for label, hand, clip_time, frames in clips:
        results = [pinch_percent(frames, limit) for limit in LIMITS]
        # Always show real pinches. Show other clips only if they fail.
        if label == "pinch" or max(results) > 0:
            print(f"{label:<12} {hand:<6} {clip_time:<7}"
                  + "".join(f"{result:>6.0f}%" for result in results))


if __name__ == "__main__":
    main()