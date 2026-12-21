"""Check the gesture rules against recorded data (poses_raw.csv).

Run:  python evaluate.py
Prints how often classify_gesture() agrees with the pose you recorded.
"""
import csv
import sys
from collections import Counter, defaultdict
from gestures import classify_gesture

# Optional file name on the command line, e.g.  python evaluate.py poses_test.csv
CSV_FILE = sys.argv[1] if len(sys.argv) > 1 else "poses_raw.csv"
WIDTH, HEIGHT = 640, 480

# What each recorded pose SHOULD be recognised as.
# other_random has no right answer, so it is only listed, not scored.
EXPECTED = {
    "open_palm": "open_palm",
    "fist": "fist",
    "thumbs_up": "fist",
    "pointing": "pointing",
    "peace": "peace",
    "three": "three",
    "pinch_others_straight": "pinch",
    "pinch_others_curled": "pinch",
}


def read_row(row):
    norm = [(float(row[f"n{i}x"]), float(row[f"n{i}y"]), float(row[f"n{i}z"]))
            for i in range(21)]
    world = [(float(row[f"w{i}x"]), float(row[f"w{i}y"]), float(row[f"w{i}z"]))
             for i in range(21)]
    return norm, world


def main():
    results = defaultdict(Counter)
    for row in csv.DictReader(open(CSV_FILE)):
        norm, world = read_row(row)
        results[row["pose"]][classify_gesture(world, norm, WIDTH, HEIGHT)] += 1

    correct = total = 0
    for pose, counts in results.items():
        n = sum(counts.values())
        if pose in EXPECTED:
            good = counts[EXPECTED[pose]]
            correct, total = correct + good, total + n
            print(f"{pose:24s} want {EXPECTED[pose]:10s} {good}/{n}  {dict(counts)}")
        else:
            print(f"{pose:24s} (not scored)            {dict(counts)}")
    print(f"\nOverall: {correct}/{total} = {correct / total:.1%}")


if __name__ == "__main__":
    main()
