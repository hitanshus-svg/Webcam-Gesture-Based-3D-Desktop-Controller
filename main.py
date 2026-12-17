from pathlib import Path
import cv2 as cv
import mediapipe as mp
from mediapipe.framework.formats import landmark_pb2
import numpy as np
import time

import asyncio
import websockets
import json
import threading

BaseOptions = mp.tasks.BaseOptions
HandLandmarker = mp.tasks.vision.HandLandmarker
HandLandmarkerOptions = mp.tasks.vision.HandLandmarkerOptions
VisionRunningMode = mp.tasks.vision.RunningMode
model_path = Path(__file__).resolve().parent / "models" / "hand_landmarker.task"
options = HandLandmarkerOptions(
    base_options=BaseOptions(model_asset_path=str(model_path)),
    running_mode=VisionRunningMode.VIDEO,
    num_hands=2,
)
def angle_deg(a:np.ndarray,b:np.ndarray,c:np.ndarray,)->float:
    v1=a-b
    v2=c-b
    n1=np.linalg.norm(v1)
    n2=np.linalg.norm(v2)
    if n1<1e-6 or n2<1e-6:
        return 0.0
    cos_theta=np.dot(v1,v2)/(n1*n2)
    cos_theta=np.clip(cos_theta,-1.0,1.0)
    return float(np.degrees(np.arccos(cos_theta)))
def is_pointing(landmarks) -> bool:
    pts = np.asarray(landmarks, dtype=np.float32)[:, :2]
    if pts.shape[0] < 21:
        return False

    # MCP, PIP, TIP
    joints = {
        "index": (pts[5], pts[6], pts[8]),
        "middle": (pts[9], pts[10], pts[12]),
        "ring": (pts[13], pts[14], pts[16]),
        "pinky": (pts[17], pts[18], pts[20]),
    }
    angles = {
        name: angle_deg(mcp, pip, tip)
        for name, (mcp, pip, tip) in joints.items()
    }
    index_extended = angles["index"] > 150.0
    others = (
        angles["middle"] < 115.0
        and angles["ring"] < 115.0
        and angles["pinky"] < 115.0
    )
    # Guard against pinch
    palm_scale = np.linalg.norm(pts[9] - pts[0])
    if palm_scale < 1e-6:
        return False
    pinch_dist = np.linalg.norm(pts[4] - pts[8]) / palm_scale
    not_pinching = pinch_dist > 0.35

    return bool(index_extended and others and not_pinching)

def is_pinch(landmarks,pinch_threshold:float=0.25)->bool:
    pts = np.asarray(landmarks, dtype=np.float32)[:, :2]
    if pts.shape[0] < 21:
        return False
    palm_scale = np.linalg.norm(pts[9] - pts[0])
    if palm_scale < 1e-6:
        return False
    tip_distance=np.linalg.norm(pts[4]-pts[8])
    pinch=tip_distance/palm_scale
    index_angle=angle_deg(pts[5],pts[6],pts[8])
    index_not_straight=index_angle<160.0
    return bool((pinch<pinch_threshold) and index_not_straight)

def is_open_palm(landmarks, extension_threshold: float = 148.0) -> bool:
    pts = np.asarray(landmarks, dtype=np.float32)[:, :2]
    if pts.shape[0] < 21:
        return False

    # MCP, PIP, TIP
    joints = {
        "index": (pts[5], pts[6], pts[8]),
        "middle": (pts[9], pts[10], pts[12]),
        "ring": (pts[13], pts[14], pts[16]),
        "pinky": (pts[17], pts[18], pts[20]),
    }
    angles = {
        name: angle_deg(mcp, pip, tip)
        for name, (mcp, pip, tip) in joints.items()
    }
    thumb_angle = angle_deg(pts[2], pts[3], pts[4])

    all_extended = (
        angles["index"] > extension_threshold
        and angles["middle"] > extension_threshold
        and angles["ring"] > extension_threshold
        and angles["pinky"] > extension_threshold
        and thumb_angle > (extension_threshold - 15.0)
    )

    palm_scale = np.linalg.norm(pts[9] - pts[0])
    if palm_scale < 1e-6:
        return False

    pinch_dist = np.linalg.norm(pts[4] - pts[8]) / palm_scale
    not_pinching = pinch_dist > 0.35

    return bool(all_extended and not_pinching)
