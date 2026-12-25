// A 3D cube you control with hand gestures.
// Python (scene_demo.py) sends one message per camera frame over a WebSocket:
//   { hand: true, gesture: "pinch", x: 0.4, y: 0.55, size: 0.3 }
// x, y = index knuckle in the camera image (0-1), size = hand size (bigger = closer).

import * as THREE from "three";

// ---------- settings you can tune ----------
const WS_URL = "ws://127.0.0.1:8765";
const POINTER_BOX = { left: 0.12, right: 0.88, top: 0.15, bottom: 0.78 }; // same box as the desktop controller
const ROTATE_GAIN = 3.0;    // radians turned per unit of hand movement (a full box width = 2 units)
const SCALE_GAIN = 1.6;     // how fast peace-sign up/down changes the size
const DEPTH_GAIN = 20;      // how much a change in hand size moves the cube towards the camera
const GRAB_GAIN = 1.6;      // the held cube moves this many times as far on screen as your hand does,
                            // so your hand can stay near the middle of the camera picture
// "Steady hand": the camera's hand position wobbles by a few pixels even when you
// hold still, and the gain makes that visible as a vibrating cube. The position
// the cube sees only moves once your hand has moved further than a small
// dead zone. The dead zone is bigger when you hold still and shrinks when you
// move, so a held cube is steady but a moving cube does not lag.
const STILL_ZONE = 0.04;    // dead zone (in hand units) when the hand is still
const MOVE_ZONE = 0.006;    // ... and when it is moving fast
const ZONE_SHRINK = 0.04;   // how quickly the zone shrinks as the hand speeds up
const FOLLOW_RATE = 32;     // how quickly the cube catches up with its target (per second, per stage)
const DEPTH_MIN = -3;       // how far back / forward the cube can be moved
const DEPTH_MAX = 1.5;
const DEPTH_DEADZONE = 0.01; // hand-size changes smaller than this are ignored (they are noise)
const VIEW_LIMIT = { x: 0.8, y: 0.75 };   // the cube's centre always stays inside this part of the screen
const SCALE_MIN = 0.4;
const SCALE_MAX = 3.0;
// How long a held cube is kept when the pinch is not seen (one message is about 1/27 s):
const GRACE_AMBIGUOUS = 14; // the camera says "fist" or "unknown": most likely a misread pinch (about 0.5 s)
const GRACE_CLEAR = 4;      // it says open palm, pointing, ...: most likely a real let-go (about 0.15 s)
const GRACE_LOST = 12;      // the hand is not seen at all (about 0.45 s)
const RESET_FRAMES = 8;     // three fingers must be held this many messages (about 0.3 s)

// ---------- scene, camera, light ----------
const canvas = document.getElementById("scene");
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true });
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));

const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(50, 1, 0.1, 100);
camera.position.set(0, 1.0, 7);
camera.lookAt(0, 0, 0);

scene.add(new THREE.AmbientLight(0xffffff, 0.8));
const sun = new THREE.DirectionalLight(0xffffff, 1.4);
sun.position.set(3, 5, 4);
scene.add(sun);

const grid = new THREE.GridHelper(24, 24, 0x2f5d85, 0x1b3047);
grid.position.y = -2.8;
scene.add(grid);

// ---------- the cube: a different colour on each face so rotation is easy to see ----------
const FACE_COLOURS = [0x38bdf8, 0x818cf8, 0xf472b6, 0xfacc15, 0x4ade80, 0xf87171];
const materials = FACE_COLOURS.map(
  (colour) => new THREE.MeshStandardMaterial({ color: colour, roughness: 0.45, emissive: 0x000000 })
);
const cube = new THREE.Mesh(new THREE.BoxGeometry(1.4, 1.4, 1.4), materials);
cube.add(new THREE.LineSegments(
  new THREE.EdgesGeometry(cube.geometry),
  new THREE.LineBasicMaterial({ color: 0xffffff })
));
scene.add(cube);
window.cube = cube;   // handy for poking at it in the browser console
window.camera = camera;

