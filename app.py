import pygame
from pygame.locals import DOUBLEBUF, OPENGL, QUIT, RESIZABLE
from OpenGL.GL import *
from OpenGL.GLU import gluPerspective
import cv2 as cv
import tools.gesture_recog as gr

V = [(-1,-1,-1), (1,-1,-1), (1,1,-1), (-1,1,-1), (-1,-1,1), (1,-1,1), (1,1,1), (-1,1,1)]
FACES = [(0,1,2,3), (4,5,6,7), (0,4,7,3), (1,5,6,2), (3,2,6,7), (0,1,5,4)]
SHADES = [0.5, 1.0, 0.65, 0.8, 0.9, 0.4]

pygame.init()
font = pygame.font.Font(None, 26)
pygame.display.set_mode((800, 600), DOUBLEBUF | OPENGL | RESIZABLE)
pygame.display.set_caption("Gesture Controller")
glEnable(GL_DEPTH_TEST)

def resize(w, h):
    glViewport(0, 0, w, h)
    glMatrixMode(GL_PROJECTION)
    glLoadIdentity()
    gluPerspective(45, w / max(h, 1), 0.1, 50)
    glMatrixMode(GL_MODELVIEW)

def draw_cube(pos, size, rx, ry, color):
    glLoadIdentity()
    glTranslatef(pos[0], pos[1], -12)
    glRotatef(rx, 1, 0, 0)
    glRotatef(ry, 0, 1, 0)
    glScalef(size, size, size)

    glBegin(GL_QUADS)
    for face, s in zip(FACES, SHADES):
        glColor3f(*(c * s for c in color))
        for i in face:
            glVertex3f(*V[i])
    glEnd()

def draw_camera(frame, gesture):
    h, w = frame.shape[:2]
    small = cv.resize(frame, (240, 240 * h // w))
    rgb = cv.flip(cv.cvtColor(small, cv.COLOR_BGR2RGB), 0)

    win_w, win_h = pygame.display.get_window_size()
    x = win_w - rgb.shape[1] - 10
    y = win_h - rgb.shape[0] - 10

    glPixelStorei(GL_UNPACK_ALIGNMENT, 1)
    glWindowPos2d(x, y)
    glDrawPixels(rgb.shape[1], rgb.shape[0], GL_RGB, GL_UNSIGNED_BYTE, rgb)

    lines = [f"Gesture: {gesture}", f"Confidence: {gr.confidence:.0%}", f"FPS: {clock.get_fps():.0f}"]

    for line in lines:
        label = font.render(line, True, (0, 255, 0), (0, 0, 0))
        data = pygame.image.tostring(label, "RGB", True)
        y -= label.get_height() + 4
        glWindowPos2d(win_w - label.get_width() - 10, y)
        glDrawPixels(label.get_width(), label.get_height(), GL_RGB, GL_UNSIGNED_BYTE, data)

pos, size, rx, ry = [0, 0], 1.0, 0, 0
color = (1.0, 0.5, 0.0)
grab = pinch = None
clock = pygame.time.Clock()
running = True

while running:
    dt = clock.tick(60) / 1000
    running = not any(e.type == QUIT for e in pygame.event.get())
    gesture, frame = gr.capture()

    if gesture == "Closed_Fist":
        if grab is None:
            grab = (gr.wrist, pos[:])
        (x0, y0), (px, py) = grab
        x, y = gr.wrist
        pos = [px + (x - x0) * 13, py + (y0 - y) * 10]
    else:
        grab = None
        rx += 10 * dt
        ry += 20 * dt

    if gesture == "Pinch":
        if pinch is None:
            pinch = (gr.wrist[1], size)
        y0, s0 = pinch
        size = max(0.3, min(2.5, s0 + (y0 - gr.wrist[1]) * 4))
    else:
        pinch = None

    if gesture == "Thumb_Up":
        color = (1.0, 0.5, 0.0)
    elif gesture == "Thumb_Down":
        color = (0.0, 0.8, 0.2)
    elif gesture == "Pointing_Up":
        ry += 150 * dt
    elif gesture == "Victory":
        rx += 150 * dt

    resize(*pygame.display.get_window_size())
    glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
    draw_cube(pos, size, rx, ry, color)
    if frame is not None:
        draw_camera(frame, gesture)
    pygame.display.flip()

gr.close()
pygame.quit()