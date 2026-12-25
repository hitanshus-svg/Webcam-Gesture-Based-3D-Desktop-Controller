"""Both demos in one program: control the desktop, or control the 3D cube.

Run:  python demo.py            (starts in Desktop mode)
      python demo.py scene      (starts in 3D scene mode)

Keys, when the camera window is in front:
  m   switch between Desktop mode and 3D scene mode
  a   arm / disarm desktop control (Desktop mode only; it always starts OFF)
  q   quit
From any window (for example while PowerPoint is in front), on Windows:
  Ctrl+Alt+S   switch mode      Ctrl+Alt+A   arm / disarm      Ctrl+Alt+Q   quit

Desktop mode : cursor, click, drag, slides, play/pause (same as main.py).
Scene mode   : grab, move, rotate and scale the cube in the browser
               (same as scene_demo.py). The page opens the first time you
               switch to it.

Switching modes always lets go of the mouse first. The extra switches of
scene_demo.py work here too (stats, lite, dshow).
"""
import sys
import time
import webbrowser

import cv2

from actions import POINTER_BOX, DesktopController, PyAutoGUIBackend
from gestures import PINCH, classify_gesture, keep_pinch
from hand_tracker import HandTracker
from hotkeys import NAMES, GlobalHotkeys
from scene_demo import FLAGS, Stats, make_tracker, open_camera
from scene_server import SceneServer, make_message
from smoother import NO_HAND, GestureSmoother

DESKTOP = "desktop"
SCENE = "scene"
INDEX_MCP = 5


class Demo:
    """The logic of the combined demo, without any window, so it can be tested."""

    def __init__(self, server, backend, desktop_tracker, scene_tracker,
                 start_mode=DESKTOP, open_page=webbrowser.open):
        self.server = server
        self.controller = DesktopController(backend)
        self.trackers = {DESKTOP: desktop_tracker, SCENE: scene_tracker}
        self.open_page = open_page
        self.page_opened = False
        self.mode = start_mode
        self.smoother = GestureSmoother()
        self.stable = NO_HAND               # the last stable gesture
        if start_mode == SCENE:
            self._show_page()

    # ----- keys ---------------------------------------------------------
    def handle_key(self, key):
        """Returns True when the demo should quit."""
        if key == ord("q"):
            return True
        if key == ord("m"):
            self.set_mode(SCENE if self.mode == DESKTOP else DESKTOP)
        elif key == ord("a") and self.mode == DESKTOP:
            self.controller.set_armed(not self.controller.armed)
        elif key == ord("a"):
            print("[demo] arming only works in Desktop mode (the mouse is already off here)")
        return False

    def set_mode(self, mode):
        if mode == self.mode:
            return
        self.controller.set_armed(False)    # always let go of the mouse first
        print(f"[demo] mode: {mode}" + ("   (mouse disarmed, press Ctrl+Alt+A to arm again)" if mode == DESKTOP else ""))
        self.mode = mode
        self.smoother = GestureSmoother()   # no stale label from the other mode
        self.stable = NO_HAND
        if mode == SCENE:
            self._show_page()

    def _show_page(self):
        if not self.page_opened:            # open the browser only once, and only when needed
            self.page_opened = True
            self.open_page(self.server.url)

    # ----- one camera frame ---------------------------------------------
    def process(self, frame, now):
        """Run the tracker on a mirrored frame, act on the gesture, and draw
        the skeleton. Returns (stable gesture, raw gesture, norm landmarks)."""
        h, w = frame.shape[:2]
        tracker = self.trackers[self.mode]
        results = tracker.find_hands(frame)
        tracker.draw(frame, results)
        world = tracker.get_world_landmarks(results)
        norm = tracker.get_norm_landmarks(results)

        raw = NO_HAND
        if world is not None:
            raw = classify_gesture(world, norm, w, h)
            if self.mode == SCENE:          # the held-pinch rule is only used by the scene
                raw = keep_pinch(raw, self.stable == PINCH, norm, w, h)
        gesture, _ = self.smoother.update(raw)
        self.stable = gesture

        if self.mode == DESKTOP:
            self.controller.update(gesture, norm, now)
            self.server.send(make_message(None, None, mode=DESKTOP))   # the page shows "desktop mode"
        else:
            self.server.send(make_message(gesture, norm))
        return gesture, raw, norm