// Where the cube is heading. Every frame the real cube moves a little closer
// to these values, which makes the motion smooth even if messages are jittery.
const target = { position: new THREE.Vector3(), rotX: 0, rotY: 0, scale: 1 };

function resetCube() {
  target.position.set(0, 0, 0);
  target.rotX = 0.4;
  target.rotY = 0.6;
  target.scale = 1;
}
resetCube();
cube.rotation.set(target.rotX, target.rotY, 0);

// ---------- HUD elements ----------
const el = {
  dot: document.getElementById("link-dot"),
  link: document.getElementById("link-text"),
  hand: document.getElementById("hand-text"),
  gesture: document.getElementById("gesture-text"),
  action: document.getElementById("action-text"),
  hint: document.getElementById("hint"),
  cursor: document.getElementById("cursor"),
  legend: [...document.querySelectorAll("#legend [data-gesture]")],
};

let notice = { text: "", until: 0 };      // why a grab ended, shown for 2 seconds
function endGrab(reason) {
  grab = null;
  notice = { text: `let go (${reason})`, until: performance.now() + 2000 };
}

function showStatus({ hand, gesture, action }) {
  if (action === "idle" && performance.now() < notice.until) action = notice.text;
  el.hand.textContent = hand ? "detected" : "not detected";
  el.gesture.textContent = gesture.replace("_", " ");
  el.action.textContent = action;
  el.legend.forEach((row) => row.classList.toggle("active", row.dataset.gesture === gesture));
}

// ---------- helpers ----------
const clamp = (v, lo, hi) => Math.min(hi, Math.max(lo, v));

// Camera-image position (0-1) -> screen position from -1 to 1 (y up),
// using the same "pointer box" as the desktop controller so the corners are reachable.
function toNdc(x, y) {
  const fx = clamp((x - POINTER_BOX.left) / (POINTER_BOX.right - POINTER_BOX.left), 0, 1);
  const fy = clamp((y - POINTER_BOX.top) / (POINTER_BOX.bottom - POINTER_BOX.top), 0, 1);
  return { x: fx * 2 - 1, y: 1 - fy * 2 };
}

// The point in the 3D world, at depth z, that appears at screen position ndc.
const raycaster = new THREE.Raycaster();
const plane = new THREE.Plane(new THREE.Vector3(0, 0, 1), 0);
function worldPoint(ndc, z) {
  raycaster.setFromCamera(ndc, camera);
  plane.constant = -z;
  const point = new THREE.Vector3();
  raycaster.ray.intersectPlane(plane, point);
  return point;
}

// Keep the cube's centre on screen. A cube that leaves the screen can never be
// pointed at again, so it is pulled back to the edge instead.
const edge = new THREE.Vector3();
function keepInView(position) {
  edge.copy(position).project(camera);               // world -> screen (-1 to 1)
  edge.x = clamp(edge.x, -VIEW_LIMIT.x, VIEW_LIMIT.x);
  edge.y = clamp(edge.y, -VIEW_LIMIT.y, VIEW_LIMIT.y);
  edge.unproject(camera);                            // screen -> world, same depth
  position.copy(edge);
}

// Is the cursor on the cube? A generous sphere around the cube makes it easy to hit.
function cursorIsOverCube() {
  raycaster.setFromCamera(cursorTarget, camera);
  const zone = new THREE.Sphere(cube.position, 0.95 * cube.scale.x);
  return raycaster.ray.intersectsSphere(zone);
}

// ---------- gesture state ----------
const cursorTarget = { x: 0, y: 0 };    // where the on-screen cursor is heading
const cursorShown = { x: 0, y: 0 };     // where it is drawn now (smoothed)
let cursorPlaced = false;               // has the cursor been put anywhere yet?
let hovering = false;                   // recalculated every frame while drawing
let grab = null;                        // the held cube: where it and the hand started, depth, counters
let previous = null;                    // {gesture, ndc} from the last message
let threeCount = 0;
let resetDone = false;

function placeCursor(ndc) {
  cursorTarget.x = ndc.x;
  cursorTarget.y = ndc.y;
  cursorPlaced = true;
}

