"""Pose recorder: tap a number key to save all 21 landmarks for a pose.

Used to collect real data so the gesture rules can be tested, not guessed.
Keys: 1-9 save a pose, h switches right/left hand label, q quits.
"""
import csv
import sys
import os
import cv2
from hand_tracker import HandTracker

POSES = {
    "1": "open_palm",
    "2": "fist",
    "3": "pointing",
    "4": "peace",
    "5": "pinch_others_straight",   # thumb+index tips touch, other 3 fingers straight
    "6": "pinch_others_curled",     # thumb+index tips touch, other 3 fingers curled
    "7": "thumbs_up",
    "8": "other_random",
    "9": "three",                   # index + middle + ring up, pinky down            # any relaxed or random hand shape
}
# Optional file name on the command line, e.g.  python record_poses.py poses_test.csv
CSV_FILE = sys.argv[1] if len(sys.argv) > 1 else "poses_raw.csv"


def save_reading(label, hand, lm_world, lm_norm):
    """Append one row with ALL 21 landmarks (normalised image + 3D world)."""
    new_file = not os.path.exists(CSV_FILE)
    with open(CSV_FILE, "a", newline="") as f:
        w = csv.writer(f)
        if new_file:
            head = ["pose", "hand"]
            head += [f"n{i}{a}" for i in range(21) for a in "xyz"]
            head += [f"w{i}{a}" for i in range(21) for a in "xyz"]
            w.writerow(head)
        row = [label, hand]
        row += [round(v, 5) for p in lm_norm for v in p]
        row += [round(v, 5) for p in lm_world for v in p]
        w.writerow(row)


def main():
    cap = cv2.VideoCapture(0)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    if not cap.isOpened():
        raise RuntimeError("Could not open the webcam. Is another app using it?")

    tracker = HandTracker()
    last_saved = ""
    hand_tag = "R"

    while True:
        ok, frame = cap.read()
        if not ok:
            break
        frame = cv2.flip(frame, 1)

        results = tracker.find_hands(frame)
        tracker.draw(frame, results)
        world = tracker.get_world_landmarks(results)
        norm = tracker.get_norm_landmarks(results)

        cv2.putText(frame, "Keys: " + " ".join(f"{k}={v}" for k, v in POSES.items()),
                    (10, 440), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (200, 200, 200), 1)
        cv2.putText(frame, f"Hand: {hand_tag} (press h to switch)", (10, 30),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
        cv2.putText(frame, last_saved, (10, 465),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)

        cv2.imshow("Pose recorder", frame)
        key = cv2.waitKey(1) & 0xFF
        if key == ord("q"):
            break
        if key == ord("h"):
            hand_tag = "L" if hand_tag == "R" else "R"
        if chr(key) in POSES and world is not None:
            save_reading(POSES[chr(key)], hand_tag, world, norm)
            last_saved = f"Saved: {POSES[chr(key)]} ({hand_tag})"

    tracker.close()
    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
