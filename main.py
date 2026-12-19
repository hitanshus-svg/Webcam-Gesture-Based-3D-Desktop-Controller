"""Live demo: skeleton + stable gesture label with confidence.

Press q to quit.
"""
import time
import cv2
from hand_tracker import HandTracker
from gestures import classify_gesture
from smoother import GestureSmoother, NO_HAND

WIDTH, HEIGHT = 640, 480


def main():
    cap = cv2.VideoCapture(0)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, WIDTH)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, HEIGHT)
    if not cap.isOpened():
        raise RuntimeError("Could not open the webcam. Is another app using it?")

    tracker = HandTracker()
    smoother = GestureSmoother()
    prev_time = time.time()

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

        raw = NO_HAND
        if world is not None:
            raw = classify_gesture(world, norm, w, h)
        gesture, confidence = smoother.update(raw)

        cv2.putText(frame, f"Gesture: {gesture}", (10, 70),
                    cv2.FONT_HERSHEY_SIMPLEX, 1.0, (255, 200, 0), 2)
        cv2.putText(frame, f"Confidence: {confidence:.0%}   (raw: {raw})", (10, 100),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 200, 0), 2)

        now = time.time()
        fps = 1 / (now - prev_time) if now > prev_time else 0
        prev_time = now
        cv2.putText(frame, f"FPS: {int(fps)}", (10, 30),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 255, 0), 2)

        cv2.imshow("Gesture Controller - Day 4", frame)
        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

    tracker.close()
    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