// Move the held cube so it follows the hand. It moves RELATIVE to where the hand
// was when you grabbed it, multiplied by GRAB_GAIN, so small hand movements reach
// the whole screen. At the edge of the allowed area the starting point slides
// along, so the cube reacts the moment the hand turns back.
const holdPoint = new THREE.Vector3();
function steadyHand(ndc) {
  const now = performance.now();
  const dt = Math.max((now - grab.time) / 1000, 1 / 60);
  grab.time = now;
  const zone = Math.min(STILL_ZONE, Math.max(MOVE_ZONE, STILL_ZONE - ZONE_SHRINK * grab.speed));
  const dx = ndc.x - grab.steadyX;
  const dy = ndc.y - grab.steadyY;
  const distance = Math.hypot(dx, dy);
  let moveX = 0;
  let moveY = 0;
  if (distance > zone) {                       // only the part beyond the dead zone counts
    moveX = dx * (distance - zone) / distance;
    moveY = dy * (distance - zone) / distance;
    grab.steadyX += moveX;
    grab.steadyY += moveY;
  }
  grab.speed += (Math.hypot(moveX, moveY) / dt - grab.speed) * 0.5;   // smoothed speed of the steady point
  return { x: grab.steadyX, y: grab.steadyY };
}
function dragTo(rawNdc, size) {
  // Hand size wobbles (it also changes when you tilt your hand), so smooth it.
  grab.size += (size - grab.size) * 0.25;
  if (grab.reanchor) {
    // The hand was out of view for a moment. Start again from where the cube
    // is now, so it does not leap across the screen to catch up.
    holdPoint.copy(target.position).project(camera);
    grab.cubeX = holdPoint.x;
    grab.cubeY = holdPoint.y;
    grab.handX = rawNdc.x;
    grab.handY = rawNdc.y;
    grab.steadyX = rawNdc.x;
    grab.steadyY = rawNdc.y;
    grab.speed = 0;
    grab.time = performance.now();
    grab.z0 = target.position.z;
    grab.size0 = size;
    grab.size = size;
    grab.reanchor = false;
  }
  const ndc = steadyHand(rawNdc);
  let x = grab.cubeX + (ndc.x - grab.handX) * GRAB_GAIN;
  let y = grab.cubeY + (ndc.y - grab.handY) * GRAB_GAIN;
  const limitedX = clamp(x, -VIEW_LIMIT.x, VIEW_LIMIT.x);
  const limitedY = clamp(y, -VIEW_LIMIT.y, VIEW_LIMIT.y);
  grab.cubeX += limitedX - x;        // slide the starting point if we hit the edge
  grab.cubeY += limitedY - y;

  // Hand closer to the camera = cube closer. x/y are worked out at the cube's
  // new depth, so it stays under the cursor instead of drifting away.
  let change = grab.size - grab.size0;
  change = Math.abs(change) < DEPTH_DEADZONE ? 0 : change - Math.sign(change) * DEPTH_DEADZONE;
  const z = clamp(grab.z0 + change * DEPTH_GAIN, DEPTH_MIN, DEPTH_MAX);
  target.position.copy(worldPoint({ x: limitedX, y: limitedY }, z));
  keepInView(target.position);
}

// While the cube is held, the cursor sits on the cube itself, so you can always
// see that you are still holding it (and the two can never drift apart).
const cubeOnScreen = new THREE.Vector3();
function placeCursorOnCube() {
  cubeOnScreen.copy(target.position).project(camera);
  placeCursor(cubeOnScreen);
}

const HINT_WAITING = el.hint.innerHTML;
const HINT_DESKTOP = "Desktop mode: press <b>Ctrl+Alt+S</b> (or <b>M</b> in the camera window) to control the cube";

