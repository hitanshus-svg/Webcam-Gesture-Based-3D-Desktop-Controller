# Webcam-Gesture-Based 3D/Desktop Controller

> **Project brief** (Tinkering Lab, IIT Roorkee, Winter Projects 2026): A real-time Computer Vision project that turns an ordinary laptop webcam into a futuristic gesture-based controller. Using natural hand movements, users can interact with their computer or virtual 3D environments without requiring a mouse, keyboard, or additional hardware. Powered by Python, OpenCV, and Google MediaPipe, the system tracks 21 hand landmarks in real time and recognizes gestures such as Pinch, Open Palm, Peace Sign, and Pointing. These gestures are translated into actions like grabbing, moving, rotating, and scaling objects in a virtual 3D environment.

**This implementation** tracks 21 hand landmarks with Google MediaPipe, recognises hand gestures with simple geometric rules, and smooths the result so the label stays stable. It runs on a CPU-only laptop (tested on a 4-year-old Dell with an Intel i5, 8 GB RAM and no dedicated GPU) at about 27 FPS. It also includes a desktop controller (mouse, click, slides and media keys through PyAutoGUI). It also drives a 3D cube in the browser (Three.js) that you can grab, move, rotate and scale with your hand.

## Status

- [x] Webcam capture and live 21-point hand skeleton
- [x] Finger and pinch measurements
- [x] Gesture recognition: open palm, pointing, peace, three fingers, pinch, fist
- [x] Gesture smoothing (stable label with a confidence value)
- [x] Tools to record data and measure accuracy
- [x] Desktop control with PyAutoGUI: cursor, click and drag, next and previous slide, play/pause
- [x] 3D scene control with Three.js and WebSockets: grab, move, rotate, scale, reset
- [x] On-screen HUD with tracking status (in the browser scene)
- [x] Combined demo: one program with a key to switch between desktop control and the 3D scene
- [x] Global hotkeys (Ctrl+Alt+A / S / Q) that work from any window, and double-click from two quick pinches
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
   | Pinch | Left mouse button down. A quick pinch is a click at the spot you were pointing at. **Two quick pinches in a row** (within 1 s, at the same spot) are a double-click, which the program sends itself because two pinches take longer than the half second Windows allows. The click lands where you were aiming, not where your hand drifted while you closed your fingers: the cursor goes back to the average aim point from 0.15 to 0.35 s earlier (unless you were moving the hand quickly on purpose). A drag starts only when you hold the pinch for 0.4 s **and** then really move your hand (more than about 3% of the picture), so a click that is a little slow never turns into a drag. Letting go releases the button. |
   | Peace | Next slide (Right arrow key). Must be held 0.3 s, fires once per gesture, 1 second cooldown |
   | Three fingers | Previous slide (Left arrow key), same rules as the peace sign |
   | Open palm, held 1.5 s | Play / pause media. Ignored for 1.2 s after pointing or pinching, because the hand passes through an open shape while switching gestures. |
   | Fist | Nothing (a safe resting pose) |

   The cursor movement uses adaptive smoothing: it catches up quickly when your hand moves fast and filters out jitter when you hold still. A box drawn in the camera window shows the area your index knuckle (the dot) must stay inside to reach every edge and corner of the screen. The box does not decide whether pointing is recognised: if the dot leaves the box (it turns red), the cursor simply stays at the screen edge.

   Safety: control is off until armed, the mouse button is always released when you disarm, lose the hand or quit, and moving the mouse into a screen corner stops the program (PyAutoGUI fail-safe). The slide and play/pause keys go to whichever window is active.

