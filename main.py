import gesture_recognizer.gesture_recog as gr

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

app = FastAPI()
app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get("/")
def home():
    return FileResponse("static/index.html")

@app.get("/cam_data")
def cam_data():
    return gr.capture()

# uvicorn main:app --reload