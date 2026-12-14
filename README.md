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

## Proposed Approach & Implementation Plan

### 1. How the System Will Work
I will break the project into small, easy-to-test Python files:
- **Webcam & Hand Tracking (`tracker.py`):** Capture video using OpenCV and use Google MediaPipe to detect the 21 hand landmarks on screen.
- **Simple Gesture Logic (`gestures.py`):** Use basic distance and position checks between finger landmarks to detect Pinch, Open Palm, Peace Sign, and Pointing, with simple frame-averaging so gestures don't flicker.
- **Desktop / 3D Control (`controller.py`):** Start by mapping gestures to basic desktop actions using `PyAutoGUI` (like moving the cursor or clicking), and then connect it to a simple 3D scene (PyGame or Three.js) to move and zoom an object.

### 2. Step-by-Step Plan
- **Step 1:** Get the webcam feed running in Python and draw the 21 MediaPipe hand points smoothly.
- **Step 2:** Write simple `if/else` distance rules for 3–4 gestures and print the detected gesture name on the video feed.
- **Step 3:** Add basic smoothing (requiring a gesture to hold for a few frames before triggering) so controls feel steady.
- **Step 4:** Connect those gestures to control a 3D object or desktop cursor, and add clear on-screen labels.