6. **3D scene** (`scene_server.py`, `scene_demo.py`, `scene/`): Python sends one small JSON message per frame over a WebSocket (`{gesture, x, y, size}`), and a Three.js page in the browser moves a cube. `size` is the hand size in the image, so it grows when your hand moves closer to the camera, and the scene uses it as depth. Everything runs on your own computer: the servers only listen on `127.0.0.1`, and Three.js is included in `scene/vendor/`, so no internet is needed.

   | Gesture | What it does to the cube |
   |---|---|
   | Pointing | Aims the on-screen cursor (it only moves while you point, like the desktop controller). The cursor turns blue when it is on the cube |
   | Pinch | Grabs the cube if the cursor was on it, then moves it with your hand. Moving the hand closer to or further from the camera moves the cube in depth. While the cube is held, the cursor ring is drawn on the cube itself. If the camera briefly loses the pinch (it happens when you move fast), the cube is kept and keeps following your hand, so circular motions stay smooth: for about 0.5 s if the camera reads a fist or unknown (most likely a misread pinch), about 0.15 s for a clear gesture such as an open palm (a real let-go), and about 0.45 s if the hand is not seen at all. When a hold ends by itself, the HUD says why ("let go (pinch lost)" or "let go (hand lost)"). The cube moves relative to where your hand was when you grabbed it, 1.6 times as far, so your hand can stay near the middle of the camera picture (where tracking is most reliable) while the cube still reaches the whole screen. At the edge of the screen the starting point slides along, so the cube reacts the moment you turn back. In the combined demo the page stops drawing while it is in Desktop mode, so the browser does not use the CPU or graphics chip then. A small dead zone keeps a held cube from vibrating when your hand is still (tunable with `STILL_ZONE` at the top of `scene/scene.js`). While a pinch is held, a fist or unknown reading with the thumb and index tips still touching (closer than 0.2 of the hand size) counts as a pinch; to let go on purpose, open your hand or keep a fist for about half a second. The cube's centre always stays on screen (so it can always be pointed at again), its depth is limited, and small or sudden changes in hand size are filtered out |
   | Open palm | Rotates the cube as the hand moves, like a trackball |
   | Peace | Scales the cube: hand up makes it bigger, hand down makes it smaller, between 0.4x and 3x (the HUD says "max size" or "min size" at the limits; lower and raise your hand again to keep going) |
   | Three fingers | Resets the cube (hold for about 0.3 s). Pressing `R` in the browser does the same |
   | Fist | Lets go |

   The page also shows a HUD: connection status, whether a hand is detected, the current gesture and action, and a legend whose active row lights up.

7. **Combined demo** (`demo.py`): one camera window with a mode key. In Desktop mode the gestures control the mouse and keyboard (step 5); in scene mode they control the cube (step 6). Each mode keeps its own tracker settings (the defaults for the desktop, looser limits for the scene), and only the scene uses the held-pinch rule, so the desktop behaves exactly as when it was tested on its own. The web page is told which mode is active and shows "Desktop mode" while the cube is not being controlled.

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
5. Run the 3D scene demo. It opens the scene in your browser; keep the camera window visible and show your hand:
   ```
   python scene_demo.py
   ```
   Optional switches go after the command, for example `python scene_demo.py stats lite`: `stats` prints where the time goes every 3 seconds, `strict` goes back to MediaPipe's default confidence limits (the scene uses looser limits by default, so it keeps tracking the hand through fast motion), `lite` uses MediaPipe's lighter hand model, and `dshow` opens the camera with the DirectShow driver. Press `q` in the camera window to quit. Close the other demo first, because only one program can use the webcam.
6. Run the combined demo, which has both modes in one window:
   ```
   python demo.py
   ```
   It starts in Desktop mode. Press `m` to switch to the 3D scene (the browser page opens the first time), `a` to arm desktop control (Desktop mode only, it always starts off) and `q` to quit. These plain keys only work while the camera window is in front, so on Windows there are also **global hotkeys** that work from any window, for example while PowerPoint is in front: `Ctrl+Alt+S` switches mode, `Ctrl+Alt+A` arms or disarms, `Ctrl+Alt+Q` quits. A small background thread checks the keyboard every 10 ms, so a quick tap is not missed even when the camera loop is busy. If they ever do not respond, `python hotkeys.py` prints which keys Windows reports while another window is in front. Use `python demo.py scene` to start in scene mode. The mode is shown in a banner on the camera window and on the web page. Switching modes always lets go of the mouse first, so the cube and the mouse can never be controlled at the same time.
