"""Show the live webcam feed with an FPS counter. Press q to quit."""

import time

import cv2

CAMERA_INDEX = 0
WINDOW_NAME = "Webcam test"


def open_camera(index=CAMERA_INDEX):
    """Open the webcam at 640x480, or raise an error if it is unavailable."""
    camera = cv2.VideoCapture(index, cv2.CAP_DSHOW)
    camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    if not camera.isOpened():
        raise RuntimeError(f"Could not open camera {index}.")
    return camera


def update_fps(old_fps, seconds):
    """Return a smoothed FPS value from the time taken by the latest frame."""
    if seconds <= 0:
        return old_fps
    current_fps = 1 / seconds
    if old_fps == 0:
        return current_fps
    return 0.9 * old_fps + 0.1 * current_fps


def main():
    camera = open_camera()
    fps = 0.0
    previous_time = time.perf_counter()

    try:
        while True:
            success, frame = camera.read()
            if not success:
                print("Could not read a frame from the camera.")
                break

            frame = cv2.flip(frame, 1)

            now = time.perf_counter()
            fps = update_fps(fps, now - previous_time)
            previous_time = now

            cv2.putText(frame, f"FPS: {fps:.0f}", (10, 30),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
            cv2.imshow(WINDOW_NAME, frame)

            if cv2.waitKey(1) & 0xFF == ord("q"):
                break
    finally:
        camera.release()
        cv2.destroyAllWindows()
        print(f"Last FPS: {fps:.1f}")


if __name__ == "__main__":
    main()