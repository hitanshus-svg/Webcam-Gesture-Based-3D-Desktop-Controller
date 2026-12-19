# Webcam-Gesture-Based 3D/Desktop Controller

> **Project brief** (Tinkering Lab, IIT Roorkee, Winter Projects 2026): A real-time Computer Vision project that turns an ordinary laptop webcam into a futuristic gesture-based controller. Using natural hand movements, users can interact with their computer or virtual 3D environments without requiring a mouse, keyboard, or additional hardware. Powered by Python, OpenCV, and Google MediaPipe, the system tracks 21 hand landmarks in real time and recognizes gestures such as Pinch, Open Palm, Peace Sign, and Pointing. These gestures are translated into actions like grabbing, moving, rotating, and scaling objects in a virtual 3D environment.

**This implementation** tracks 21 hand landmarks with Google MediaPipe, recognises hand gestures with simple geometric rules, and smooths the result so the label stays stable. It runs on a CPU-only laptop (tested on a 4-year-old Dell with an Intel i5, 8 GB RAM and no dedicated GPU) at about 27 FPS. The gesture-to-action part (desktop control and the 3D scene) is still in progress, see Status below.

## Status

- [x] Webcam capture and live 21-point hand skeleton
- [x] Finger and pinch measurements
- [x] Gesture recognition: open palm, pointing, peace, pinch, fist
- [x] Gesture smoothing (stable label with a confidence value)
- [x] Tools to record data and measure accuracy
- [ ] Desktop control with PyAutoGUI (in progress)
- [ ] 3D scene control with Three.js and WebSockets (planned)
- [ ] On-screen HUD with tracking status
- [ ] 2-minute demo video

## How it works

```
webcam frame -> MediaPipe Hands -> measurements -> gesture rules -> smoother -> stable gesture
```

1. **Tracking** (`hand_tracker.py`): MediaPipe finds the hand and returns 21 landmarks, both as image positions and as real-world 3D positions.
2. **Measurements** (`hand_features.py`):
   - A finger counts as **extended** when its tip is more than 1.1 times as far from the wrist as its middle joint (PIP). This is measured in 3D, so it works however the hand is turned. Straight fingers measured about 1.3-1.45 and curled ones about 0.5-0.9, so 1.1 sits in a clear gap.
   - **Pinch** is the thumb-tip to index-tip distance divided by hand size, measured in the flat camera image. A value below 0.27 counts as a pinch.
3. **Gesture rules** (`gestures.py`):

   | Gesture | Rule |
   |---|---|
   | Open palm | index, middle, ring and pinky all extended |
   | Pointing | only the index finger extended |
   | Peace | only the index and middle fingers extended |
   | Pinch | thumb and index tips touching, and at least two of the other three fingers extended |
   | Fist | no finger extended |
   | Unknown | any other combination |

   The thumb is deliberately not used except for the pinch distance. It was too unreliable to measure from a single webcam (see Challenges).
4. **Smoothing** (`smoother.py`): the label only changes when 3 of the last 5 frames agree. If no gesture wins the vote for 8 frames in a row, the label becomes `unknown` instead of staying on an old gesture.

## Setup (Windows)

1. Install **Python 3.11** (newer versions are not supported by MediaPipe yet).
2. Clone this repository and open a terminal in its folder.
3. Create an environment and install the requirements:
   ```
   py -3.11 -m venv venv
   venv\Scripts\activate
   pip install -r requirements.txt
   ```
4. Run the live demo:
   ```
   python main.py
   ```
   The window shows your hand skeleton, the recognised gesture, a confidence value and the FPS. Press `q` to quit.

Good, even lighting and the whole hand in view give the best results.

## Project structure

| File | Purpose |
|---|---|
| `main.py` | Live demo: skeleton, stable gesture, confidence, FPS |
| `hand_tracker.py` | MediaPipe wrapper: landmarks in image and 3D world coordinates |
| `hand_features.py` | Finger extension and pinch measurements |
| `gestures.py` | The gesture rules |
| `smoother.py` | Majority-vote smoothing |
| `record_poses.py` | Records all 21 landmarks for labelled poses into `poses_raw.csv` |
| `evaluate.py` | Checks the gesture rules against `poses_raw.csv` |
| `log_session.py` | Logs a live session frame by frame to measure accuracy and lag |
| `poses_raw.csv` | 334 recorded readings (8 poses, both hands) used to choose the thresholds |

## Accuracy

The thresholds were chosen from recorded data, not guessed, and tested on a different hand from the one they were fitted on.

- **Recorded poses** (`python evaluate.py`): the rules match the labelled pose in **292 of 302** frames (96.7%) before smoothing. A threshold fitted on the right hand scored about 96% on the left hand.
- **Live session** (85 seconds, 2,341 frames, logged with `log_session.py`):
  - **100%** of frames correct once a pose was settled (1,094 of 1,094, skipping the first 0.7 s and last 1.5 s of each pose, when the hand is moving or the next key is being pressed).
  - **92.7%** correct when everything is counted, including pose changes.
  - A new gesture appeared within 0.0-0.3 s, except the fist at 0.6 s, which included the time the hand took to enter the camera view.

Limitations:
- The data comes from one person in one lighting setup. Other people or very different lighting may need small threshold changes.
- A pinch must be made with the other fingers extended (like the OK sign). A pinch with curled fingers looks too much like a fist.
- Only one hand is tracked at a time.
- Between poses the label can briefly read `unknown` (well under half a second).

## Project notes

**Tools used:** Python 3.11, OpenCV, MediaPipe Hands, PyAutoGUI (for desktop control, in progress), Three.js and WebSockets (planned).

**Challenges**
- **The thumb was unreliable.** My first version used joint angles for every finger. Recorded readings showed a tucked thumb and an extended thumb gave overlapping angle values, so the thumb is left out of the gesture rules.
- **Choosing the right measurement.** Finger angles worked about 90% of the time. Recording all 21 landmarks and comparing several measurements on the data showed that the tip-to-wrist distance ratio separated extended and curled fingers almost perfectly, so I switched to it.
- **Pinch is better measured in 2D.** The thumb-to-index distance was much more consistent in the camera image than in the estimated 3D coordinates.
- **Stale labels.** The first smoother kept showing an old gesture when the guesses disagreed, so "unknown" poses displayed "pointing" for seconds. Adding a timeout fixed it, and the session log confirmed it.
- **Environment issues.** Library versions had to be matched (Python 3.11, MediaPipe 0.10.21) before everything installed cleanly.

**What I learned**
- Measure real data before choosing thresholds, and test on data you did not tune on.
- A simple rule with a clear margin beats a complicated one.
- Smoothing trades a little delay for a lot of stability, and it needs a way to give up on an old label.
- Working in small, feature-by-feature commits makes the project easier to follow and debug.
