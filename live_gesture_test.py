import cv2
import mediapipe as mp
import numpy as np
import joblib
import time
import pandas as pd

# Load trained ML model
model = joblib.load("models/gesture_model_v2.pkl")

print("Gesture model loaded successfully!")

# MediaPipe setup

BaseOptions = mp.tasks.BaseOptions
HandLandmarker = mp.tasks.vision.HandLandmarker
HandLandmarkerOptions = mp.tasks.vision.HandLandmarkerOptions
RunningMode = mp.tasks.vision.RunningMode

options = HandLandmarkerOptions(
    base_options=BaseOptions(
        model_asset_path="models/hand_landmarker.task"
    ),
    running_mode=RunningMode.VIDEO,
    num_hands=1
)

landmarker = HandLandmarker.create_from_options(options)

print("MediaPipe initialized successfully!")

def extract_features(landmarks):

    # Use wrist as the reference point
    wrist = landmarks[0]

    # Calculate palm size
    palm_size = np.sqrt(
        (landmarks[5].x - landmarks[17].x) ** 2 +
        (landmarks[5].y - landmarks[17].y) ** 2 +
        (landmarks[5].z - landmarks[17].z) ** 2
    )

    if palm_size < 1e-6:
        return None

    features = []

    # Normalize all 21 landmarks
    for landmark in landmarks:

        x = (landmark.x - wrist.x) / palm_size
        y = (landmark.y - wrist.y) / palm_size
        z = (landmark.z - wrist.z) / palm_size

        features.extend([x, y, z])

    return np.array(features).reshape(1, -1)

# Start webcam
cap = cv2.VideoCapture(0)

if not cap.isOpened():
    print("Error: Could not access webcam.")
    exit()

print("Webcam started! Press Q to quit.")

frame_timestamp = 0

while True:
    success, frame = cap.read()

    if not success:
        print("Failed to capture frame.")
        break

    # Convert frame to RGB
    rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

    # Create MediaPipe image
    mp_image = mp.Image(
        image_format=mp.ImageFormat.SRGB,
        data=rgb_frame
    )

    # Detect hand
    frame_timestamp += 33
    result = landmarker.detect_for_video(
        mp_image,
        frame_timestamp
    )

    gesture = "NO HAND"

    if result.hand_landmarks:
        handedness = result.handedness[0][0].category_name

        print("Detected hand:", handedness)
        landmarks = result.hand_landmarks[0]

        features = extract_features(landmarks)


        if features is not None:
            feature_columns = [f"feature_{i}" for i in range(63)]

            features_df = pd.DataFrame(
            np.array(features).reshape(1, 63),
            columns=feature_columns
        )

            probabilities = model.predict_proba(features_df)[0]

            top_indices = np.argsort(probabilities)[::-1][:3]

            print("\n--- LIVE PREDICTIONS ---")

            for i in top_indices:
                print(
                    f"{model.classes_[i]}: "
                    f"{probabilities[i] * 100:.2f}%"
                )

            gesture = model.classes_[np.argmax(probabilities)]

        # Draw hand landmarks
        for landmark in landmarks:
            x = int(landmark.x * frame.shape[1])
            y = int(landmark.y * frame.shape[0])

            cv2.circle(frame, (x, y), 5, (0, 255, 0), -1)

    # Display predicted gesture
    cv2.putText(
        frame,
        f"Gesture: {gesture}",
        (30, 50),
        cv2.FONT_HERSHEY_SIMPLEX,
        1,
        (255, 0, 255),
        2
    )

    cv2.imshow("Live Gesture Recognition", frame)

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

# Cleanup
cap.release()
landmarker.close()
cv2.destroyAllWindows()