"""Score the rules on people whose clips were not used to choose the limits."""

import argparse

from src.check_data import DATA_DIR, load_clip
from src.check_rules import name_frames
from src.gestures import NO_GESTURE

CONTROLS = ["pointing", "pinch", "peace", "open_palm"]
ACCIDENTS = {"pointing", "pinch", "peace"}    # open_palm only releases


def percent(part, whole):
    return f"{100 * part / whole:.1f}%" if whole else "no data"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--people", nargs="+", required=True, help="such as p2 p3")
    args = parser.parse_args()

    results = {}
    for path in sorted(DATA_DIR.glob("*.csv")):
        if path.stem.split("_")[0] in args.people:
            label, frames = load_clip(path)
            results.setdefault(label, []).append(name_frames(frames))
    if not results:
        print("No clips found for these people.")
        return

    print(f"{'gesture':<12} {'clips':>5} {'frames':>7} {'correct':>9}")
    all_correct = all_frames = 0
    for label in CONTROLS:
        clips = results.get(label, [])
        names = [name for clip in clips for name in clip]
        correct = names.count(label)
        all_correct += correct
        all_frames += len(names)
        print(f"{label:<12} {len(clips):>5} {len(names):>7} "
              f"{percent(correct, len(names)):>9}")
    print(f"All controls correct: {percent(all_correct, all_frames)}")

    for label in ("fist", "other"):
        names = [name for clip in results.get(label, []) for name in clip]
        accidents = sum(name in ACCIDENTS for name in names)
        print(f"{label}: accidental control {percent(accidents, len(names))}, "
              f"none {percent(names.count(NO_GESTURE), len(names))}")


if __name__ == "__main__":
    main()