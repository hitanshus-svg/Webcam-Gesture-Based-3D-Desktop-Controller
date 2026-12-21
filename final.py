
import pygame
import cv2 as cv
import mediapipe as mp
import time
import math

from mediapipe.tasks import python
from mediapipe.tasks.python import vision

from OpenGL.GL import *
from OpenGL.GLU import *


# 1. MEDIAPIPE INITIALIZATION

option = vision.HandLandmarkerOptions(
    base_options=python.BaseOptions(
        model_asset_path="hand_landmarker.task"
    ),
    running_mode=vision.RunningMode.VIDEO,
    num_hands=1,
    min_hand_detection_confidence=0.65,
    min_hand_presence_confidence=0.65,
    min_tracking_confidence=0.65
)

detector = vision.HandLandmarker.create_from_options(option)

# 2. WEBCAM INITIALIZATION

cap = cv.VideoCapture(0)

if not cap.isOpened():
    detector.close()
    raise RuntimeError("Could not open webcam")

start_time = time.monotonic()

# 3. PYGAME INITIALIZATION

pygame.init()

display = (800, 600)

pygame.display.set_mode(
    display,
    pygame.DOUBLEBUF | pygame.OPENGL
)

pygame.display.set_caption("Tinker Twist")

# 4. OPENGL CONFIGURATION

glEnable(GL_DEPTH_TEST)

glClearColor(0.025, 0.035, 0.065, 1)

glMatrixMode(GL_PROJECTION)
glLoadIdentity()

gluPerspective(
    45,
    display[0] / display[1],
    0.1,
    50
)

# Lighting
glMatrixMode(GL_MODELVIEW)
glLoadIdentity()

glEnable(GL_LIGHTING)
glEnable(GL_LIGHT0)

glEnable(GL_COLOR_MATERIAL)

glColorMaterial(
    GL_FRONT_AND_BACK,
    GL_AMBIENT_AND_DIFFUSE
)

glEnable(GL_NORMALIZE)

glShadeModel(GL_SMOOTH)

glLightfv(
    GL_LIGHT0,
    GL_AMBIENT,
    (0.25, 0.25, 0.25, 1)
)

glLightfv(
    GL_LIGHT0,
    GL_DIFFUSE,
    (0.9, 0.9, 0.9, 1)
)

glLightfv(
    GL_LIGHT0,
    GL_SPECULAR,
    (0.7, 0.7, 0.7, 1)
)

glLightfv(
    GL_LIGHT0,
    GL_POSITION,
    (0, 0, 0, 1)
)

glMaterialfv(
    GL_FRONT_AND_BACK,
    GL_SPECULAR,
    (0.5, 0.5, 0.5, 1)
)

glMaterialf(
    GL_FRONT_AND_BACK,
    GL_SHININESS,
    45
)

# 5. CUBE GEOMETRY

vertices = [
    (-1, -1, -1),
    ( 1, -1, -1),
    ( 1,  1, -1),
    (-1,  1, -1),

    (-1, -1,  1),
    ( 1, -1,  1),
    ( 1,  1,  1),
    (-1,  1,  1)
]

faces = [
    (0, 1, 2, 3),
    (4, 5, 6, 7),
    (0, 1, 5, 4),
    (2, 3, 7, 6),
    (0, 3, 7, 4),
    (1, 2, 6, 5)
]

normals = [
    (0, 0, -1),
    (0, 0, 1),
    (0, -1, 0),
    (0, 1, 0),
    (-1, 0, 0),
    (1, 0, 0)
]

# 6 COLOR SETS

color_sets = [

    [(1, 0, 0)] * 6,  # Red
    [(0, 1, 0)] * 6,  # Green
    [(0, 0, 1)] * 6,  # Blue
    [(0.8, 0.1, 1)] * 6,  # Purple
    [(1, 0.6, 0.1)] * 6,  # Orange
    [(0.1, 1, 1)] * 6     # Cyan

]

color_index = 0

active_colors = color_sets[color_index]


# 7. CUBE MOVEMENT VARIABLES


cube_x = 0.0
cube_y = 0.0

target_x = 0.0
target_y = 0.0

rotation_x = 0.0
rotation_y = 0.0

target_rotation_x = 0.0
target_rotation_y = 0.0

smooth_factor = 0.25

PINCH_THRESHOLD = 0.35