def is_closed_fist(landmarks,curl_threshold: float= 115.0)->bool:
    pts = np.asarray(landmarks, dtype=np.float32)[:, :2]
    palm_scale = np.linalg.norm(pts[9] - pts[0])
    if palm_scale < 1e-6:
        return False
    if pts.shape[0] < 21:
        return False

    # MCP, PIP, TIP
    joints = {
        "index": (pts[5], pts[6], pts[8]),
        "middle": (pts[9], pts[10], pts[12]),
        "ring": (pts[13], pts[14], pts[16]),
        "pinky": (pts[17], pts[18], pts[20]),
    }
    angles = {
        name: angle_deg(mcp, pip, tip)
        for name, (mcp, pip, tip) in joints.items()
    }
    curled = (
        angles["index"]<115.0 
        and angles["middle"] < 115.0
        and angles["ring"] < 115.0
        and angles["pinky"] < 115.0
    )
    thumb_angle = angle_deg(pts[2], pts[3], pts[4])
    thumb_not_extended=thumb_angle<160.0
    thumb_dist_ratio = np.linalg.norm(pts[4] - pts[9]) / palm_scale
    thumb_tucked = thumb_dist_ratio < 0.85

    return bool(curled and thumb_not_extended and thumb_tucked)

# def is_peace_sign(landmarks,extension_threshold:float=148.0,curl_threshold:float=115.0)->bool:
#     pts = np.asarray(landmarks, dtype=np.float32)[:, :2]
#     if pts.shape[0] < 21:
#         return False

#     # MCP, PIP, TIP
#     joints = {
#         "index": (pts[5], pts[6], pts[8]),
#         "middle": (pts[9], pts[10], pts[12]),
#         "ring": (pts[13], pts[14], pts[16]),
#         "pinky": (pts[17], pts[18], pts[20]),
#     }
#     angles = {
#         name: angle_deg(mcp, pip, tip)
#         for name, (mcp, pip, tip) in joints.items()
#     }
#     index_extended = angles["index"] > extension_threshold
#     middle_extended=angles["middle"]>extension_threshold
    
#     others = (angles["ring"] < curl_threshold
#         and angles["pinky"] < curl_threshold
#     )
#     # Guard against pinch
#     palm_scale = np.linalg.norm(pts[9] - pts[0])
#     if palm_scale < 1e-6:
#         return False
#     pinch_dist = np.linalg.norm(pts[4] - pts[8]) / palm_scale
#     not_pinching = pinch_dist > 0.35

#     return bool(index_extended and middle_extended and others and not_pinching)


connected_clients=set()
ws_loop=None

async def _ws_handler(websocket):
    connected_clients.add(websocket)
    try:
        async for _ in websocket:
            pass
    finally:
        connected_clients.discard(websocket)

async def _broadcaster_json(payload:str):
    if connected_clients:
        await asyncio.gather(
            *(client.send(payload) for client in list(connected_clients)),
            return_exceptions=True,
        )
def send_gesture(gesture:str):
    if ws_loop is not None and connected_clients:
        message=json.dumps({"gesture":gesture})
        asyncio.run_coroutine_threadsafe(_broadcaster_json(message),ws_loop)

def start_ws_server(host: str='localhost',port: int = 8080):
    global ws_loop
    def _run_server():
        global ws_loop
        ws_loop=asyncio.new_event_loop()
        asyncio.set_event_loop(ws_loop)

        async def _main():
            async with websockets.serve(_ws_handler,host,port):
                print(f"WebSocket server listening on ws://{host}:{port}")
                await asyncio.Future()
        ws_loop.run_until_complete(_main())
    threading.Thread(target=_run_server, daemon=True).start()
