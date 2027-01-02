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

### Proposed Approach

I plan to develop a real-time webcam-based gesture controller using Python, OpenCV, and Google MediaPipe.

The implementation will include:

1. Accessing the laptop webcam and processing live video frames using OpenCV.
2. Detecting and tracking 21 hand landmarks using MediaPipe.
3. Recognising four hand gestures: Pinch, Open Palm, Peace Sign, and Pointing using landmark geometry and distance calculations.
4. Applying coordinate smoothing and gesture debouncing for stable recognition.
5. Connecting the Python gesture controller to a Three.js environment using WebSockets.
6. Mapping recognised gestures to virtual 3D object interactions such as moving, rotating, and scaling.
7. Improving the system through testing, sensitivity adjustments, and a gesture-status HUD.

### Expected Outcome

A functional webcam-based gesture controller that allows users to interact with virtual 3D objects through natural hand movements without additional hardware.

### Technologies

Python, OpenCV, Google MediaPipe, Three.js, and Python WebSockets.
