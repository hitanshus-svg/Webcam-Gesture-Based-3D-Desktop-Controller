# Webcam-Gesture-Based-3D/Desktop-Controller

A real-time Computer Vision project that turns an ordinary laptop webcam into a futuristic gesture-based controller. Using natural hand movements, users can interact with their computer or virtual 3D environments without requiring a mouse, keyboard, or additional hardware.

Powered by **Python, OpenCV, and Google MediaPipe**, the system tracks 21 hand landmarks in real time and recognizes gestures such as Pinch, Open Palm, Peace Sign, and Pointing. These gestures are translated into actions like grabbing, moving, rotating, and scaling objects in a virtual 3D environment.

## Tech Stack

- **Programming Language:** Python
- **Computer Vision:** OpenCV
- **Hand Tracking:** Google MediaPipe
- **Gesture Recognition:** Landmark geometry, distance and angle-based calculations
- **3D Integration:** Three.js / Unity / PyGame
- **Communication (Optional):** Python WebSockets
- **Desktop Controls (Optional):** PyAutoGUI

## Prerequisites & What You'll Learn

- **Prerequisites:** Basic Python knowledge (variables, loops, functions). No prior Computer Vision experience required.
- **What You'll Learn:** Real-time webcam processing, hand landmark detection, gesture classification, coordinate mapping, gesture smoothing, and connecting Computer Vision systems to interactive 3D environments.

## 4-Week Roadmap (Learn + Build)

- **Week 1 — Webcam & Hand Tracking Setup:** Set up Python, OpenCV, and MediaPipe. Access the laptop webcam and display all 21 hand landmarks with a live skeleton overlay.
  - *Milestone:* Smooth real-time hand tracking at approximately 30 FPS on a normal CPU.

- **Week 2 — Gesture Recognition (Core MVP):** Implement geometric rules to recognize 3–4 gestures: Pinch, Open Palm, Peace Sign, and Pointing. Add smoothing and debouncing to avoid accidental or flickering detections.
  - *Milestone:* Live on-screen gesture recognition with stable detection.

- **Week 3 — 3D / Computer Control Integration:** Connect recognized gestures to an interactive environment. Use Three.js with WebSockets or Unity to grab, move, rotate, and scale virtual objects. Alternatively, use PyAutoGUI for desktop controls.
  - *Milestone:* Successfully interact with a virtual 3D object or computer application using webcam gestures.

- **Week 4 — Polish & Demo:** Improve tracking stability, add a clean HUD displaying the active gesture and tracking status, tune sensitivity, and test under different lighting conditions.
  - *Milestone:* A polished gesture controller ready for demonstration.

## How to Get Started & Contribute

1. **Fork** this repository to your own GitHub account.
2. Open an **initial Pull Request (PR) against `main`** containing just a `README.md` with your brief implementation plan and proposed approach. It doesn't need to be final yet.
3. Once your initial PR is submitted, a separate branch named after your GitHub username will be created in this repository, and your PR will be redirected to that branch.
4. For all subsequent work, submit PRs targeting **your own branch** (not `main`) with small, clear commits.

## Learning & Implementation Resources

- **MediaPipe Hand Landmarker:** [Google MediaPipe Hands Guide](https://ai.google.dev/edge/mediapipe/solutions/vision/hand_landmarker)
- **OpenCV:** [freeCodeCamp OpenCV Python Tutorial](https://www.youtube.com/watch?v=oXlwWbU8l2o)
- **Three.js:** [Three.js Fundamentals](https://threejs.org/manual/#en/fundamentals)
- **Python WebSockets:** [WebSockets Documentation](https://websockets.readthedocs.io/)
- **PyAutoGUI:** [PyAutoGUI Documentation](https://pyautogui.readthedocs.io/en/latest/)

## Deliverables

- Working webcam-based gesture controller with 3–4 stable gestures using Python, OpenCV, and MediaPipe.
- Interactive 3D scene (Three.js/Unity) or desktop controller supporting gesture-based interaction.
- Clean GitHub repository with `README.md`, short project notes (tools used, challenges faced, and what you learned), and a 2-minute demo video showing the hand movements and corresponding screen interactions.

## My Implementation Plan

**Approach:** I will build the project as two separate parts so the integration can be swapped easily:
1. **Gesture detection:** webcam frames go through MediaPipe Hands (21 landmarks), and a feature layer turns the landmarks into finger states and a pinch measurement.
2. **Action layer:** recognized gestures are mapped to actions (desktop control or a 3D scene).

**Gesture recognition:** Rules use 3D joint angles and hand-size-normalised distances instead of raw pixel positions, so detection keeps working when the hand is tilted, rotated or at a different distance from the camera. Target gestures: Pinch, Open Palm, Peace Sign and Pointing. A short majority-vote window and a delay before switching gestures will stop flickering.

**Integration:** I will first build the PyAutoGUI desktop controller (slides, volume, media) as a guaranteed working version, then build the Three.js scene connected through a Python WebSocket server to grab, rotate and zoom a 3D object. The desktop controller stays as a fallback mode.

**Timeline:**
- Week 1: Hand tracking, finger and pinch features, gesture rules, smoothing, desktop control.
- Week 2: Three.js scene and WebSocket link, HUD with the active gesture and confidence, testing in different lighting, README, project notes and the 2-minute demo video.
- Weeks 3-4 are kept as buffer for tuning and fixes.

**Tools:** Python 3.11, OpenCV, MediaPipe, PyAutoGUI, WebSockets, Three.js.

**Current progress:** Webcam capture and live hand skeleton tracking at 20+ FPS on a CPU-only laptop, plus finger-state and pinch measurements, are working locally.

**Possible challenges:** Reliable thumb detection, gesture flicker, matching MediaPipe coordinates to Three.js, and varying lighting. I will tune thresholds using logged real-world values and test in different lighting.