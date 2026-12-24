"""Part 1 of the project: gesture detection only.

This file knows about the webcam image and MediaPipe. It does NOT know about
Three.js or pyautogui, so you can swap the action layer later without
touching it.
"""
import cv2
import mediapipe as mp


class HandTracker:
    def __init__(self, max_hands=1, detection_conf=0.7, tracking_conf=0.6,
                 model_complexity=1):
        self._mp_hands = mp.solutions.hands
        self._drawer = mp.solutions.drawing_utils
        self._hands = self._mp_hands.Hands(
            static_image_mode=False,       # video mode: track between frames
            max_num_hands=max_hands,
            model_complexity=model_complexity,   # 0 = faster, 1 = more accurate
            min_detection_confidence=detection_conf,
            min_tracking_confidence=tracking_conf,
        )

    def find_hands(self, frame_bgr):
        """Run MediaPipe on one frame. Returns the raw results object."""
        # OpenCV gives BGR images, MediaPipe expects RGB.
        frame_rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
        return self._hands.process(frame_rgb)

    def draw(self, frame_bgr, results):
        """Draw the 21-point skeleton on the frame (in place)."""
        if results.multi_hand_landmarks:
            for hand in results.multi_hand_landmarks:
                self._drawer.draw_landmarks(
                    frame_bgr, hand, self._mp_hands.HAND_CONNECTIONS
                )

    def get_landmarks(self, results, frame_shape):
        """Return a list of 21 (x_pixel, y_pixel) points, or None if no hand."""
        if not results.multi_hand_landmarks:
            return None
        h, w = frame_shape[:2]
        hand = results.multi_hand_landmarks[0]
        return [(int(p.x * w), int(p.y * h)) for p in hand.landmark]

    def get_world_landmarks(self, results):
        """Return 21 (x, y, z) points in real-world metres, or None.

        Unlike pixel coordinates, these are true 3D positions, so finger
        bends are measured correctly even when your hand is sideways,
        tilted, or pointing at the camera.
        """
        if not results.multi_hand_world_landmarks:
            return None
        hand = results.multi_hand_world_landmarks[0]
        return [(p.x, p.y, p.z) for p in hand.landmark]

    def get_norm_landmarks(self, results):
        """Return 21 (x, y, z) points: x and y are 0-1 across the image,
        z is depth relative to the wrist. Used for recording data."""
        if not results.multi_hand_landmarks:
            return None
        hand = results.multi_hand_landmarks[0]
        return [(p.x, p.y, p.z) for p in hand.landmark]

    def close(self):
        self._hands.close()
