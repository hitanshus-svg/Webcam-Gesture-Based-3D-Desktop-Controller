import * as THREE from 'three';

// 1. Renderer
const renderer = new THREE.WebGLRenderer({ antialias: true });
renderer.setSize(window.innerWidth, window.innerHeight);
document.body.appendChild(renderer.domElement);

// 2. Scene + midnight blue background
const scene = new THREE.Scene();
scene.background = new THREE.Color(0x0b1026);

// 3. Camera (must be created BEFORE using camera.position or camera.lookAt)
const camera = new THREE.PerspectiveCamera(
  100,
  window.innerWidth / window.innerHeight,
  1,
  1000
);
camera.position.set(0, 12, 25);
camera.lookAt(0, 12, 0);

// 4. Snowy ground plane laid flat on XZ
const ground = new THREE.PlaneGeometry(100, 100);
ground.rotateX(-Math.PI / 2);

const snow = new THREE.MeshStandardMaterial({
  color: 0xfffffa,
  roughness: 0.9,
});

const snowground = new THREE.Mesh(ground, snow);
snowground.position.set(0, 0, 0);
scene.add(snowground);

// 5. Lights
const light = new THREE.HemisphereLight(0x0b1026, 0xffffff, 1.2);
scene.add(light);

const light2 = new THREE.DirectionalLight(0xffffff, 1.2);
light2.position.set(0, 1, 2);
scene.add(light2);

const lowerbodystruc=new THREE.SphereGeometry(4);
const lowerbody=new THREE.Mesh(lowerbodystruc,snow);
scene.add(lowerbody)
lowerbody.position.set(0,3,0);

const torsostruct=new THREE.SphereGeometry(2.5);
const torso=new THREE.Mesh(torsostruct,snow);
scene.add(torso)
torso.position.set(0,8,0);
const coal = new THREE.MeshStandardMaterial({
  color: 0x2b2e33,
  roughness: 0.85,
  metalness: 0,
});

const socket = new THREE.SphereGeometry(0.35, 16, 16);
const eye1 = new THREE.Mesh(socket, coal);
const eye2 = new THREE.Mesh(socket, coal);

// Place side-by-side on the front (+Z) of the torso (y = 8, radius = 2.5)
eye1.position.set(-0.7, 8.75, 2.25);
eye2.position.set(0.7, 8.75, 2.25);

scene.add(eye1);
scene.add(eye2);

const carrotMat = new THREE.MeshStandardMaterial({
  color: 0xff6b1a,
  roughness: 0.75,
  metalness: 0.0,
});

const noseGeo = new THREE.ConeGeometry(0.28, 1.4, 20);
noseGeo.rotateX(Math.PI / 2);

const nose = new THREE.Mesh(noseGeo, carrotMat);
nose.position.set(0, 8.0, 4);
scene.add(nose);

let build=1;
let targetbuild=1;

lowerbody.position.set(0, -4, 0);
torso.position.set(0, -1, 0);
eye1.position.set(-80, 8.75, 2.25);
eye2.position.set(80, 8.75, 2.25);
nose.position.set(0, 8, 40);


const snowcount=2000;
const positions=new Float32Array(snowcount*3);
for(let i=0;i<snowcount;i++){
    const id=i*3;
    positions[id]=(Math.random() - 0.5) * 40;
    positions[id+1]=(Math.random()) * 25;
    positions[id+2]=(Math.random() - 0.5) * 40;

}

const geo=new THREE.BufferGeometry();
const posAttr=new THREE.BufferAttribute(positions,3);
geo.setAttribute('position',posAttr);

const mat=new THREE.PointsMaterial({color:0xfffafa,size:0.4});
const flakes=new THREE.Points(geo,mat);
scene.add(flakes);
let targetSnowSpeed=0.15;
let currentGesture='pointing';

function GestureAction(gesture){
  currentGesture=gesture;
  if(gesture=='pointing'){
    targetSnowSpeed=0.15;
  }
  else if(gesture=='pinching'){
    targetSnowSpeed=0;
  }
  else if (gesture=='closed fist'){
    targetbuild=1;
  }
  else if (gesture=='open palm'){
    targetbuild=0;
  }
}

function connectGestureSocket() {
  const socket = new WebSocket('ws://localhost:8080');

  socket.addEventListener('open', () => {
    console.log('Connected to Python gesture WebSocket on ws://localhost:8080');
  });

  socket.addEventListener('message', (event) => {
    try {
      const payload = JSON.parse(event.data);
      if (payload.gesture) {
        GestureAction(payload.gesture);
      }
    } catch {
      GestureAction(event.data.trim().toLowerCase());
    }
  });

  socket.addEventListener('close', () => {
    console.log('Gesture WebSocket disconnected; retrying in 1.5s...');
    setTimeout(connectGestureSocket, 1500);
  });

  socket.addEventListener('error', (err) => {
    console.error('Gesture WebSocket error:', err);
  });
}

connectGestureSocket();

window.addEventListener('resize', () => {
  camera.aspect = window.innerWidth / window.innerHeight;
  camera.updateProjectionMatrix();
  renderer.setSize(window.innerWidth, window.innerHeight);
});


// 6. Resize & render loop
window.addEventListener('keydown', (event) => {
  if (event.repeat) return;
  if (event.key === '1') {
    GestureAction('pointing');
    console.log('Action: Pointing (snow active)');
  } else if (event.key === '2') {
    GestureAction('pinching');
    console.log('Action: Pinching (snow frozen)');
  } else if (event.key=='4'){
    GestureAction('closed fist')
    console.log('Action: Closed Fist (Snowman build)');}
    else if (event.key=='5'){
    GestureAction('open palm')
    console.log('Action: open palm (Snowman melt)');

  }
});

function animate() {
  requestAnimationFrame(animate);
  for(let j=0;j<snowcount*3;j+=3){
    posAttr.array[j+1]-=targetSnowSpeed;
    
    if (posAttr.array[j+1]<0){
    posAttr.array[j+1] = 25;
}
  }
  posAttr.needsUpdate = true;
  
  build=build+ (targetbuild-build)*0.05;
  lowerbody.position.y = -4 + build * 8;    
  torso.position.y = -1 + build * 9;
  eye1.position.x = -8 + build * 7.3;
  eye1.position.y = 1.75 + build * 7;
  eye2.position.x = 8 - build * 7.3;
  eye2.position.y = 1.75 + build * 7;
  nose.position.z = 40 - build * 37.1;



  renderer.render(scene, camera);
}
animate();