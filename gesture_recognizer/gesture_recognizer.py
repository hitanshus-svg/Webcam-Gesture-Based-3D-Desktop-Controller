import cv2 as cv
import time
import mediapipe as mp

BaseOptions = mp.tasks.BaseOptions
GestureRecognizer = mp.tasks.vision.GestureRecognizer
GestureRecognizerOptions = mp.tasks.vision.GestureRecognizerOptions
VisionRunningMode = mp.tasks.vision.RunningMode

latest_result = None

def on_result(result, output_image, timestamp_ms):
    global latest_result
    latest_result = result

options = GestureRecognizerOptions(
    base_options=BaseOptions(model_asset_path="gesture_recognizer/gesture_recognizer.task"),
    running_mode=VisionRunningMode.LIVE_STREAM,
    num_hands=2,
    result_callback=on_result,
)

HAND_CONNECTIONS = [
    (0, 1), (1, 2), (2, 3), (3, 4),
    (0, 5), (5, 6), (6, 7), (7, 8),
    (5, 9), (9, 10), (10, 11), (11, 12),
    (9, 13), (13, 14), (14, 15), (15, 16),
    (13, 17), (17, 18), (18, 19), (19, 20),
    (0, 17),
]

cap = cv.VideoCapture(0)
if not cap.isOpened():
    print("Cannot open camera")
    exit()

with GestureRecognizer.create_from_options(options) as recognizer:
    while True:
        ret, frame = cap.read()
        if not ret:
            print("Can't receive frame. Exiting ...")
            break

        frame = cv.flip(frame, 1)
        rgb = cv.cvtColor(frame, cv.COLOR_BGR2RGB)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)

        ts = time.monotonic_ns() // 1_000_000
        recognizer.recognize_async(mp_image, ts)

        annotated = frame.copy()

        result = latest_result
        left_gesture = "None"
        right_gesture = "None"

        if result and result.hand_landmarks:
            h, w = annotated.shape[:2]

            for i, hand in enumerate(result.hand_landmarks):
                pts = [(int(lm.x * w), int(lm.y * h)) for lm in hand]
                for a, b in HAND_CONNECTIONS:
                    cv.line(annotated, pts[a], pts[b], (255, 255, 255), 2)
                for p in pts:
                    cv.circle(annotated, p, 4, (0, 255, 0), -1)

                side = result.handedness[i][0].category_name
                gesture = result.gestures[i][0].category_name
                if side == "Left":
                    left_gesture = gesture
                else:
                    right_gesture = gesture

        h, w = annotated.shape[:2]
        cv.putText(annotated, f"Left hand : {left_gesture}", (10, 30),
                   cv.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)
        cv.putText(annotated, f"Right hand : {right_gesture}", (10, 65),
                   cv.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)

        combined = cv.hconcat([frame, annotated])
        cv.imshow("recording | result", combined)
        if cv.waitKey(1) == ord("q"):
            break

cap.release()
cv.destroyAllWindows()