# Webcam-Gesture-Based 3D/Desktop Controller

> **Project brief** (Tinkering Lab, IIT Roorkee, Winter Projects 2026): A real-time Computer Vision project that turns an ordinary laptop webcam into a futuristic gesture-based controller. Using natural hand movements, users can interact with their computer or virtual 3D environments without requiring a mouse, keyboard, or additional hardware. Powered by Python, OpenCV, and Google MediaPipe, the system tracks 21 hand landmarks in real time and recognizes gestures such as Pinch, Open Palm, Peace Sign, and Pointing. These gestures are translated into actions like grabbing, moving, rotating, and scaling objects in a virtual 3D environment.

**This implementation** tracks 21 hand landmarks with Google MediaPipe, recognises hand gestures with simple geometric rules, and smooths the result so the label stays stable. It runs on a CPU-only laptop (tested on a 4-year-old Dell with an Intel i5, 8 GB RAM and no dedicated GPU) at about 27 FPS. It also includes a desktop controller (mouse, click, slides and media keys through PyAutoGUI). The 3D scene part is still in progress, see Status below.

## Status

- [x] Webcam capture and live 21-point hand skeleton
- [x] Finger and pinch measurements
- [x] Gesture recognition: open palm, pointing, peace, three fingers, pinch, fist
- [x] Gesture smoothing (stable label with a confidence value)
- [x] Tools to record data and measure accuracy
- [x] Desktop control with PyAutoGUI: cursor, click and drag, next and previous slide, play/pause
- [ ] 3D scene control with Three.js and WebSockets (planned)
- [ ] On-screen HUD with tracking status
- [ ] 2-minute demo video

## How it works

```
webcam frame -> MediaPipe Hands -> measurements -> gesture rules -> smoother -> stable gesture -> desktop actions
```

1. **Tracking** (`hand_tracker.py`): MediaPipe finds the hand and returns 21 landmarks, both as image positions and as real-world 3D positions.
2. **Measurements** (`hand_features.py`):
   - A finger counts as **extended** when its tip is more than 1.1 times as far from the wrist as its middle joint (PIP). This is measured in 3D, so it works however the hand is turned. Straight fingers measured about 1.3-1.45 and curled ones about 0.5-0.9, so 1.1 sits in a clear gap.
   - **Pinch** is the thumb-tip to index-tip distance divided by hand size, measured in the flat camera image. A value below 0.33 counts as touching.
3. **Gesture rules** (`gestures.py`):

   | Gesture | Rule |
   |---|---|
   | Open palm | index, middle, ring and pinky all extended |
   | Pointing | only the index finger extended |
   | Peace | only the index and middle fingers extended |
   | Pinch | thumb and index tips touching, and either at least two of the other three fingers extended (OK sign) or the index finger still partly extended (natural pinch with the other fingers curled) |
   | Three fingers | only the index, middle and ring fingers extended |
   | Fist | no finger extended |
   | Unknown | any other combination |

   The thumb is deliberately not used except for the pinch distance. It was too unreliable to measure from a single webcam (see Challenges).
4. **Smoothing** (`smoother.py`): the label only changes when 3 of the last 5 frames agree. If no gesture wins the vote for 8 frames in a row, the label becomes `unknown` instead of staying on an old gesture.
5. **Desktop control** (`actions.py`): turns the stable gesture into actions. It starts switched off, and you arm it with the `a` key.

   | Gesture | Action |
   |---|---|
   | Pointing | The cursor follows the index **knuckle** (it does not move when the fingers close, so clicks land where you aimed). The cursor only moves while pointing, and stays put the moment you change gesture. |
   | Pinch | Left mouse button down. A quick pinch is a click at the spot you were pointing at. Holding the pinch for 0.4 s starts a drag. Letting go releases the button. |
   | Peace | Next slide (Right arrow key). Must be held 0.3 s, fires once per gesture, 1 second cooldown |
   | Three fingers | Previous slide (Left arrow key), same rules as the peace sign |
   | Open palm, held 1.5 s | Play / pause media. Ignored for 1.2 s after pointing or pinching, because the hand passes through an open shape while switching gestures. |
   | Fist | Nothing (a safe resting pose) |

   The cursor movement uses adaptive smoothing: it catches up quickly when your hand moves fast and filters out jitter when you hold still. A box drawn in the camera window shows the area your knuckle must stay inside to reach every edge and corner of the screen.

   Safety: control is off until armed, the mouse button is always released when you disarm, lose the hand or quit, and moving the mouse into a screen corner stops the program (PyAutoGUI fail-safe). The slide and play/pause keys go to whichever window is active.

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
   The window shows your hand skeleton, the recognised gesture, a confidence value and the FPS. Press `a` to turn desktop control on or off (it starts off) and `q` to quit.
5. Run the tests (no camera or mouse needed):
   ```
   python test_actions.py
   ```

Good, even lighting and the whole hand in view give the best results.

## Project structure

