from ursina import *
import cv2 as cv
import gesture_recognizer.gesture_recog as gr

app = Ursina()
cube = Entity(model='cube', color=color.orange, texture='white_cube', scale=2)
EditorCamera()

def update():
    gesture, frame = gr.capture()

    if gesture == "Open_Palm":
        cube.rotation_y += 100 * time.dt
    elif gesture == "Closed_Fist":
        cube.rotation_x += 100 * time.dt
    elif gesture == "Thumb_Up":
        cube.y += 2 * time.dt
    elif gesture == "Thumb_Down":
        cube.y -= 2 * time.dt

    if frame is not None:
        cv.imshow("Camera", frame)
        cv.waitKey(1)

app.run()
gr.close()