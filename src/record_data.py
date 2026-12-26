"""Record labelled hand landmarks to CSV files, one file per clip."""

import argparse
import csv
import time
from pathlib import Path

import cv2

from src.hand_tracker import HandTracker, draw_hand
from src.webcam import open_camera

DATA_DIR = Path(__file__).resolve().parent.parent / "data" / "raw"
WINDOW_NAME = "Record data"
COUNTDOWN_SECONDS = 3
FRAMES_PER_CLIP = 90

LABELS = {
    "1": "pointing",
    "2": "pinch",
    "3": "peace",
    "4": "open_palm",
    "5": "fist",
    "6": "other",
}

HEADER = ["person", "hand", "light", "label", "clip", "frame", "width", "height"]
for number in range(21):
    HEADER += [f"x{number}", f"y{number}", f"z{number}"]


def make_row(info, frame_number, frame, landmarks):
    """Turn one frame's 21 landmarks into one CSV row."""
    height, width = frame.shape[:2]
    row = info + [frame_number, width, height]
    for point in landmarks:
        row += [round(point.x, 6), round(point.y, 6), round(point.z, 6)]
    return row


def save_clip(clip, rows):
    """Write one finished clip to its own CSV file."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    path = DATA_DIR / f"{clip}.csv"
    with open(path, "w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(HEADER)
        writer.writerows(rows)
    print(f"Saved {len(rows)} frames: {path.name}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--person", required=True, help="a code such as p1, not a name")
    parser.add_argument("--hand", required=True, choices=["left", "right"])
    parser.add_argument("--light", required=True, choices=["bright", "dim"])
    args = parser.parse_args()
    if not args.person.isalnum():
        parser.error("--person must use only letters and numbers, such as p1")

    tracker = HandTracker(max_hands=1)
    camera = None
    label = None        # None means we are not recording
    clip = ""
    start_time = 0.0
    rows = []

    try:
        camera = open_camera()
        while True:
            success, frame = camera.read()
            if not success:
                print("Could not read a frame from the camera.")
                break

            frame = cv2.flip(frame, 1)
            hands = tracker.find_hands(frame)

            text = "1 point 2 pinch 3 peace 4 palm 5 fist 6 other q quit"
            if label is not None:
                wait = start_time - time.perf_counter()
                if wait > 0:
                    text = f"{label}: get ready {int(wait) + 1}"
                else:
                    if hands:
                        info = [args.person, args.hand, args.light, label, clip]
                        rows.append(make_row(info, len(rows), frame, hands[0]))
                    text = f"{label}: recording {len(rows)}/{FRAMES_PER_CLIP}"
                    if len(rows) == FRAMES_PER_CLIP:
                        save_clip(clip, rows)
                        label = None

            for landmarks in hands:
                draw_hand(frame, landmarks)
            cv2.putText(frame, text, (10, 30),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
            cv2.imshow(WINDOW_NAME, frame)

            key = chr(cv2.waitKey(1) & 0xFF)
            if key == "q":
                break
            if key in LABELS and label is None:
                label = LABELS[key]
                stamp = time.strftime("%Y%m%d-%H%M%S")
                clip = f"{args.person}_{args.hand}_{args.light}_{label}_{stamp}"
                start_time = time.perf_counter() + COUNTDOWN_SECONDS
                rows = []
    finally:
        if camera is not None:
            camera.release()
        tracker.close()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()