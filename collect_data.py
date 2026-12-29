
import cv2
import mediapipe as mp
import csv
import os
import numpy as np
import pandas as pd

# -------------------------------
# CONFIGURATION
# -------------------------------

MODEL_PATH = "models/hand_landmarker.task"
DATA_PATH = "data/gesture_data.csv"

GESTURES = {
    ord('0'): "PINCH",
    ord('1'): "OPEN_PALM",
    ord('2'): "PEACE",
    ord('3'): "POINTING",
    ord('4'): "UNKNOWN"
}

SAMPLE_INTERVAL = 5

# -------------------------------
# FEATURE EXTRACTION
# -------------------------------

def extract_features(landmarks):

    # Use wrist as the reference point
    wrist = landmarks[0]

    # Use distance between index and pinky MCP
    # as the palm-size reference
    palm_size = np.sqrt(
        (landmarks[5].x - landmarks[17].x) ** 2 +
        (landmarks[5].y - landmarks[17].y) ** 2 +
        (landmarks[5].z - landmarks[17].z) ** 2
    )

    if palm_size < 1e-6:
        return None

    features = []

    for landmark in landmarks:
        x = (landmark.x - wrist.x) / palm_size
        y = (landmark.y - wrist.y) / palm_size
        z = (landmark.z - wrist.z) / palm_size

        features.extend([x, y, z])

    return features

# -------------------------------
# CREATE CSV IF NEEDED
# -------------------------------

os.makedirs("data", exist_ok=True)

if not os.path.exists(DATA_PATH):
    with open(DATA_PATH, "w", newline="") as file:
        writer = csv.writer(file)

        header = [
            f"feature_{i}" for i in range(63)
        ] + ["label"]

        writer.writerow(header)

# -------------------------------
# MEDIAPIPE INITIALISATION
# -------------------------------

BaseOptions = mp.tasks.BaseOptions
HandLandmarker = mp.tasks.vision.HandLandmarker
HandLandmarkerOptions = mp.tasks.vision.HandLandmarkerOptions
RunningMode = mp.tasks.vision.RunningMode

options = HandLandmarkerOptions(
    base_options=BaseOptions(model_asset_path=MODEL_PATH),
    running_mode=RunningMode.VIDEO,
    num_hands=1
)

# -------------------------------
# DATA COLLECTION
# -------------------------------

with HandLandmarker.create_from_options(options) as landmarker:

    cap = cv2.VideoCapture(0)

    frame_timestamp = 0
    frame_count = 0
    sample_count = 0

    active_gesture = None
    gesture_counts = {
        gesture: 0 for gesture in GESTURES.values()
    }

    print("Gesture data collector started!")
    print("Press 0-4 to select a gesture.")
    print("Press the same key again to stop.")
    print("Press Q to quit.")

    while cap.isOpened():

        success, frame = cap.read()

        if not success:
            break

        rgb_frame = cv2.cvtColor(
            frame, cv2.COLOR_BGR2RGB
        )

        mp_image = mp.Image(
            image_format=mp.ImageFormat.SRGB,
            data=rgb_frame
        )

        result = landmarker.detect_for_video(
            mp_image,
            frame_timestamp
        )

        frame_timestamp += 33
        frame_count += 1

        # Display detected hand
        if result.hand_landmarks:

            hand_landmarks = result.hand_landmarks[0]

            height, width, _ = frame.shape

            points = []

            for landmark in hand_landmarks:
                x = int(landmark.x * width)
                y = int(landmark.y * height)
                points.append((x, y))

            # Draw hand connections
            connections = [
                (0, 1), (1, 2), (2, 3), (3, 4),
                (0, 5), (5, 6), (6, 7), (7, 8),
                (5, 9), (9, 10), (10, 11), (11, 12),
                (9, 13), (13, 14), (14, 15), (15, 16),
                (13, 17), (17, 18), (18, 19), (19, 20),
                (0, 17)
            ]

            for start, end in connections:
                cv2.line(
                    frame,
                    points[start],
                    points[end],
                    (255, 0, 255),
                    2
                )

            for point in points:
                cv2.circle(
                    frame, point, 5, (0, 255, 0), -1
                )

            # Save samples when collection is active
            if active_gesture is not None:

                if frame_count % SAMPLE_INTERVAL == 0:

                    features = extract_features(
                        hand_landmarks
                    )

                    if features is not None:

                        with open(DATA_PATH, "a", newline="") as file:
                            writer = csv.writer(file)

                            writer.writerow(
                                features + [active_gesture]
                            )

                        gesture_counts[active_gesture] += 1

        # Display current status
        status = active_gesture if active_gesture else "NOT RECORDING"

        cv2.putText(
            frame,
            f"Mode: {status}",
            (20, 35),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.8,
            (0, 255, 255),
            2
        )

        cv2.putText(
            frame,
            f"Samples: {sum(gesture_counts.values())}",
            (20, 70),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (0, 255, 0),
            2
        )

        cv2.imshow("Gesture Data Collector", frame)

        key = cv2.waitKey(1) & 0xFF

        if key == ord('q'):
            break

        elif key in GESTURES:

            selected_gesture = GESTURES[key]

            if active_gesture == selected_gesture:
                active_gesture = None
                print("Stopped:", selected_gesture)

            else:
                active_gesture = selected_gesture
                print("Recording:", selected_gesture)

    cap.release()
    cv2.destroyAllWindows()

    print("\nCollection summary:")

    for gesture, count in gesture_counts.items():
        print(gesture, ":", count)

    print("Dataset saved at:", DATA_PATH)
