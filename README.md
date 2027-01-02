# Webcam Gesture 3D Controller

Control a 3D cube in mid-air with hand gestures, using only a laptop webcam.

## Features

- Real-time tracking of 21 hand landmarks
- Gesture recognition with hand-written geometry rules
- Grab, move, resize, rotate and recolour a 3D cube
- Live camera preview with the hand skeleton, inside the 3D window
- HUD showing gesture, confidence and FPS
- Resizable window
- Smoothing to reduce gesture flicker

## Tech Stack

| Part | Tool |
|---|---|
| Language | Python |
| Webcam and drawing | OpenCV |
| Hand tracking | Google MediaPipe Hand Landmarker |
| Window and events | PyGame |
| 3D rendering | PyOpenGL |

## Gestures

| Gesture | How to make it | Action |
|---|---|---|
| Closed fist | All four fingers curled | Grab and move the cube, rotation freezes |
| Pinch | Thumb tip touching index tip | Move hand up or down to resize |
| Pointing up | Only index finger open, upwards | Spin faster |
| Victory | Index and middle fingers open | Tumble faster |
| Thumbs up | Fist with thumb straight up | Turn cube orange |
| Thumbs down | Fist with thumb straight down | Turn cube green |
| Open palm | All fingers and thumb open | No action (releases the cube) |

The cube rotates slowly by default.

## Project Structure

```
.
├── app.py                       # 3D scene, controls and HUD
├── tools/
│   ├── gesture_func.py          # gesture rules
│   ├── gesture_recog.py         # camera, MediaPipe, smoothing
│   └── hand_landmarker.task     # MediaPipe model
├── .gitignore
├── requirements.txt
└── README.md
```

## Setup (Windows PowerShell)

You need Python and a webcam. From the project folder:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python app.py
```

Close the window to quit.


## How It Works

1. OpenCV reads a frame and mirrors it.
2. MediaPipe finds 21 landmarks on one hand.
3. `classify()` applies the geometry rules.
4. The most common gesture of the last 7 frames is chosen.
5. PyOpenGL draws the cube, camera preview and HUD.

### Gesture Maths

- **Palm size:** distance from wrist (0) to middle finger base (9). It scales thresholds with distance from the camera.
- **Finger open:** the tip is farther from the wrist than its middle joint.
- **Pinch:** `d(4, 8) < 0.3 × palm`, with the index tip away from the wrist.
- **Open thumb (palm):** `(P4 − P5) · (P5 − P17) > 0`.
- **Straight thumb:** `d(2, 4) > 0.9 × (d(2, 3) + d(3, 4))`.
- **Thumbs up/down:** straight thumb with its tip clearly above or below the rest of the hand.

**Confidence** is the share of recent frames that agree on the gesture. It is not a model probability.

## Tuning

| Value | Where | Effect |
|---|---|---|
| `0.3` (pinch) | `gesture_func.py` | Higher makes pinch easier |
| `0.3` (margin) | `gesture_func.py` | Lower makes thumbs up/down easier |
| `maxlen=7` | `gesture_recog.py` | Higher is steadier but slower |
| `13`, `10` | `app.py` | Movement sensitivity |

## Troubleshooting

- **Camera does not open:** close other apps using it, or try `cv.VideoCapture(1)`.
- **Model not found:** run the program from the project root.
- **Poor detection:** use good lighting and keep your whole hand in view.

## Limitations

- Tracks one hand only
- Thumbs up/down need a clearly vertical thumb