| File | Purpose |
|---|---|
| `main.py` | Live demo: skeleton, stable gesture, confidence, FPS, desktop control switch |
| `hand_tracker.py` | MediaPipe wrapper: landmarks in image and 3D world coordinates |
| `hand_features.py` | Finger extension and pinch measurements |
| `gestures.py` | The gesture rules |
| `smoother.py` | Majority-vote smoothing |
| `actions.py` | Turns gestures into mouse and key actions (PyAutoGUI) |
| `test_actions.py` | Tests for the desktop controller, using a fake mouse |
| `record_poses.py` | Records all 21 landmarks for labelled poses into `poses_raw.csv` |
| `evaluate.py` | Checks the gesture rules against `poses_raw.csv` |
| `log_session.py` | Logs a live session frame by frame to measure accuracy and lag |
| `poses_raw.csv` | 334 recorded readings (8 poses, both hands) used to choose the thresholds |

## Accuracy

The thresholds were chosen from recorded data, not guessed, and tested on a different hand from the one they were fitted on.

- **Recorded poses** (`python evaluate.py`): the rules match the labelled pose in **333 of 347** frames (96.0%) before smoothing, across both hands. Per pose: open palm 30/30, fist 32/32, peace 36/36, pointing 95/96, three fingers 38/45 (84%), pinch with other fingers straight 36/37, pinch with other fingers curled 29/34 (85%). The finger threshold was fitted on the right hand and scored about 96% on the left hand. The pinch limits were chosen later using all the recorded data, so the overall figure is not a held-out one.
- **Held-out test for three fingers** (`python evaluate.py poses_test.csv`): after the rule was fixed, I recorded a new set of 180 three-finger frames (both hands, varied distance and angle) and scored it without changing anything: **143 of 180 (79.4%)** before smoothing. The 37 misses were 18 read as peace and 19 as open palm, which happens when the ring finger droops or the pinky lifts close to the extension threshold. This is lower than the 84% on the tuning data, as expected. Only three-finger frames were recorded in this set, so it measures recall, not false positives.
- **Live session** (85 seconds, 2,341 frames, logged with `log_session.py`, measured with the first version of the rules before the pinch rule was widened):
  - **100%** of frames correct once a pose was settled (1,094 of 1,094, skipping the first 0.7 s and last 1.5 s of each pose, when the hand is moving or the next key is being pressed).
  - **92.7%** correct when everything is counted, including pose changes.
  - A new gesture appeared within 0.0-0.3 s, except the fist at 0.6 s, which included the time the hand took to enter the camera view.

Limitations:
- The data comes from one person in one lighting setup. Other people or very different lighting may need small threshold changes.
- Three fingers is the weakest gesture (about 84% of the tuning data, 79.4% on a held-out set); the misses mostly read as peace or open palm. The 3-of-5 vote and the 0.3 s hold keep stray frames from flipping a slide.
- A pinch made with the other fingers curled is recognised about 85% of the time (29 of 34 recorded frames), the rest read as a fist.
- The cursor trails the hand by up to about 15 pixels while moving, so very small buttons are hard to hit.
- Only one hand is tracked at a time.
- Between poses the label can briefly read `unknown` (well under half a second).

## Project notes

**Tools used:** Python 3.11, OpenCV, MediaPipe Hands, PyAutoGUI (desktop control), Three.js and WebSockets (planned).

**Challenges**
- **The thumb was unreliable.** My first version used joint angles for every finger. Recorded readings showed a tucked thumb and an extended thumb gave overlapping angle values, so the thumb is left out of the gesture rules.
- **Choosing the right measurement.** Finger angles worked about 90% of the time. Recording all 21 landmarks and comparing several measurements on the data showed that the tip-to-wrist distance ratio separated extended and curled fingers almost perfectly, so I switched to it.
- **Pinch is better measured in 2D.** The thumb-to-index distance was much more consistent in the camera image than in the estimated 3D coordinates.
- **Stale labels.** The first smoother kept showing an old gesture when the guesses disagreed, so "unknown" poses displayed "pointing" for seconds. Adding a timeout fixed it, and the session log confirmed it.
- **Clicks missed their target.** The cursor followed the index fingertip, which moves toward the thumb when pinching, so it slid off the target. I switched the cursor to the index knuckle, which stays still, and made the cursor freeze whenever the gesture is not pointing.
- **A natural pinch was not recognised.** The first pinch rule needed the other fingers straight, but people pinch with them curled. Recorded data showed the index finger is what separates a curled-finger pinch from a fist (still partly extended in a pinch, clearly curled in a fist), so the rule now uses that.
- **Accidental play/pause.** The hand passes through an open shape while switching from pointing to pinching, which triggered play/pause in another window. The open palm is now ignored for 1.2 s after pointing or pinching and must be held for 1.5 s.
- **Environment issues.** Library versions had to be matched (Python 3.11, MediaPipe 0.10.21) before everything installed cleanly.

**What I learned**
- Measure real data before choosing thresholds, and test on data you did not tune on.
- A simple rule with a clear margin beats a complicated one.
- Smoothing trades a little delay for a lot of stability, and it needs a way to give up on an old label.
- Working in small, feature-by-feature commits makes the project easier to follow and debug.
- Putting the mouse and keyboard behind a small interface made it possible to test the controller with a fake mouse, so bugs could be reproduced and fixed without a camera.
