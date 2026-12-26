import time
import cv2 as cv
import mediapipe as mp
import tools.gesture_func as f

from collections import Counter, deque
history = deque(maxlen=7)
confidence = 0

wrist = None
latest_result = None
def on_result(result, output_image, ts):
    global latest_result
    latest_result = result

options = mp.tasks.vision.HandLandmarkerOptions(
    base_options=mp.tasks.BaseOptions(model_asset_path="tools/hand_landmarker.task"),
    running_mode=mp.tasks.vision.RunningMode.LIVE_STREAM,
    num_hands=1,
    result_callback=on_result,
)
marker = mp.tasks.vision.HandLandmarker.create_from_options(options)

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
        return "None", None

    frame = cv.flip(frame, 1)
    rgb = cv.cvtColor(frame, cv.COLOR_BGR2RGB)
    mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
    marker.detect_async(mp_image, time.monotonic_ns() // 1000000)

    gesture = "None"
    result = latest_result

    if result and result.hand_landmarks:
        h, w = frame.shape[:2]
        lm = result.hand_landmarks[0]
        
        global wrist
        wrist = (lm[0].x, lm[0].y)
        gesture = f.classify(lm, w, h)

        pts = [(int(l.x * w), int(l.y * h)) for l in lm]
        for a, b in HAND_CONNECTIONS:
            cv.line(frame, pts[a], pts[b], (255, 255, 255), 2)
        for pt in pts:
            cv.circle(frame, pt, 4, (0, 255, 0), -1)

    history.append(gesture)
    global confidence
    gesture, count = Counter(history).most_common(1)[0]
    confidence = count / len(history)
    return gesture, frame

def close():
    cap.release()
    marker.close()