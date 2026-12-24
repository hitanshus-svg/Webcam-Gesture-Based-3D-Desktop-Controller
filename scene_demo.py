"""Control the 3D cube in the browser with your hand.

Run:  python scene_demo.py
It opens the scene in your browser. Keep the camera window visible, show your
hand, and use the gestures listed in the legend on the web page.

Optional switches (put them after the command, e.g.  python scene_demo.py stats loose):
  stats   print where the time goes every 3 seconds (camera, tracking, ...)
  strict  use MediaPipe's default confidence limits instead of the looser ones
          (the scene keeps following the hand through fast motion by default)
  lite    use MediaPipe's faster, lighter hand model
  dshow   open the camera with the DirectShow driver, MJPG and 30 FPS (Windows)

Keys (in the camera window):  q  quit
"""
import sys
import time
import webbrowser
from collections import deque

import cv2

from gestures import PINCH, classify_gesture, keep_pinch
from hand_tracker import HandTracker
from scene_server import SceneServer, make_message
from smoother import GestureSmoother, NO_HAND

WIDTH, HEIGHT = 640, 480
FLAGS = set(sys.argv[1:])
STAGES = ("read", "track", "classify", "send", "show")


def open_camera():
    if "dshow" in FLAGS:
        cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
        cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
        cap.set(cv2.CAP_PROP_FPS, 30)
    else:
        cap = cv2.VideoCapture(0)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, WIDTH)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, HEIGHT)
    return cap


def make_tracker():
    settings = {}
    if "strict" not in FLAGS:                 # loose limits are the default for the scene
        settings.update(detection_conf=0.5, tracking_conf=0.4)
    if "lite" in FLAGS:
        settings.update(model_complexity=0)
    return HandTracker(**settings)


class Stats:
    """Collects how long each step takes, so we can see what limits the speed."""

    def __init__(self):
        self.recent = deque()                 # (time, frame_seconds) of the last 2 s
        self.window = {name: [] for name in STAGES}
        self.frames = 0
        self.no_hand = 0
        self.slowest = 0.0
        self.last_print = time.perf_counter()

    def add(self, frame_seconds, stage_seconds, hand_found):
        now = time.perf_counter()
        self.recent.append((now, frame_seconds))
        while self.recent and now - self.recent[0][0] > 2.0:
            self.recent.popleft()
        for name in STAGES:
            self.window[name].append(stage_seconds[name])
        self.frames += 1
        self.no_hand += 0 if hand_found else 1
        self.slowest = max(self.slowest, frame_seconds)

    def fps(self):
        """(average FPS, FPS of the slowest frame) over the last 2 seconds."""
        if len(self.recent) < 2:
            return 0, 0
        times = [t for _, t in self.recent]
        return len(times) / sum(times), 1 / max(times)

    def maybe_print(self, linked):
        now = time.perf_counter()
        if "stats" not in FLAGS or now - self.last_print < 3.0 or not self.frames:
            return
        n = len(self.window["read"])
        ms = {k: 1000 * sum(v) / n for k, v in self.window.items()}
        print(f"fps {n / (now - self.last_print):4.1f} | worst frame {1000 * self.slowest:3.0f} ms | "
              + " ".join(f"{k} {ms[k]:4.1f}" for k in STAGES)
              + f" ms | no hand {100 * self.no_hand / n:3.0f}% | browser {'yes' if linked else 'NO'}")
        self.window = {name: [] for name in STAGES}
        self.no_hand = 0
        self.slowest = 0.0
        self.last_print = now


def main():
    server = SceneServer()
    try:
        server.start()
    except OSError:
        raise SystemExit("Port 8000 or 8765 is already in use. Close the other "
                         "copy of scene_demo.py and try again.")

    cap = open_camera()
    if not cap.isOpened():
        server.stop()
        raise RuntimeError("Could not open the webcam. Is another app using it?")

    tracker = make_tracker()
    smoother = GestureSmoother()
    stats = Stats()
    gesture = NO_HAND                    # last stable gesture, used to tell if a pinch is being held
    print(f"Scene running at {server.url}   (switches: {', '.join(sorted(FLAGS)) or 'none'})")
    webbrowser.open(server.url)
    frame_start = time.perf_counter()

    try:
        while True:
            t0 = time.perf_counter()
            ok, frame = cap.read()
            if not ok:
                break
            t1 = time.perf_counter()
            frame = cv2.flip(frame, 1)          # mirror, so moving right looks like moving right
            h, w = frame.shape[:2]

            results = tracker.find_hands(frame)
            tracker.draw(frame, results)
            world = tracker.get_world_landmarks(results)
            norm = tracker.get_norm_landmarks(results)
            t2 = time.perf_counter()

            raw = NO_HAND
            if world is not None:
                raw = classify_gesture(world, norm, w, h)
                raw = keep_pinch(raw, gesture == PINCH, norm, w, h)
            gesture, _ = smoother.update(raw)
            t3 = time.perf_counter()

            # One small message per frame to the browser.
            server.send(make_message(gesture, norm))
            t4 = time.perf_counter()

            linked = server.client_count() > 0
            avg_fps, worst_fps = stats.fps()
            cv2.putText(frame, f"Gesture: {gesture}", (10, 70),
                        cv2.FONT_HERSHEY_SIMPLEX, 1.0, (255, 200, 0), 2)
            cv2.putText(frame, "Browser: connected" if linked else "Browser: waiting...",
                        (10, 100), cv2.FONT_HERSHEY_SIMPLEX, 0.6,
                        (0, 255, 0) if linked else (0, 0, 255), 2)
            cv2.putText(frame, f"FPS: {avg_fps:.0f}  (lowest {worst_fps:.0f})", (10, 30),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)

            cv2.imshow("Camera (press q to quit)", frame)
            key = cv2.waitKey(1) & 0xFF
            t5 = time.perf_counter()

            stats.add(t5 - frame_start,
                      {"read": t1 - t0, "track": t2 - t1, "classify": t3 - t2,
                       "send": t4 - t3, "show": t5 - t4},
                      hand_found=world is not None)
            frame_start = t5
            stats.maybe_print(linked)
            if key == ord("q"):
                break
    finally:
        server.send(make_message(None, None))   # tell the page the hand is gone
        time.sleep(0.1)
        server.stop()
        tracker.close()
        cap.release()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
