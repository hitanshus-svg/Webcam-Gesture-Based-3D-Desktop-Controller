# Webcam-Gesture-Based-3D-Desktop-Controller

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

## Proposed Implementation Plan

### 1. Project Approach

I plan to develop a real-time gesture recognition system using a laptop webcam. The system will detect hand landmarks, classify predefined gestures using geometric calculations, and translate them into corresponding desktop interactions.

The primary focus will be on building a reliable gesture recognition pipeline before integrating desktop controls.

### 2. Proposed Tech Stack

- **Python:** Core programming language.
- **OpenCV:** Webcam access, image processing and visual feedback.
- **MediaPipe:** Real-time hand tracking and 21-landmark detection.
- **NumPy:** Distance and coordinate calculations.
- **PyAutoGUI:** Translating recognised gestures into desktop actions.

### 3. Planned Implementation

**Phase 1 — Webcam and Hand Tracking**
- Set up the Python environment and required libraries.
- Capture live webcam frames using OpenCV.
- Detect and track hand landmarks using MediaPipe.
- Display hand landmarks and connections on the webcam feed.

**Phase 2 — Gesture Recognition**
- Implement geometric rules using landmark positions, distances and angles.
- Recognise Pinch, Open Palm, Peace Sign and Pointing gestures.
- Add smoothing and debouncing for stable gesture detection.

**Phase 3 — Gesture-Based Interaction**
- Map recognised gestures to desktop actions.
- Implement cursor movement, clicking, scrolling and dragging.
- Add visual feedback to indicate the currently detected gesture.

**Phase 4 — Testing and Improvements**
- Test gesture recognition under different lighting conditions.
- Improve detection accuracy and responsiveness.
- Refine the interface and prepare a demonstration.

### 4. Expected Outcome

A working webcam-based gesture controller capable of recognising at least four hand gestures and translating them into real-time desktop interactions without requiring additional hardware.

The implementation will prioritise modular code, reliable gesture detection and a user-friendly interface.
