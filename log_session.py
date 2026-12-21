"""Session logger: records what the program thinks, frame by frame.

Use it to find out WHY a gesture is slow or wrong.
  l       start / stop recording
  1-6     tell the logger what pose you are really showing (the "truth"):
          1 open_palm  2 fist  3 pointing  4 peace  5 pinch  6 other  7 three
  q       quit
Writes session_log.csv in the same folder as this script and prints
its full path when you start.
"""
import csv
import os
import time
import cv2
from hand_tracker import HandTracker
from hand_features import FINGERS, extension_ratio, pinch_ratio
from gestures import classify_gesture
from smoother import GestureSmoother, NO_HAND

# Saved next to this script, whichever folder PowerShell is currently in.
LOG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                        "session_log.csv")
TRUTH = {"1": "open_palm", "2": "fist", "3": "pointing",
         "4": "peace", "5": "pinch", "6": "other", "7": "three"}


def main():
    cap = cv2.VideoCapture(0)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    if not cap.isOpened():
        raise RuntimeError("Could not open the webcam. Is another app using it?")

    tracker = HandTracker()
    smoother = GestureSmoother()
    recording, truth, t0 = False, "none", time.time()
    new_file = not os.path.exists(LOG_FILE)
    log = open(LOG_FILE, "a", newline="")
    print("Logging to:", LOG_FILE)
    writer = csv.writer(log)
    if new_file:
        writer.writerow(["time", "truth", "raw", "stable", "confidence",
                         "index", "middle", "ring", "pinky", "pinch"])

    while True:
        ok, frame = cap.read()
        if not ok:
            break
        frame = cv2.flip(frame, 1)
        h, w = frame.shape[:2]
        results = tracker.find_hands(frame)
        tracker.draw(frame, results)
        world = tracker.get_world_landmarks(results)
        norm = tracker.get_norm_landmarks(results)

        raw, ratios, pinch = NO_HAND, [""] * 4, ""
        if world is not None:
            raw = classify_gesture(world, norm, w, h)
            ratios = [round(extension_ratio(world, pip, tip), 2)
                      for _, pip, tip in FINGERS]
            pinch = round(pinch_ratio(norm, w, h), 2)
        stable, conf = smoother.update(raw)

        if recording:
            writer.writerow([round(time.time() - t0, 3), truth, raw, stable,
                             round(conf, 2)] + ratios + [pinch])
            log.flush()   # write to disk right away, so nothing is lost

        cv2.putText(frame, f"Gesture: {stable}", (10, 40),
                    cv2.FONT_HERSHEY_SIMPLEX, 1.0, (255, 200, 0), 2)
        cv2.putText(frame, f"Truth: {truth}", (10, 75),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 255), 2)
        cv2.putText(frame, "REC" if recording else "not recording (press l)",
                    (10, 110), cv2.FONT_HERSHEY_SIMPLEX, 0.7,
                    (0, 0, 255) if recording else (200, 200, 200), 2)
        cv2.putText(frame, "1 open 2 fist 3 point 4 peace 5 pinch 6 other 7 three",
                    (10, 465), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 200, 200), 1)

        cv2.imshow("Session logger", frame)
        key = cv2.waitKey(1) & 0xFF
        if key == ord("q"):
            break
        if key == ord("l"):
            recording = not recording
            if recording:
                t0 = time.time()
        if chr(key) in TRUTH:
            truth = TRUTH[chr(key)]

    log.close()
    tracker.close()
    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
