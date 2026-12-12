# Webcam Gesture-Based 3D Ice Magic Controller

A small, winter-themed 3D hand-gesture controller built with Python, OpenCV, and MediaPipe Tasks. Instead of regular keyboard shortcuts or plain blocks, each hand gesture triggers a simple ice-themed effect—like starting snow, pausing it, putting a snowflake on your palm, or building and melting a 3D snowman.

## Gesture Ideas

| Gesture | Pose | What It Does |
| :--- | :--- | :--- |
| **Pointing** | Index finger extended | Starts snowfall and leaves a light trail from the index tip |
| **Pinch** | Thumb and index together | Stops/freezes snowfall in place |
| **Open Palm** | All five fingers open | Shows a spinning giant snowflake over the palm |
| **Closed Fist** | Fingers curled in | Builds a 3D snowman step by step from the ground |
| **Peace Sign** | Index and middle extended | Melts the snowman back down |

## How I Plan to Build It

1. **Hand Tracking (`OpenCV` + `MediaPipe Tasks`)**
   * Read frames from the webcam, flip them horizontally so movement feels natural, and run `HandLandmarker` in `VIDEO` mode with `time.perf_counter()` timestamps.
   * Pull out the 21 `(cx, cy)` pixel landmarks each frame, keeping track of points like the index fingertip (`8`) and palm area (`9`).

2. **Gesture Rules & Smoothing (`NumPy`)**
   * Detect the five gestures using simple finger-extension checks and thumb-index distance (scaled roughly by hand size so distance from the camera doesn't throw it off too much).
   * Add a bit of frame debouncing and smoothing so gestures don't flicker every other frame.

3. **3D Scene & Visuals**
   * Send gesture states and hand coordinates (for example over WebSockets to a Three.js scene) to handle snowfall, the palm snowflake, and snowman build/melt animations, while keeping an OpenCV preview window for debugging.

## 4-Week Plan

* **Week 1:** Set up Python, OpenCV, and MediaPipe (`hand_landmarker.task`), draw the 21-point hand skeleton on the webcam feed, and check real-time FPS on CPU.
* **Week 2:** Write the gesture checks for Pointing, Pinch, Open Palm, Closed Fist, and Peace Sign, and add basic smoothing/debouncing.
* **Week 3:** Hook the gestures up to a 3D winter scene for snowfall, palm snowflake rendering, and snowman build/melt states.
* **Week 4:** Clean up the on-screen status display, adjust thresholds for different lighting, and test the full flow.

## Running Week 1
in my main branch in fork I've already completed week 1 exercises.