start_ws_server(host='localhost',port=8080)
last_sent_gesture=None

    

with HandLandmarker.create_from_options(options) as landmarker:
    print("HandLandmarker initialized successfully from:", model_path)
    #0 represents webcam
    capture = cv.VideoCapture(0)
    #record loop start time for timestamp accuracy
    start=time.perf_counter()
    # track previous timestamp to check strictly larger next val
    last=-1
    mp_hands_conn = mp.solutions.hands.HAND_CONNECTIONS
    mp_drawing = mp.solutions.drawing_utils
    mp_drawing_styles = mp.solutions.drawing_styles
    landmark_style = mp_drawing_styles.get_default_hand_landmarks_style()
    connection = mp_drawing_styles.get_default_hand_connections_style()
    while True:
        isTrue, frame= capture.read()
        if not isTrue:
            break
        frame = cv.flip(frame, 1)

        elapsed_time=int((time.perf_counter()-start)*1000)
        timestamp=max(elapsed_time,last+1)
        #fps calc
        fps=1000.0/(timestamp-last)
        last=timestamp
        #display fps
        cv.putText(frame, str(int(fps))+" FPS", (10, 70), cv.FONT_HERSHEY_COMPLEX, 1, (0,255,0), 2)


        rgb_frame = cv.cvtColor(frame, cv.COLOR_BGR2RGB)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_frame)
        detection_result = landmarker.detect_for_video(mp_image, timestamp)
        detected_gesture=None



        height,width,_=frame.shape
        #list of hands, each hand has 21 (cx cy) tuples
        all_hand_pixels=[] 
        for hand_landmarks in detection_result.hand_landmarks:
            hand_pixels=[]
            for l in hand_landmarks:
                cx=int(l.x*width)
                cy=int(l.y*height)
                hand_pixels.append((cx,cy))
            all_hand_pixels.append(hand_pixels)
        # for hand_landmarks in detection_result.hand_landmarks:
            hand_proto = landmark_pb2.NormalizedLandmarkList(
                landmark=[
                    landmark_pb2.NormalizedLandmark(x=l.x, y=l.y, z=l.z)
                    for l in hand_landmarks
                ]
            )  # closed NormalizedLandmarkList(...)
            mp_drawing.draw_landmarks(frame,hand_proto,mp_hands_conn,landmark_style,connection,)  # passed hand_proto
            if is_pointing(hand_pixels):
                label, color = "POINTING", (0, 255, 255)
                detected_gesture='pointing'
            elif is_pinch(hand_pixels):
                label, color = "PINCH", (0, 255, 255)
                detected_gesture='pinching'
            elif is_open_palm(hand_pixels):
                label, color = "OPEN PALM", (0, 255, 255)
                detected_gesture='open palm'
            elif is_closed_fist(hand_pixels):
                label, color = "CLOSED FIST", (0, 255, 255)
                detected_gesture='closed fist'
            # elif is_peace_sign(hand_pixels):
            #     label, color = "PEACE SIGN", (0, 255, 255)
            #     detected_gesture='peace'
            else:
                label, color = "...", (200, 200, 200)
            cv.putText(frame, label, (20, 45), cv.FONT_HERSHEY_SIMPLEX, 1.0, color, 2)
            if detected_gesture is not None:
                break
        if detected_gesture is not None and detected_gesture !=last_sent_gesture:
             last_sent_gesture=detected_gesture
             send_gesture(detected_gesture)
             print("Send gesture:",detected_gesture)
            

        cv.imshow('WebCam',frame)
        if cv.waitKey(1) & 0xFF == ord('q'):
            break
    capture.release()
    cv.destroyAllWindows()