"""Find hands in webcam frames and draw their 21 landmarks. Press q to quit."""

import time
from pathlib import Path

import cv2
import mediapipe as mp
from mediapipe.tasks import python as mp_tasks
from mediapipe.tasks.python import vision

from src.webcam import open_camera, update_fps

MODEL_PATH = Path(__file__).resolve().parent.parent / "models" / "hand_landmarker.task"
WINDOW_NAME = "Hand tracking"

# Pairs of landmark numbers to join with lines.
CONNECTIONS = [
    (0, 1), (1, 2), (2, 3), (3, 4),            # thumb
    (0, 5), (5, 6), (6, 7), (7, 8),            # index finger
    (9, 10), (10, 11), (11, 12),               # middle finger
    (13, 14), (14, 15), (15, 16),              # ring finger
    (0, 17), (17, 18), (18, 19), (19, 20),     # little finger
    (5, 9), (9, 13), (13, 17),                 # palm
]


class HandTracker:
    """Wrap the MediaPipe Hand Landmarker for live video."""

    def __init__(self, model_path=MODEL_PATH, max_hands=2):
        if not Path(model_path).exists():
            raise FileNotFoundError(f"Hand model not found: {model_path}")
        options = vision.HandLandmarkerOptions(
            base_options=mp_tasks.BaseOptions(
                model_asset_buffer=Path(model_path).read_bytes()
            ),
            running_mode=vision.RunningMode.VIDEO,
            num_hands=max_hands,
        )
        self._landmarker = vision.HandLandmarker.create_from_options(options)
        self._last_timestamp = -1
        self.sides = []

    def find_hands(self, frame):
        """Return a list of hands, each a list of 21 landmarks."""
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)

        # MediaPipe needs every timestamp to be larger than the previous one.
        timestamp = max(int(time.perf_counter() * 1000), self._last_timestamp + 1)
        self._last_timestamp = timestamp

        result = self._landmarker.detect_for_video(image, timestamp)
        self.sides = [side[0].category_name for side in result.handedness]
        if len(self.sides) == 2 and self.sides[0] == self.sides[1]:
            # MediaPipe sometimes gives both hands the same side.
            self.sides = ["Left", "Right"]
        return result.hand_landmarks

    def close(self):
        self._landmarker.close()


def draw_hand(frame, landmarks):
    """Draw one hand's skeleton on the frame."""
    height, width = frame.shape[:2]
    points = [(int(p.x * width), int(p.y * height)) for p in landmarks]

    for start, end in CONNECTIONS:
        cv2.line(frame, points[start], points[end], (255, 255, 255), 2)
    for point in points:
        cv2.circle(frame, point, 4, (0, 200, 0), -1)


def main():
    tracker = HandTracker()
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
            hands = tracker.find_hands(frame)
            for landmarks in hands:
                draw_hand(frame, landmarks)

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