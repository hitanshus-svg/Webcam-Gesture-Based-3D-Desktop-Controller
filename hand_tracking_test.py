
import cv2
import mediapipe as mp

MODEL_PATH = "models/hand_landmarker.task"

# Initialise MediaPipe
BaseOptions = mp.tasks.BaseOptions
HandLandmarker = mp.tasks.vision.HandLandmarker
HandLandmarkerOptions = mp.tasks.vision.HandLandmarkerOptions
RunningMode = mp.tasks.vision.RunningMode

options = HandLandmarkerOptions(
    base_options=BaseOptions(model_asset_path=MODEL_PATH),
    running_mode=RunningMode.VIDEO,
    num_hands=2
)

import math


import math

def recognize_gesture(landmarks, frame_width=640, frame_height=480):

    index = landmarks[8].y < landmarks[6].y
    middle = landmarks[12].y < landmarks[10].y
    ring = landmarks[16].y < landmarks[14].y
    pinky = landmarks[20].y < landmarks[18].y

    # Thumb and index fingertip distance in pixels
    thumb_tip = landmarks[4]
    index_tip = landmarks[8]

    distance = math.hypot(
        (thumb_tip.x - index_tip.x) * frame_width,
        (thumb_tip.y - index_tip.y) * frame_height
    )

    # Use palm width as a reference
    palm_width = math.hypot(
        (landmarks[5].x - landmarks[17].x) * frame_width,
        (landmarks[5].y - landmarks[17].y) * frame_height
    )

    pinch_ratio = distance / palm_width if palm_width > 0 else 1

    if pinch_ratio < 0.35:
        return "PINCH"

    elif index and middle and ring and pinky:
        return "OPEN PALM"

    elif index and middle and not ring and not pinky:
        return "PEACE"

    elif index and not middle and not ring and not pinky:
        return "POINTING"

    else:
        return "UNKNOWN"

# Connections between hand landmarks
connections = [
    (0, 1), (1, 2), (2, 3), (3, 4),
    (0, 5), (5, 6), (6, 7), (7, 8),
    (5, 9), (9, 10), (10, 11), (11, 12),
    (9, 13), (13, 14), (14, 15), (15, 16),
    (13, 17), (17, 18), (18, 19), (19, 20),
    (0, 17)
]

# Start hand detector
with HandLandmarker.create_from_options(options) as landmarker:

    cap = cv2.VideoCapture(0)
    frame_timestamp = 0

    print("Hand tracking started! Press Q to quit.")

    while cap.isOpened():
        success, frame = cap.read()

        if not success:
            break

        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

        mp_image = mp.Image(
            image_format=mp.ImageFormat.SRGB,
            data=rgb_frame
        )

        result = landmarker.detect_for_video(
            mp_image,
            frame_timestamp
        )

        frame_timestamp += 33

        # Draw hand skeleton
        if result.hand_landmarks:
            for hand_landmarks in result.hand_landmarks:

                height, width, _ = frame.shape
                points = []

                for landmark in hand_landmarks:
                    x = int(landmark.x * width)
                    y = int(landmark.y * height)
                    points.append((x, y))

                gesture = recognize_gesture(hand_landmarks)

                cv2.putText(
                frame,
                gesture,
                (30, 50),
                cv2.FONT_HERSHEY_SIMPLEX,
                1,
                (0, 255, 255),
                2
                )

                # Draw connecting lines
                for start, end in connections:
                    cv2.line(
                        frame,
                        points[start],
                        points[end],
                        (255, 0, 255),
                        2
                    )

                # Draw landmark points
                for point in points:
                    cv2.circle(frame, point, 5, (0, 255, 0), -1)

        # Display webcam feed
        cv2.imshow("Gesture Controller - Hand Tracking", frame)

        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()