function handleMessage(msg) {
  // demo.py tells the page when it is in Desktop mode: the cube is not controlled then.
  desktopMode = msg.mode === "desktop";
  if (msg.mode === "desktop") {
    grab = null;
    previous = null;
    threeCount = 0;
    el.hint.innerHTML = HINT_DESKTOP;
    el.hint.classList.remove("hidden");
    showStatus({ hand: false, gesture: "no hand", action: "desktop mode" });
    return;
  }
  el.hint.classList.add("hidden");

  // No hand. If the cube is held, tracking may have dropped out for a moment
  // (this happens when the hand moves fast), so keep holding it for a short while.
  if (!msg.hand) {
    if (grab && grab.lost < GRACE_LOST) {
      grab.lost += 1;
      grab.reanchor = true;               // when the hand comes back, carry on from where the cube is
      showStatus({ hand: false, gesture: "no hand", action: "holding..." });
      return;
    }
    if (grab) endGrab("hand lost");
    previous = null;
    threeCount = 0;
    showStatus({ hand: false, gesture: "no hand", action: "idle" });
    return;
  }

  const ndc = toNdc(msg.x, msg.y);
  const sameAsBefore = previous && previous.gesture === msg.gesture;
  let action = "idle";

  // A held cube is only let go after the pinch has been missing for a while
  // (GRACE_AMBIGUOUS / GRACE_CLEAR messages in a row). Short gaps (the camera
  // reads "unknown" or "fist" for a few frames while you move fast) must not
  // drop it. While we wait, the cube keeps following the hand, so the motion
  // stays continuous.
  if (grab) {
    grab.slip = msg.gesture === "pinch" ? 0 : grab.slip + 1;
    const ambiguous = msg.gesture === "fist" || msg.gesture === "unknown";
    if (grab.slip > (ambiguous ? GRACE_AMBIGUOUS : GRACE_CLEAR)) endGrab("pinch lost");
  }
  if (grab) {
    grab.lost = 0;
    dragTo(ndc, msg.size);
    placeCursorOnCube();
    previous = { gesture: msg.gesture, ndc };
    showStatus({ hand: true, gesture: msg.gesture, action: grab.slip ? "holding..." : "grabbing" });
    return;
  }
  if (msg.gesture !== "three") { threeCount = 0; resetDone = false; }

  switch (msg.gesture) {
    case "pointing":
      // Only pointing moves the cursor. Any other gesture leaves it where it was.
      placeCursor(ndc);
      action = cursorIsOverCube() ? "aiming (on the cube)" : "aiming";
      break;

    case "pinch":
      if (!cursorPlaced) placeCursor(ndc);
      if (cursorIsOverCube()) {               // start holding the cube
        holdPoint.copy(cube.position).project(camera);
        grab = {
          cubeX: holdPoint.x,     // where the cube is on screen now ...
          cubeY: holdPoint.y,
          handX: ndc.x,           // ... and where your hand is: movement is measured from here
          handY: ndc.y,
          steadyX: ndc.x,         // the hand position after the dead zone (see steadyHand)
          steadyY: ndc.y,
          speed: 0,
          time: performance.now(),
          z0: cube.position.z,
          size0: msg.size,
          size: msg.size,         // smoothed hand size
          slip: 0,         // messages in a row without a pinch
          lost: 0,         // messages in a row without a hand
          reanchor: false,
        };
        dragTo(ndc, msg.size);
        placeCursorOnCube();
        action = "grabbing";
      } else {
        action = "point at the cube first";
      }
      break;

    case "open_palm":
      // Moving the open hand turns the cube, like spinning a trackball.
      if (sameAsBefore) {
        target.rotY += (ndc.x - previous.ndc.x) * ROTATE_GAIN;
        target.rotX -= (ndc.y - previous.ndc.y) * ROTATE_GAIN;
      }
      action = "rotating";
      break;

    case "peace":
      // Peace sign: hand up makes the cube bigger, hand down makes it smaller.
      if (sameAsBefore) {
        target.scale = clamp(target.scale * Math.exp((ndc.y - previous.ndc.y) * SCALE_GAIN),
                             SCALE_MIN, SCALE_MAX);
      }
      action = target.scale >= SCALE_MAX ? "scaling (max size)"
             : target.scale <= SCALE_MIN ? "scaling (min size)" : "scaling";
      break;

    case "three":
      threeCount += 1;
      if (threeCount >= RESET_FRAMES && !resetDone) {
        resetCube();
        resetDone = true;
      }
      action = resetDone ? "reset" : "resetting...";
      break;

    default:    // fist, unknown
      action = "idle";
  }

  previous = { gesture: msg.gesture, ndc };
  showStatus({ hand: true, gesture: msg.gesture, action });
}

