"""Show the recognised gesture for each hand live. Press q to quit."""

import time

import cv2

from src.features import hand_features, to_pixels
from src.gestures import NO_GESTURE, classify, pinch_limit
from src.hand_tracker import HandTracker, draw_hand
from src.smoothing import GestureSmoother
from src.webcam import open_camera, update_fps

WINDOW_NAME = "Live gestures"


def read_gesture(landmarks, width, height, current):
    """Go from 21 landmarks to a gesture name."""
    points = [(p.x, p.y, p.z) for p in landmarks]
    features = hand_features(to_pixels(points, width, height))
    return classify(features, pinch_limit(current))


def main():
    tracker = HandTracker()
    smoothers = {"Left": GestureSmoother(), "Right": GestureSmoother()}
    camera = None
    fps = 0.0

    try:
        camera = open_camera()
        previous_time = time.perf_counter()
        while True:
            success, frame = camera.read()
            if not success:
                print("Could not read a frame from the camera.")
                break

            frame = cv2.flip(frame, 1)
            height, width = frame.shape[:2]
            hands = tracker.find_hands(frame)

            for side, landmarks in zip(tracker.sides, hands):
                draw_hand(frame, landmarks)
                smoother = smoothers[side]
                raw = read_gesture(landmarks, width, height, smoother.current)
                gesture = smoother.update(raw)
                wrist = landmarks[0]
                position = (int(wrist.x * width) - 40, int(wrist.y * height) - 15)
                cv2.putText(frame, gesture, position,
                            cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 255, 255), 2)

            # A hand we can't see counts as "none", so its old gesture fades out.
            for side, smoother in smoothers.items():
                if side not in tracker.sides:
                    smoother.update(NO_GESTURE)

            now = time.perf_counter()
            fps = update_fps(fps, now - previous_time)
            previous_time = now
            cv2.putText(frame, f"FPS: {fps:.0f}  Hands: {len(hands)}", (10, 30),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
            cv2.imshow(WINDOW_NAME, frame)

            if cv2.waitKey(1) & 0xFF == ord("q"):
                break
    finally:
        if camera is not None:
            camera.release()
        tracker.close()
        cv2.destroyAllWindows()
        print(f"Last FPS: {fps:.1f}")


if __name__ == "__main__":
    main()