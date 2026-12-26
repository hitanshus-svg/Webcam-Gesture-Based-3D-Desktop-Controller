"""Print the typical measurements for every recorded clip."""

import csv
from pathlib import Path

import numpy as np

from src.features import hand_features, to_pixels

DATA_DIR = Path(__file__).resolve().parent.parent / "data" / "raw"
COLUMNS = ["index", "middle", "ring", "little", "pinch"]


def load_clip(path):
    """Return a clip's label and the measurements for each of its frames."""
    label = ""
    frames = []
    with open(path, newline="", encoding="utf-8") as file:
        for row in csv.DictReader(file):
            label = row["label"]
            points = [[float(row[f"{axis}{n}"]) for axis in "xyz"] for n in range(21)]
            points = to_pixels(points, int(row["width"]), int(row["height"]))
            frames.append(hand_features(points))
    return label, frames


def main():
    paths = sorted(DATA_DIR.glob("*.csv"))
    if not paths:
        print(f"No clips found in {DATA_DIR}")
        return

    print("Each cell: middle value (low-high)")
    print(f"{'label':<10} {'time':<7}" + "".join(f"{name:<17}" for name in COLUMNS))
    for path in paths:
        label, frames = load_clip(path)
        if not frames:
            print(f"{path.name}: empty file")
            continue
        line = f"{label:<10} {path.stem[-6:]:<7}"
        for name in COLUMNS:
            values = [frame[name] for frame in frames]
            low, middle, high = np.percentile(values, [10, 50, 90])
            line += f"{f'{middle:.2f} ({low:.2f}-{high:.2f})':<17}"
        print(line)


if __name__ == "__main__":
    main()