// Press R to bring the cube back to the middle (handy if something goes wrong).
window.addEventListener("keydown", (event) => {
  if (event.key === "r" || event.key === "R") resetCube();
});

// ---------- connection to Python ----------
function connect() {
  const socket = new WebSocket(WS_URL);
  socket.onopen = () => {
    el.dot.classList.add("on");
    el.link.textContent = "Connected to Python";
  };
  socket.onmessage = (event) => handleMessage(JSON.parse(event.data));
  socket.onclose = () => {
    el.dot.classList.remove("on");
    el.link.textContent = "Waiting for Python...";
    el.hint.innerHTML = HINT_WAITING;
    el.hint.classList.remove("hidden");
    desktopMode = false;
    grab = null;
    setTimeout(connect, 1000);          // keep trying until Python is running
  };
}
connect();

// ---------- drawing loop ----------
function resize() {
  renderer.setSize(window.innerWidth, window.innerHeight, false);
  camera.aspect = window.innerWidth / window.innerHeight;
  camera.updateProjectionMatrix();
}
window.addEventListener("resize", resize);
resize();

const stage = new THREE.Vector3();   // the point the cube follows (first smoothing stage)
const clock = new THREE.Clock();
let desktopMode = false;       // true while demo.py is in Desktop mode: stop drawing to save the CPU/GPU

function animate() {
  requestAnimationFrame(animate);
  if (desktopMode) { clock.getDelta(); return; }
  const dt = Math.min(clock.getDelta(), 0.1);
  const follow = 1 - Math.exp(-dt * (grab ? 18 : 12));        // 0-1: how far to move towards the target this frame

  // Position is smoothed in two stages (the cube chases a point that chases the
  // target). Messages arrive at slightly uneven times, and one stage turns that
  // into small start-stops; two stages blend them into one smooth motion.
  const catchUp = 1 - Math.exp(-dt * (grab ? FOLLOW_RATE : FOLLOW_RATE * 0.6));
  stage.lerp(target.position, catchUp);
  cube.position.lerp(stage, catchUp);
  cube.rotation.x += (target.rotX - cube.rotation.x) * follow;
  cube.rotation.y += (target.rotY - cube.rotation.y) * follow;
  cube.scale.setScalar(cube.scale.x + (target.scale - cube.scale.x) * follow);

  hovering = previous !== null && cursorPlaced && cursorIsOverCube();

  // glow: orange while held, light blue while the cursor is over it
  const glow = grab ? 0xfb923c : hovering ? 0x38bdf8 : 0x000000;
  materials.forEach((m) => { m.emissive.setHex(glow); m.emissiveIntensity = grab ? 0.45 : 0.3; });

  // the on-screen cursor. While the cube is held it is glued to the cube's real
  // position (not where the cube is heading), so the two never separate.
  if (grab) {
    cubeOnScreen.copy(cube.position).project(camera);
    cursorShown.x = cursorTarget.x = cubeOnScreen.x;
    cursorShown.y = cursorTarget.y = cubeOnScreen.y;
  }
  const c = 1 - Math.exp(-dt * 18);
  cursorShown.x += (cursorTarget.x - cursorShown.x) * c;
  cursorShown.y += (cursorTarget.y - cursorShown.y) * c;
  el.cursor.style.left = `${((cursorShown.x + 1) / 2) * window.innerWidth}px`;
  el.cursor.style.top = `${((1 - cursorShown.y) / 2) * window.innerHeight}px`;
  el.cursor.classList.toggle("live", cursorPlaced && previous !== null);
  el.cursor.classList.toggle("hover", hovering && !grab);
  el.cursor.classList.toggle("grab", grab !== null);

  renderer.render(scene, camera);
}
animate();