# 8. HAND CONNECTIONS


HAND_CONNECTIONS = [

    (0, 1), (1, 2), (2, 3), (3, 4),

    (0, 5), (5, 6), (6, 7), (7, 8),

    (5, 9), (9, 10), (10, 11), (11, 12),

    (9, 13), (13, 14), (14, 15), (15, 16),

    (13, 17), (17, 18), (18, 19), (19, 20),

    (0, 17)
]


# 9. GESTURE CLASSIFICATION

def classify_gesture(hand):
    thumb_tip = hand[4]
    index_tip = hand[8]
    wrist = hand[0]
    middle_base = hand[9]

    hand_scale = math.hypot(
        middle_base.x - wrist.x,
        middle_base.y - wrist.y
    )

    hand_scale = max(hand_scale, 0.001)

    pinch_distance = math.hypot(
        thumb_tip.x - index_tip.x,
        thumb_tip.y - index_tip.y
    )

    pinch_ratio = pinch_distance / hand_scale

    if pinch_ratio < PINCH_THRESHOLD:

        score = int((1 - pinch_ratio / PINCH_THRESHOLD) * 100)

        return "PINCH", score


    finger_pairs = [
        (8, 6, 5),
        (12, 10, 9),
        (16, 14, 13),
        (20, 18, 17)
    ]

    patterns = {

        "OPEN PALM": [True, True, True, True],

        "FIST": [False, False, False, False],

        "PEACE": [True, True, False, False],

        "POINTING": [True, False, False, False]

    }

    scores = {}

    for name, pattern in patterns.items():

        total_score = 0

        for i, (tip, pip, mcp) in enumerate(finger_pairs):

            gap = (hand[pip].y -hand[tip].y)

            finger_length = math.hypot(
                    hand[mcp].x - hand[tip].x,
                    hand[mcp].y - hand[tip].y
                )

            if pattern[i]:
                signed_gap = gap
            else:
                signed_gap = -gap

            normalized_gap = signed_gap / finger_length

            value = max(
                0,
                min(
                    1,
                    (normalized_gap + 0.1) / 0.35
                )
            )

            total_score += value

        scores[name] = int(
            total_score / 4 * 100
        )


    gesture = max(
        scores,
        key=scores.get
    )

    confidence = scores[gesture]

    # Reject uncertain classifications
    sorted_scores = sorted(
        scores.values(),
        reverse=True
    )

    if confidence < 70:
        return "TRANSITION", confidence

    if confidence - sorted_scores[1] < 8:
        return "TRANSITION", confidence

    return gesture, confidence



# 10. DRAW CUBE

def draw_cube():

    glBegin(GL_QUADS)

    for i, face in enumerate(faces):

        glColor3fv(active_colors[i])

        glNormal3fv(normals[i])

        for vertex_index in face:

            glVertex3fv(
                vertices[vertex_index]
            )

    glEnd()


# 11. DRAW WEBCAM HUD

def draw_hud(frame, gesture, confidence, hand_detected):

    overlay = frame.copy()

    cv.rectangle(
        overlay,
        (15, 15),
        (360, 170),
        (15, 20, 35),
        -1
    )

    frame = cv.addWeighted(
        overlay,
        0.78,
        frame,
        0.22,
        0
    )

    cv.putText(
        frame,
        "TINKER TWIST",
        (30, 45),
        cv.FONT_HERSHEY_SIMPLEX,
        0.7,
        (255, 255, 255),
        2
    )

    cv.putText(
        frame,
        "GESTURE: " + gesture,
        (30, 82),
        cv.FONT_HERSHEY_SIMPLEX,
        0.55,
        (0, 255, 180),
        2
    )

    cv.putText(
        frame,
        f"MATCH SCORE: {confidence}%",
        (30, 115),
        cv.FONT_HERSHEY_SIMPLEX,
        0.5,
        (255, 255, 255),
        1
    )

    cv.rectangle(
        frame,
        (30, 130),
        (320, 143),
        (70, 70, 70),
        -1
    )

    bar_width = int(
        290 * confidence / 100
    )

    cv.rectangle(
        frame,
        (30, 130),
        (30 + bar_width, 143),
        (0, 255, 180),
        -1
    )

    status = (
        "TRACKING ACTIVE"
        if hand_detected
        else "WAITING FOR HAND"
    )

    cv.putText(
        frame,
        status,
        (30, 162),
        cv.FONT_HERSHEY_SIMPLEX,
        0.4,
        (0, 220, 255),
        1
    )

    return frame


