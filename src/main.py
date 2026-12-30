from __future__ import annotations

from collections import deque
import ctypes
from pathlib import Path
import sys
import time
import urllib.request

import cv2
import mediapipe as mp

from src.gesture_recognizer import GesturePipeline, GestureResult
from src.ws_server import ActionMapper, GestureWebSocketServer

WINDOW_NAME = "Week 3 - Stark Expo 3D Hologram Controller"
MODEL_PATH = Path(__file__).resolve().parent.parent / "models" / "hand_landmarker.task"
MODEL_URL = (
    "https://storage.googleapis.com/mediapipe-models/"
    "hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task"
)

STATE_COLORS = {
    "IDLE": (170, 170, 170),       # Gray
    "CONFIRMING": (0, 200, 255),   # Amber
    "CONFIRMED": (80, 235, 120),   # Green
}


def ensure_model() -> Path:
    if not MODEL_PATH.exists():
        MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
        print("Downloading MediaPipe hand_landmarker.task...")
        urllib.request.urlretrieve(MODEL_URL, MODEL_PATH)
    return MODEL_PATH


def draw_gesture_hud(
    frame,
    result: GestureResult,
    fps: float,
    ws_clients: int,
    ws_rtt_ms: float,
) -> None:
    """Draw a semi-transparent HUD and gesture-specific visual feedback."""
    overlay = frame.copy()
    cv2.rectangle(overlay, (12, 12), (390, 188), (20, 22, 28), -1)
    cv2.addWeighted(overlay, 0.72, frame, 0.28, 0, frame)

    color = STATE_COLORS.get(result.state, (200, 200, 200))
    display_name = (
        result.gesture if result.state == "CONFIRMED"
        else result.candidate if result.state == "CONFIRMING"
        else "NONE"
    ).replace("_", " ")

    # Header: Gesture name & FPS
    cv2.putText(frame, f"GESTURE: {display_name}", (24, 46), cv2.FONT_HERSHEY_SIMPLEX, 0.75, color, 2, cv2.LINE_AA)
    cv2.putText(frame, f"FPS: {fps:.1f}", (288, 46), cv2.FONT_HERSHEY_SIMPLEX, 0.58, (220, 220, 220), 1, cv2.LINE_AA)

    # State & Confidence
    conf_pct = int(round(result.confidence * 100))
    cv2.putText(frame, f"STATE: {result.state}", (24, 80), cv2.FONT_HERSHEY_SIMPLEX, 0.58, color, 2, cv2.LINE_AA)
    cv2.putText(frame, f"CONF: {conf_pct}%", (265, 80), cv2.FONT_HERSHEY_SIMPLEX, 0.58, (235, 235, 235), 1, cv2.LINE_AA)

    # Confirmation progress bar
    bar_x, bar_y, bar_w, bar_h = 24, 96, 350, 12
    cv2.rectangle(frame, (bar_x, bar_y), (bar_x + bar_w, bar_y + bar_h), (60, 65, 75), -1)
    fill_w = int(bar_w * result.confirm_progress)
    if fill_w > 0:
        cv2.rectangle(frame, (bar_x, bar_y), (bar_x + fill_w, bar_y + bar_h), color, -1)

    # Metric & shortcut footer
    pinch_val = result.metrics.get("pinch_ratio")
    footer = (
        f"Pinch: {pinch_val:.2f}  |  [F] Fullscreen  [Q] Quit"
        if pinch_val is not None
        else "No hand detected  |  [F] Fullscreen  [Q] Quit"
    )
    cv2.putText(frame, footer, (24, 138), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (180, 185, 195), 1, cv2.LINE_AA)

    # WebSocket status
    ws_text = f"WS Clients: {ws_clients}  |  RTT: {ws_rtt_ms:.1f} ms"
    cv2.putText(frame, ws_text, (24, 172), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (120, 230, 255), 1, cv2.LINE_AA)

    # On-hand visual cues using smoothed coordinates
    if result.smoothed_pts is not None:
        pts = result.smoothed_pts.astype(int)
        if result.gesture == "PINCH" or (pinch_val is not None and pinch_val < 0.40):
            p_thumb = tuple(pts[4])
            p_index = tuple(pts[8])
            mid = ((p_thumb[0] + p_index[0]) // 2, (p_thumb[1] + p_index[1]) // 2)
            line_color = (80, 235, 120) if result.gesture == "PINCH" else (0, 200, 255)
            cv2.line(frame, p_thumb, p_index, line_color, 2, cv2.LINE_AA)
            cv2.circle(frame, mid, 7, line_color, -1, cv2.LINE_AA)
        elif result.gesture == "POINTING":
            cv2.circle(frame, tuple(pts[8]), 12, (80, 235, 120), 2, cv2.LINE_AA)
            cv2.circle(frame, tuple(pts[8]), 4, (255, 255, 255), -1, cv2.LINE_AA)
        elif result.gesture == "THUMBS_UP":
            cv2.arrowedLine(frame, tuple(pts[2]), tuple(pts[4]), (80, 235, 120), 3, cv2.LINE_AA, tipLength=0.35)


def main() -> None:
    model_path = ensure_model()
    options = mp.tasks.vision.HandLandmarkerOptions(
        base_options=mp.tasks.BaseOptions(model_asset_path=str(model_path)),
        running_mode=mp.tasks.vision.RunningMode.VIDEO,
        num_hands=1,
        min_hand_detection_confidence=0.6,
        min_hand_presence_confidence=0.6,
        min_tracking_confidence=0.6,
    )

    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("Error: Could not open webcam.", file=sys.stderr)
        sys.exit(1)

    # 1280x720 scales cleanly on widescreen displays; drop to 640x480 if CPU FPS dips below 25
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
    cap.set(cv2.CAP_PROP_FPS, 30)

    cv2.namedWindow(WINDOW_NAME, cv2.WINDOW_NORMAL)
    if sys.platform == "win32":
        hwnd = ctypes.windll.user32.FindWindowW(None, WINDOW_NAME)
        if hwnd:
            ctypes.windll.user32.ShowWindow(hwnd, 3)  # 3 = SW_MAXIMIZE

    is_fullscreen = False

    mp_hands = mp.tasks.vision.HandLandmarksConnections
    mp_drawing = mp.tasks.vision.drawing_utils
    mp_styles = mp.tasks.vision.drawing_styles

    pipeline = GesturePipeline(confirm_frames=5, release_frames=4)
    mapper = ActionMapper()
    ws_server = GestureWebSocketServer(host="127.0.0.1", port=8765)
    ws_server.start()
    print("WebSocket server listening on ws://127.0.0.1:8765")

    start_time = time.perf_counter()
    last_ts = -1
    frame_times: deque[float] = deque(maxlen=30)

    try:
        with mp.tasks.vision.HandLandmarker.create_from_options(options) as landmarker:
            while True:
                ok, frame = cap.read()
                if not ok or frame is None:
                    print("Error: Failed to read frame from webcam.", file=sys.stderr)
                    break

                frame = cv2.flip(frame, 1)
                frame_h, frame_w = frame.shape[:2]

                now = time.perf_counter()
                frame_times.append(now)
                fps = (
                    (len(frame_times) - 1) / (frame_times[-1] - frame_times[0])
                    if len(frame_times) >= 2 and (frame_times[-1] - frame_times[0]) > 0
                    else 0.0
                )

                ts_ms = max(int((now - start_time) * 1000), last_ts + 1)
                last_ts = ts_ms

                rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
                detection = landmarker.detect_for_video(mp_image, ts_ms)

                primary_hand = detection.hand_landmarks[0] if detection.hand_landmarks else None
                if primary_hand is not None:
                    mp_drawing.draw_landmarks(
                        frame,
                        primary_hand,
                        mp_hands.HAND_CONNECTIONS,
                        mp_styles.get_default_hand_landmarks_style(),
                        mp_styles.get_default_hand_connections_style(),
                    )

                result = pipeline.process(primary_hand, frame_w, frame_h)
                payload = mapper.map(result, frame_w, frame_h)
                ws_server.publish(payload)

                if result.just_triggered:
                    print(f"[TRIGGERED] {result.gesture} (conf={result.confidence:.2f})")

                draw_gesture_hud(
                    frame,
                    result,
                    fps,
                    ws_server.client_count,
                    ws_server.last_rtt_ms,
                )
                cv2.imshow(WINDOW_NAME, frame)

                key = cv2.waitKey(1) & 0xFF
                if key in (ord("q"), 27):
                    break
                if key == ord("f"):
                    is_fullscreen = not is_fullscreen
                    mode = cv2.WINDOW_FULLSCREEN if is_fullscreen else cv2.WINDOW_NORMAL
                    cv2.setWindowProperty(WINDOW_NAME, cv2.WND_PROP_FULLSCREEN, mode)

                if cv2.getWindowProperty(WINDOW_NAME, cv2.WND_PROP_VISIBLE) < 1:
                    break
    finally:
        ws_server.stop()
        cap.release()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()