"""Webcam + MediaPipe Hand Landmarker with stable gesture recognition.

Also streams the gesture and smoothed hand position to the browser
over a WebSocket, so a Three.js scene can react to it.

Press 'q' in the video window to quit.
"""
import os
import time
import urllib.request

import cv2
import mediapipe as mp
from mediapipe.tasks import python as mp_python
from mediapipe.tasks.python import vision

from gestures import (
    GestureDebouncer,
    PositionSmoother,
    classify_gesture,
    hand_position,
    pinch_ratio,
)
from ws_server import GestureServer

MODEL_PATH = "hand_landmarker.task"
MODEL_URL = (
    "https://storage.googleapis.com/mediapipe-models/"
    "hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task"
)

# Pairs of landmark indices that form the hand skeleton
CONNECTIONS = [
    (0, 1), (1, 2), (2, 3), (3, 4),          # thumb
    (0, 5), (5, 6), (6, 7), (7, 8),          # index
    (5, 9), (9, 10), (10, 11), (11, 12),     # middle
    (9, 13), (13, 14), (14, 15), (15, 16),   # ring
    (13, 17), (17, 18), (18, 19), (19, 20),  # pinky
    (0, 17),                                 # palm edge
]


def ensure_model():
    if not os.path.exists(MODEL_PATH):
        print("Downloading hand landmarker model (one time only)...")
        urllib.request.urlretrieve(MODEL_URL, MODEL_PATH)
        print("Model saved as", MODEL_PATH)


def draw_hand(frame, landmarks):
    h, w, _ = frame.shape
    points = [(int(lm.x * w), int(lm.y * h)) for lm in landmarks]
    for a, b in CONNECTIONS:
        cv2.line(frame, points[a], points[b], (0, 255, 0), 2)
    for p in points:
        cv2.circle(frame, p, 4, (0, 0, 255), -1)


def main():
    ensure_model()

    server = GestureServer()
    server.start()

    options = vision.HandLandmarkerOptions(
        base_options=mp_python.BaseOptions(model_asset_path=MODEL_PATH),
        running_mode=vision.RunningMode.VIDEO,
        num_hands=1,
    )

    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("Could not open the webcam. Close other apps using it and try again.")
        return

    debouncer = GestureDebouncer()
    smoother = PositionSmoother()

    prev_time = time.time()
    with vision.HandLandmarker.create_from_options(options) as landmarker:
        while True:
            ok, frame = cap.read()
            if not ok:
                break

            frame = cv2.flip(frame, 1)  # mirror view
            h, w, _ = frame.shape
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)

            timestamp_ms = int(time.time() * 1000)
            result = landmarker.detect_for_video(mp_image, timestamp_ms)

            if result.hand_landmarks:
                hand = result.hand_landmarks[0]
                draw_hand(frame, hand)

                gesture = debouncer.update(classify_gesture(hand))

                sx, sy = smoother.update(*hand_position(hand))
                cv2.circle(frame, (int(sx * w), int(sy * h)), 10, (0, 255, 255), 2)
                status = "Hand: detected"
                cv2.putText(frame, f"Pinch ratio: {pinch_ratio(hand):.2f}", (10, 120),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.7, (200, 200, 200), 2)

                server.broadcast({"hand": True, "gesture": gesture, "x": sx, "y": sy})
            else:
                gesture = debouncer.update("None")
                smoother.reset()
                status = "Hand: not detected"

                server.broadcast({"hand": False, "gesture": "None", "x": 0.5, "y": 0.5})

            now = time.time()
            fps = 1 / (now - prev_time) if now > prev_time else 0
            prev_time = now

            cv2.putText(frame, f"FPS: {fps:.0f}", (10, 30),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 0), 2)
            cv2.putText(frame, status, (10, 60),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 0), 2)
            cv2.putText(frame, f"Gesture: {gesture}", (10, 90),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 200, 255), 2)

            cv2.imshow("Hand Tracking", frame)
            if cv2.waitKey(1) & 0xFF == ord("q"):
                break

    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
