import time
import cv2
import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision
from huggingface_hub import hf_hub_download

HAND_CONNECTIONS = [
    (0, 1), (1, 2), (2, 3), (3, 4),        
    (0, 5), (5, 6), (6, 7), (7, 8),        
    (5, 9), (9, 10), (10, 11), (11, 12),   
    (9, 13), (13, 14), (14, 15), (15, 16), 
    (13, 17), (17, 18), (18, 19), (19, 20),
    (0, 17)                                
]

class HandTracker:
    def __init__(self, num_hands: int = 1, min_confidence: float = 0.6):

        model_path = hf_hub_download(
            repo_id="litert-community/MediaPipe-HandLandmarker-Full",
            filename="hand_landmarker.task",
        )

        base_options = python.BaseOptions(model_asset_path=model_path)
        options = vision.HandLandmarkerOptions(
            base_options=base_options,
            running_mode=vision.RunningMode.VIDEO,
            num_hands=num_hands,
            min_hand_detection_confidence=min_confidence,
            min_hand_presence_confidence=min_confidence,
            min_tracking_confidence=min_confidence,
        )
        self.detector = vision.HandLandmarker.create_from_options(options)
        self._last_timestamp_ms = 0

    def process_frame(self, bgr_frame):
        """Run MediaPipe HandLandmarker on a BGR OpenCV frame."""
        rgb_frame = cv2.cvtColor(bgr_frame, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_frame)

        timestamp_ms = int(time.monotonic() * 1000)
        if timestamp_ms <= self._last_timestamp_ms:
            timestamp_ms = self._last_timestamp_ms + 1
        self._last_timestamp_ms = timestamp_ms

        return self.detector.detect_for_video(mp_image, timestamp_ms)

    def draw_landmarks(self, bgr_frame, detection_result):
        """Draw the 21 hand landmarks and bone connections on the frame."""
        if not detection_result.hand_landmarks:
            return bgr_frame

        h, w, _ = bgr_frame.shape

        for idx, hand_landmarks in enumerate(detection_result.hand_landmarks):
            points = [(int(lm.x * w), int(lm.y * h)) for lm in hand_landmarks]

            for start_idx, end_idx in HAND_CONNECTIONS:
                cv2.line(bgr_frame, points[start_idx], points[end_idx], (0, 255, 200), 2)

            for i, (px, py) in enumerate(points):
                color = (0, 120, 255) if i in (4, 8, 12, 16, 20) else (255, 255, 255)
                cv2.circle(bgr_frame, (px, py), 5, color, -1)

            if detection_result.handedness:
                label = detection_result.handedness[idx][0].category_name
                wrist_x, wrist_y = points[0]
                cv2.putText(
                    bgr_frame,
                    label,
                    (wrist_x - 20, wrist_y + 30),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.7,
                    (0, 255, 200),
                    2,
                )

        return bgr_frame

    def close(self):
        self.detector.close()