7. Run the tests (no camera, mouse or browser needed):
   ```
   python test_actions.py
   python test_scene_server.py
   python test_gestures.py
   python test_demo.py
   python test_hotkeys.py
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
| `demo.py` | The combined demo: Desktop mode and 3D scene mode in one program, switched with `m` or `Ctrl+Alt+S` |
| `test_demo.py` | Tests for the combined demo, using fake trackers, a fake mouse and a fake server |
| `hotkeys.py` | Global hotkeys (`Ctrl+Alt+A / S / Q`) read from Windows by a background thread, so the demo can be controlled while another window is in front (run it alone to check the keys) |
| `test_hotkeys.py` | Tests for the hotkeys, using a fake keyboard |
| `scene_demo.py` | Live demo for the 3D scene: camera, gestures, messages to the browser |
| `scene_server.py` | Builds the per-frame message and runs the WebSocket and web servers |
| `test_gestures.py` | Tests for the held-pinch rule |
| `test_scene_server.py` | Tests for the message and the servers, using a real WebSocket client |
| `scene/` | The Three.js page: `index.html`, `style.css`, `scene.js` and `vendor/three.module.min.js` (three.js r160, MIT licence) |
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
- Clicking works most of the time, but very small targets (for example menu items a few pixels tall) can still be missed. The cursor trails the hand a little while moving, and the camera sometimes misreads a pose. Pausing for about half a second on the target before pinching helps.
- The global hotkeys (`Ctrl+Alt+A / S / Q`) need Windows; elsewhere only the plain keys in the camera window work.
- Only one hand is tracked at a time.
- A pinch with the other fingers curled is sometimes read as a fist, especially during fast movement. I checked whether a looser rule could fix this using my recordings: the thumb-to-index distance (0.17 to 0.62 for a fist, 0.01 to 0.35 for the pinch) and the index finger extension both overlap between the two, so any rule that rescued these frames would also make real fists look like pinches. A tight rule does help: while a pinch is already held, tips closer than 0.2 of the hand size keep it a pinch. On the recordings this rescues 3 of the 6 misread pinches and wrongly keeps only 1 of 32 real fists and none of the other poses (`gestures.keep_pinch`). For the remaining misreads, the scene keeps a held cube for about 0.5 s when the pinch is read as a fist or unknown.
- Fast hand movement makes MediaPipe lose the hand for a few frames (up to about a third of the frames in my fast circular tests with the default settings). Measured with `scene_demo.py stats`: the camera read takes about 5 ms and tracking about 23 ms, so speed is about 28 to 30 FPS; the loss, not the speed, is the main source of lag.
- Depth in the 3D scene comes from the apparent size of the hand, so it is approximate and a little noisy. The scene needs a browser with WebGL (Chrome or Edge).
- Between poses the label can briefly read `unknown` (well under half a second).

## Project notes

**Tools used:** Python 3.11, OpenCV, MediaPipe Hands, PyAutoGUI (desktop control), Three.js and WebSockets.

**Challenges**
- **The thumb was unreliable.** My first version used joint angles for every finger. Recorded readings showed a tucked thumb and an extended thumb gave overlapping angle values, so the thumb is left out of the gesture rules.
- **Choosing the right measurement.** Finger angles worked about 90% of the time. Recording all 21 landmarks and comparing several measurements on the data showed that the tip-to-wrist distance ratio separated extended and curled fingers almost perfectly, so I switched to it.
- **Pinch is better measured in 2D.** The thumb-to-index distance was much more consistent in the camera image than in the estimated 3D coordinates.
- **Stale labels.** The first smoother kept showing an old gesture when the guesses disagreed, so "unknown" poses displayed "pointing" for seconds. Adding a timeout fixed it, and the session log confirmed it.
- **Clicks missed their target.** The cursor followed the index fingertip, which moves toward the thumb when pinching, so it slid off the target. I switched the cursor to the index knuckle, which stays still, and made the cursor freeze whenever the gesture is not pointing.
- **A natural pinch was not recognised.** The first pinch rule needed the other fingers straight, but people pinch with them curled. Recorded data showed the index finger is what separates a curled-finger pinch from a fist (still partly extended in a pinch, clearly curled in a fist), so the rule now uses that.
- **Accidental play/pause.** The hand passes through an open shape while switching from pointing to pinching, which triggered play/pause in another window. The open palm is now ignored for 1.2 s after pointing or pinching and must be held for 1.5 s.
- **The cube jumped on circular motions.** When the camera briefly lost the pinch, the scene let go of the cube and re-grabbed it later, so it teleported along the circle. I reproduced it with a scripted circle that has deliberate dropouts (the worst frame moved 4.5 to 6 times further than a normal one), then fixed it by keeping the hold through short dropouts and by measuring the grab from the hand's current position.
- **The cube left the screen.** Nothing limited it, and tilting the hand changes its apparent size, which pushed the cube towards the camera. The cube's centre is now kept on screen, depth is limited, and hand size is smoothed with a dead zone.
- **Big circles reached the edge of the camera picture.** Hands near the frame edge are cut off or tilted, which caused fist misreads and lost hands. The cube now moves 1.6 times as far as the hand, so the hand can stay near the middle.
- **Jittery motion.** A simulation showed that the roughness came mostly from messages arriving at uneven times (27 per second) and one-stage smoothing, not from landmark noise. Two-stage smoothing was 43% smoother in the simulation with no extra lag, and about 20% smoother in the browser. Filtering the hand position with a speed-based filter made no measurable difference for moving hands, so I left it out. A held cube still vibrated, though, because the camera's hand position wobbles by a few pixels and the 1.6 times gain magnifies it. A One Euro filter only helped a little (its speed estimate is itself noisy), but a dead zone worked: the hand position the cube sees only moves once the hand has moved further than a small zone, and the zone shrinks when the hand moves fast. In the browser test a held cube went from 3.6 px of vibration to none at typical noise (7.2 px to 4.8 px at twice the noise), at a cost of about +3% error on fast motion.
- **The keys stopped working when I clicked another window.** OpenCV only sees key presses while its own window has focus, so `a` and `m` did nothing once PowerPoint was in front. I added global hotkeys read from Windows (`Ctrl+Alt+A / S / Q`). My first version looked at the keyboard once per camera frame and missed taps while the 3D page made the laptop slower, so a small background thread now checks every 10 ms. `Ctrl+Alt+M` was avoided because PowerPoint uses it for comments.
- **Double-click never worked.** A click was one pinch, and two pinches take about 0.6 s, longer than the half second Windows allows between the two clicks. Two quick pinches at the same spot now send a real double-click.
- **Slow clicks turned into drags.** Any pinch held for 0.55 s became a drag, but gesture detection adds a delay of its own, so a slightly slow click crossed the line. A drag now needs the hold **and** a real hand movement, like the drag threshold of a normal mouse.
- **Clicks missed small targets.** Closing the fingers moves the knuckle a little, and for a few frames the gesture was still read as pointing, so the cursor drifted right before the click (about 75 px in a test). The cursor now goes back to the average aim point from 0.15 to 0.35 s earlier, which brought the click within 8 px of the aim in the test.
- **The browser page slowed the hand tracking.** The 3D page kept drawing even in Desktop mode, which competes for the CPU and the integrated graphics. It now stops drawing in Desktop mode.
- **Environment issues.** Library versions had to be matched (Python 3.11, MediaPipe 0.10.21) before everything installed cleanly.

**What I learned**
- Measure real data before choosing thresholds, and test on data you did not tune on.
- A simple rule with a clear margin beats a complicated one.
- Smoothing trades a little delay for a lot of stability, and it needs a way to give up on an old label.
- Measure before fixing: timing the pipeline (`scene_demo.py stats`) showed the camera and tracking were fast (about 30 FPS) and that lost hands, not speed, caused the lag.
- Tests with a fake mouse and keyboard catch logic errors, but only a live test on a real hand showed the problems that mattered most (double-click, slow clicks becoming drags, keys that need window focus). I tested live after every change.
- Working in small, feature-by-feature commits makes the project easier to follow and debug.
- Putting the mouse and keyboard behind a small interface made it possible to test the controller with a fake mouse, so bugs could be reproduced and fixed without a camera.
