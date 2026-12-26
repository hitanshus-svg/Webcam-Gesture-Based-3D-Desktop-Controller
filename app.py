from ursina import *
import cv2 as cv
import tools.gesture_recog as gr

app = Ursina()
cube = Entity(model='cube', color=color.orange, texture='white_cube', scale=2)
EditorCamera()

grab = None  # (wrist start, cube start)

def update():
    global grab
    gesture, frame = gr.capture()

    if gesture == "Closed_Fist":
        if grab is None:
            grab = (gr.wrist, Vec3(cube.position))
        (x0, y0), start = grab
        x, y = gr.wrist
        cube.position = start + Vec3((x - x0) * 15, (y0 - y) * 10, 0)
    else:
        grab = None

    if gesture != "Closed_Fist":
        cube.rotation_y += 20 * time.dt
        cube.rotation_x += 10 * time.dt

    if gesture == "Thumb_Up":
        cube.color = color.orange
    elif gesture == "Thumb_Down":
        cube.color = color.green
    elif gesture == "Pointing_Up":
        cube.rotation_y += 150 * time.dt
    elif gesture == "Victory":
        cube.rotation_x += 150 * time.dt

    if frame is not None:
        cv.imshow("Camera", frame)
        cv.waitKey(1)

app.run()
gr.close()