# 12. MAIN LOOP

clock = pygame.time.Clock()

running = True

previous_gesture = "NO HAND"

gesture_text = "NO HAND"
confidence = 0

while running:
    for event in pygame.event.get():

        if event.type == pygame.QUIT:
            running = False

        if event.type == pygame.KEYDOWN:

            if event.key == pygame.K_ESCAPE:
                running = False

    success, frame = cap.read()

    if not success:
        break

    frame = cv.flip(frame, 1)

    webcam_frame = frame.copy()

    h, w, _ = webcam_frame.shape

    # MEDIAPIPE IMAGE
    
    rgb_frame = cv.cvtColor(
        frame,
        cv.COLOR_BGR2RGB
    )

    newimg = mp.Image(
        mp.ImageFormat.SRGB,
        data=rgb_frame
    )

    timestamp = int(
        (time.monotonic() - start_time) * 1000
    )

    result = detector.detect_for_video(
        newimg,
        timestamp
    )

    # GESTURE DETECTION

    if result.hand_landmarks:

        hand = result.hand_landmarks[0]

        gesture_text, confidence = classify_gesture(hand)

        index_tip = hand[8]

        # PINCH: MOVE CUBE

        if gesture_text == "PINCH":

            target_x = (index_tip.x - 0.5) * 3.5

            target_y = (0.5 - index_tip.y) * 3.5

        # POINTING: ROTATE CUBE

        elif gesture_text == "POINTING":

            target_rotation_y = (
                index_tip.x - 0.5
            ) * 360

            target_rotation_x = (
                index_tip.y - 0.5
            ) * 360

        # PEACE: CHANGE COLOUR

        elif gesture_text == "PEACE":

            if previous_gesture != "PEACE":

                color_index = (
                    color_index + 1
                ) % len(color_sets)

                active_colors = color_sets[color_index]

        # OPEN PALM: RESET CUBE

        elif gesture_text == "OPEN PALM":

            if previous_gesture != "OPEN PALM":

                target_x = 0
                target_y = 0

                target_rotation_x = 0
                target_rotation_y = 0

        # DRAW HAND LANDMARKS

        for landmark in hand:

            x = int(landmark.x * w)
            y = int(landmark.y * h)

            cv.circle(
                webcam_frame,
                (x, y),
                4,
                (0, 255, 180),
                -1
            )

        # DRAW HAND CONNECTIONS

        for start, end in HAND_CONNECTIONS:

            p1 = hand[start]
            p2 = hand[end]

            x1, y1 = int(p1.x * w), int(p1.y * h)
            x2, y2 = int(p2.x * w), int(p2.y * h)

            cv.line(
                webcam_frame,
                (x1, y1),
                (x2, y2),
                (255, 100, 0),
                2
            )

        previous_gesture = gesture_text

    else:

        gesture_text = "NO HAND"
        confidence = 0

        previous_gesture = "NO HAND"

    # SMOOTH CUBE MOVEMENT

    cube_x += (
        target_x - cube_x
    ) * smooth_factor

    cube_y += (
        target_y - cube_y
    ) * smooth_factor

    rotation_x += (
        target_rotation_x - rotation_x
    ) * smooth_factor

    rotation_y += (
        target_rotation_y - rotation_y
    ) * smooth_factor

    # HUD

    webcam_frame = draw_hud(
        webcam_frame,
        gesture_text,
        confidence,
        bool(result.hand_landmarks)
    )

    cv.imshow(
        "Tinker Twist - Gesture Control",
        webcam_frame
    )

    cv.waitKey(1)

    # 13. OPENGL RENDERING

    glClear(
        GL_COLOR_BUFFER_BIT |
        GL_DEPTH_BUFFER_BIT
    )

    glMatrixMode(GL_MODELVIEW)
    glLoadIdentity()


    glTranslatef(
        cube_x,
        cube_y,
        -5
    )

    glRotatef(
        rotation_x,
        1, 0, 0
    )

    glRotatef(
        rotation_y,
        0, 1, 0
    )

    draw_cube()

    pygame.display.flip()

    clock.tick(60)


cap.release()

cv.destroyAllWindows()

detector.close()

pygame.quit()
