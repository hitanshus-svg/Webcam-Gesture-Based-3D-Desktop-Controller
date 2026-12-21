"""Live demo: skeleton + stable gesture + optional desktop control.

Keys:
  a   arm / disarm desktop control (starts OFF, so it cannot take over
      your mouse while you are just testing)
  q   quit
Safety: if the mouse ever runs away, slam it into a screen corner (PyAutoGUI's
fail-safe) or press q with the demo window focused.
"""
import time
import cv2
from hand_tracker import HandTracker
from gestures import classify_gesture
from smoother import GestureSmoother, NO_HAND
from actions import DesktopController, PyAutoGUIBackend, POINTER_BOX

WIDTH, HEIGHT = 640, 480


def main():
    cap = cv2.VideoCapture(0)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, WIDTH)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, HEIGHT)
    if not cap.isOpened():
        raise RuntimeError("Could not open the webcam. Is another app using it?")

    tracker = HandTracker()
    smoother = GestureSmoother()
    controller = DesktopController(PyAutoGUIBackend())
    prev_time = time.time()

    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            frame = cv2.flip(frame, 1)
            h, w = frame.shape[:2]

            results = tracker.find_hands(frame)
            tracker.draw(frame, results)
            world = tracker.get_world_landmarks(results)
            norm = tracker.get_norm_landmarks(results)

            raw = NO_HAND
            if world is not None:
                raw = classify_gesture(world, norm, w, h)
            gesture, confidence = smoother.update(raw)

            now = time.time()
            controller.update(gesture, norm, now)

            # Show the area your index KNUCKLE must stay inside. Reaching the
            # edge of this box moves the cursor to the edge of the screen.
            left, right, top, bottom = POINTER_BOX
            box_colour = (0, 0, 255) if controller.armed else (120, 120, 120)
            cv2.rectangle(frame, (int(left * w), int(top * h)),
                          (int(right * w), int(bottom * h)), box_colour, 1)
            if norm is not None:
                cv2.circle(frame, (int(norm[5][0] * w), int(norm[5][1] * h)),
                           6, (0, 255, 255), -1)

            cv2.putText(frame, f"Gesture: {gesture}", (10, 70),
                        cv2.FONT_HERSHEY_SIMPLEX, 1.0, (255, 200, 0), 2)
            cv2.putText(frame, f"Confidence: {confidence:.0%}   (raw: {raw})",
                        (10, 100), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 200, 0), 2)
            status = "ON" if controller.armed else "OFF (press a)"
            colour = (0, 0, 255) if controller.armed else (200, 200, 200)
            cv2.putText(frame, f"Desktop control: {status}", (10, 130),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, colour, 2)
            cv2.putText(frame, f"Last action: {controller.last_action}", (10, 155),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (200, 200, 200), 1)

            fps = 1 / (now - prev_time) if now > prev_time else 0
            prev_time = now
            cv2.putText(frame, f"FPS: {int(fps)}", (10, 30),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 255, 0), 2)

            cv2.imshow("Gesture Controller", frame)
            key = cv2.waitKey(1) & 0xFF
            if key == ord("q"):
                break
            if key == ord("a"):
                controller.set_armed(not controller.armed)
    finally:
        controller.set_armed(False)     # always let go of the mouse
        tracker.close()
        cap.release()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
