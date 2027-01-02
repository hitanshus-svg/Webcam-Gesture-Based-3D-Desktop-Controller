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
- Webcam Gesture-Based 3D Controller: Implementation Plan
  
**Goal**
Control a 3D object in the browser with hand gestures captured by a laptop webcam.

**Approach**
Webcam → OpenCV → MediaPipe Hand Landmarker → Gesture rules → WebSocket → Three.js scene
Python handles tracking and gesture recognition. It sends the gesture name and hand position to a Three.js page, which updates the 3D object.

**Planned Gestures**
**Gesture 	        Detection idea            	                              Action**
Pinch	        Thumb tip close to index tip, relative to palm size	       Grab and move
Open Palm	    All fingers extended	                                     Release / idle
Pointing	    Only index finger extended	                               Rotate
Peace Sign	  Index and middle fingers extended	                         Scale (move hand up or down)

To reduce flicker, a gesture must stay the same for several frames before it triggers. Hand position will also be smoothed.

**Roadmap**
 Week 1: Webcam feed and 21-landmark overlay at about 30 FPS
 Week 2: Recognition of the 4 gestures with smoothing and debouncing
 Week 3: WebSocket connection and Three.js interaction
 Week 4: HUD, sensitivity tuning, lighting tests and demo video

**Implementation Resources**
**Resource                                      	Used for                                       	Week**
MediaPipe                      Hand Landmarker	Hand tracking and landmarks for gestures	      1–2
freeCodeCamp OpenCV Tutorial	 Webcam input, drawing and HUD	                                  1, 4
Three.js Fundamentals	         3D scene and object control	                                    3
Python WebSockets	             Sending gestures to the browser	                                3
PyAutoGUI                    	 Desktop controls (stretch goal)	                                After 3

**Tech Stack**
Python, OpenCV, MediaPipe, websockets, Three.js

**Stretch Goal**
Desktop controls using PyAutoGUI.


## Running and Testing Gesture Recognition

### Setup
```
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python hand_tracking.py
```
The first run downloads the MediaPipe hand model automatically. Press `q` to quit.

### Gestures

| Gesture | How to make it |
|---|---|
| Pinch | Touch thumb tip to index tip |
| Open Palm | Index, middle, ring and pinky fingers up |
| Pointing | Only the index finger up |
| Peace Sign | Index and middle fingers up, the others folded |

### What to check
- The skeleton follows your hand at about 30 FPS.
- The gesture name stays steady and does not flicker while you hold a pose.
- The yellow circle follows the point between thumb and index fingertips smoothly.

### Tuning
These settings are at the top of `gestures.py`:

| Setting | Effect |
|---|---|
| `PINCH_THRESHOLD` | Higher accepts looser pinches, lower needs fingers closer together |
| `DEBOUNCE_FRAMES` | Higher is more stable but slower to react |
| `SMOOTHING_ALPHA` | Lower is smoother but lags behind the hand |


## Controlling the 3D Scene

The Python program sends the current gesture and hand position to a Three.js page over a WebSocket.

### How to run
1. Start the tracker: `python hand_tracking.py`
2. Open `scene.html` in a browser (double-click it, or run `start scene.html`)
3. The panel in the browser should say `connected`

The page loads Three.js from the internet, so an internet connection is needed.

### Gesture controls

| Gesture | Action in the 3D scene |
|---|---|
| Pinch | Grab the cube and move it with your hand |
| Pointing | Rotate the cube (move your hand left, right, up or down) |
| Peace Sign | Scale the cube (hand up is bigger, hand down is smaller) |
| Open Palm | Release the cube; hold for 1.5 seconds to reset it |

The cube changes color by mode: blue is free, orange is grabbed, green is rotating and purple is scaling.

### Tuning
These constants are at the top of the script in `scene.html`:

| Setting | Effect |
|---|---|
| `FOLLOW_SPEED` | How quickly the cube follows the hand |
| `ROTATE_SPEED` | How far the cube turns for a given hand movement |
| `SCALE_SENSITIVITY` | How fast the size changes |
| `HOLD_RESET_MS` | How long Open Palm must be held to reset |