# ----- drawing --------------------------------------------------------------
def draw_overlay(frame, demo, gesture, raw, norm, fps_text, linked):
    h, w = frame.shape[:2]
    in_desktop = demo.mode == DESKTOP
    banner = "MODE: DESKTOP" if in_desktop else "MODE: 3D SCENE"
    colour = (0, 165, 255) if in_desktop else (255, 160, 0)
    cv2.rectangle(frame, (0, 0), (w, 34), (30, 30, 30), -1)
    cv2.putText(frame, banner, (10, 25), cv2.FONT_HERSHEY_SIMPLEX, 0.8, colour, 2)
    cv2.putText(frame, fps_text, (w - 190, 25), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 255, 0), 1)

    cv2.putText(frame, f"Gesture: {gesture}", (10, 75), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (255, 200, 0), 2)
    if in_desktop:
        # the area your index KNUCKLE must stay inside to reach the whole screen
        left, right, top, bottom = POINTER_BOX
        box_colour = (0, 0, 255) if demo.controller.armed else (120, 120, 120)
        cv2.rectangle(frame, (int(left * w), int(top * h)), (int(right * w), int(bottom * h)), box_colour, 1)
        if norm is not None:
            kx, ky = norm[INDEX_MCP][0], norm[INDEX_MCP][1]
            inside = left <= kx <= right and top <= ky <= bottom
            cv2.circle(frame, (int(kx * w), int(ky * h)), 6, (0, 255, 255) if inside else (0, 0, 255), -1)
            if not inside:      # the cursor sticks to a screen edge while the knuckle is outside the box
                cv2.putText(frame, "knuckle outside the box: cursor stays at the screen edge", (10, h - 36),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 1)
        armed = demo.controller.armed
        cv2.putText(frame, f"Desktop control: {'ON' if armed else 'OFF (press a)'}", (10, 105),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255) if armed else (200, 200, 200), 2)
        cv2.putText(frame, f"Last action: {demo.controller.last_action}", (10, 130),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (200, 200, 200), 1)
    else:
        cv2.putText(frame, "Browser: connected" if linked else "Browser: waiting...", (10, 105),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0) if linked else (0, 0, 255), 2)
    cv2.putText(frame, "Ctrl+Alt+  S: switch mode   A: arm desktop   Q: quit  (any window)", (10, h - 12),
                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (230, 230, 230), 1)


def main():
    server = SceneServer()
    try:
        server.start()
    except OSError:
        raise SystemExit("Port 8000 or 8765 is already in use. Close the other "
                         "demo (scene_demo.py or demo.py) and try again.")

    cap = open_camera()
    if not cap.isOpened():
        server.stop()
        raise RuntimeError("Could not open the webcam. Is another app using it?")

    desktop_settings = {"model_complexity": 0} if "lite" in FLAGS else {}
    demo = Demo(server, PyAutoGUIBackend(), HandTracker(**desktop_settings), make_tracker(),
                start_mode=SCENE if "scene" in FLAGS else DESKTOP)
    stats = Stats()
    hotkeys = GlobalHotkeys(threaded=True)
    hotkeys.start()
    print(f"Combined demo running (starts in {demo.mode} mode). Scene page: {server.url}")
    if hotkeys.available:
        print("Works from any window: Ctrl+Alt+S switch mode, Ctrl+Alt+A arm / disarm, Ctrl+Alt+Q quit.")
    frame_start = time.perf_counter()

    try:
        while True:
            t0 = time.perf_counter()
            ok, frame = cap.read()
            if not ok:
                break
            t1 = time.perf_counter()
            frame = cv2.flip(frame, 1)
            gesture, raw, norm = demo.process(frame, time.time())
            t2 = time.perf_counter()

            avg_fps, worst_fps = stats.fps()
            linked = server.client_count() > 0
            draw_overlay(frame, demo, gesture, raw, norm,
                         f"FPS {avg_fps:.0f} (low {worst_fps:.0f})", linked)
            cv2.imshow("Gesture Controller", frame)
            key = cv2.waitKey(1) & 0xFF
            hotkey = hotkeys.poll()             # works even when another window is in front
            if hotkey is not None:
                key = hotkey
                print(f"[hotkey] {NAMES[hotkey]}")
            t3 = time.perf_counter()

            stats.add(t3 - frame_start,
                      {"read": t1 - t0, "track": t2 - t1, "classify": 0.0, "send": 0.0, "show": t3 - t2},
                      hand_found=norm is not None)
            frame_start = t3
            stats.maybe_print(linked)
            if demo.handle_key(key):
                break
    finally:
        hotkeys.stop()
        demo.controller.set_armed(False)        # always let go of the mouse
        server.send(make_message(None, None))   # tell the page the hand is gone
        time.sleep(0.1)
        server.stop()
        for tracker in demo.trackers.values():
            tracker.close()
        cap.release()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
