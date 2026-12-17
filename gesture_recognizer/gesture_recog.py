import time
import cv2 as cv
import mediapipe as mp

BaseOptions = mp.tasks.BaseOptions
GestureRecognizer = mp.tasks.vision.GestureRecognizer
GestureRecognizerOptions = mp.tasks.vision.GestureRecognizerOptions
VisionRunningMode = mp.tasks.vision.RunningMode

latest_result = None
def on_result(result, output_image, ts):
    global latest_result
    latest_result = result

options = GestureRecognizerOptions(
    base_options=BaseOptions(model_asset_path="gesture_recognizer/gesture_recognizer.task"),
    running_mode=VisionRunningMode.LIVE_STREAM,
    num_hands=1,
    result_callback=on_result,
)

recognizer = GestureRecognizer.create_from_options(options)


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

def capture():
    ret, frame = cap.read()
    if not ret:
        print("Cannot receive frame")
        return "None", None

    frame = cv.flip(frame, 1)
    rgb = cv.cvtColor(frame, cv.COLOR_BGR2RGB)
    mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)

    ts = time.monotonic_ns() // 1000000
    recognizer.recognize_async(mp_image, ts)

    annotated = frame.copy()

    result = latest_result
    gesture = "None"

    
    if result and result.hand_landmarks:
        h, w = annotated.shape[:2]

        gesture = result.gestures[0][0].category_name
        hand_landmark = result.hand_landmarks[0];

        pts = [(int(lm.x * w), int(lm.y * h)) for lm in hand_landmark]
        for a, b in HAND_CONNECTIONS:
            cv.line(annotated, pts[a], pts[b], (255, 255, 255), 2)
        for p in pts:
            cv.circle(annotated, p, 4, (0, 255, 0), -1)

    return gesture, annotated

def close():
    cap.release()
    recognizer.close()

'''
result = recognizer.recognize(mp_image)

result.hand_landmarks          # list[list[NormalizedLandmark]]  — 21 points per detected hand
result.hand_world_landmarks    # list[list[Landmark]]            — 3D world coords in meters
result.gestures                # list[list[Category]]            — top gesture labels & confidence scores
result.handedness              # list[list[Category]]            — "Left" or "Right" per detected hand
'''