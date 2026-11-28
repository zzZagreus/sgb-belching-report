import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import GIF from 'gif.js';
import WebMWriter from 'webm-writer';
import gifWorker from 'gif.js/dist/gif.worker.js?url';

const DURATION = 9;
const DIR = new THREE.Vector3(.866, 0, .5).normalize();
const RIGHT = new THREE.Vector3(.5, 0, -.866).normalize();
const UP = new THREE.Vector3(0, 1, 0);
const GREEN = 0x63ff8d;
const BLUE = 0x54c7ff;
const RED = 0xff4038;
const ORANGE = 0xffb04d;
const stage = document.getElementById('stage');
const statusEl = document.getElementById('status');
const loaderEl = document.getElementById('loader');
const poster = document.getElementById('poster');
const offline = window.__SGB_OFFLINE__ || null;
const gifWorkerUrl = offline?.worker
  ? URL.createObjectURL(new Blob([offline.worker], { type: 'text/javascript' }))
  : gifWorker;

let renderer;
try {
  renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true, powerPreference: 'high-performance' });
} catch (error) {
  loaderEl.textContent = '此浏览器未能启用 WebGL。请开启硬件加速，或换用新版 Chrome / Edge。';
  throw error;
}
renderer.setPixelRatio(1);
renderer.setSize(1920, 1080, false);
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.05;
renderer.domElement.setAttribute('aria-label', 'SGB 三维气流画面；拖动旋转，滚轮缩放');
stage.appendChild(renderer.domElement);

const scene = new THREE.Scene();
scene.background = new THREE.Color(0x202127);
const camera = new THREE.PerspectiveCamera(23, 16 / 9, .01, 20);
const controls = new OrbitControls(camera, renderer.domElement);
controls.enableDamping = true;
controls.dampingFactor = .075;
controls.minDistance = .18;
controls.maxDistance = 3.5;
controls.maxPolarAngle = Math.PI * .94;

scene.add(new THREE.HemisphereLight(0xf4f1ea, 0x292832, 1.55));
const key = new THREE.DirectionalLight(0xfff4e5, 2.4); key.position.set(1.2, 2.3, 1.2); scene.add(key);
const fill = new THREE.DirectionalLight(0xddeaff, 1.0); fill.position.set(-1, 1.6, .8); scene.add(fill);
const rim = new THREE.DirectionalLight(0xffffff, 1.3); rim.position.set(.2, 2.1, -1); scene.add(rim);

const state = { entry: '鼻', direction: 'cycle', sgb: false, paused: false };
let currentFlowDirection = 1;
let currentFlowColor = GREEN;
let panMode = false;
const arrowSets = new Map();
const diffuseSets = new Map();
const lungMeshes = [];
let diaphragm = null;
let glottisRing = null;
let manifest = null;
let simT = 0;
let ready = false;

function vFromBlender(p) { return new THREE.Vector3(p[0], p[2], -p[1]); }
function setStatus(text) { statusEl.textContent = text; }
function smooth(x) { x = Math.max(0, Math.min(1, x)); return x * x * (3 - 2 * x); }
function mod(x, m) { return ((x % m) + m) % m; }

function makeArrowGeometry() {
  const shape = new THREE.Shape();
  shape.moveTo(-.009, -.00115);
  shape.lineTo(.0015, -.00115); shape.lineTo(.0015, -.0038); shape.lineTo(.0095, 0);
  shape.lineTo(.0015, .0038); shape.lineTo(.0015, .00115); shape.lineTo(-.009, .00115); shape.closePath();
  const geo = new THREE.ExtrudeGeometry(shape, { depth: .001, bevelEnabled: false });
  geo.translate(0, 0, -.0005);
  return geo;
}
const arrowGeometry = makeArrowGeometry();
const greenMaterial = new THREE.MeshBasicMaterial({ color: GREEN, toneMapped: false });
const blueMaterial = new THREE.MeshBasicMaterial({ color: BLUE, toneMapped: false });
const redMaterial = new THREE.MeshBasicMaterial({ color: RED, toneMapped: false });
const orangeMaterial = new THREE.MeshBasicMaterial({ color: ORANGE, toneMapped: false });
const airflowGroup = new THREE.Group();
airflowGroup.name = '动态气流箭头';
scene.add(airflowGroup);

function makeSet(name, points, count, sgb = false) {
  const curve = new THREE.CatmullRomCurve3(points.map(vFromBlender), false, 'catmullrom', .5);
  const length = curve.getLength();
  const group = new THREE.Group();
  const items = [];
  const n = count || Math.max(2, Math.min(16, Math.round(length / .026)));
  for (let i = 0; i < n; i++) {
    const mesh = new THREE.Mesh(arrowGeometry, sgb ? redMaterial : greenMaterial);
    mesh.visible = false;
    group.add(mesh); items.push(mesh);
  }
  airflowGroup.add(group);
  arrowSets.set(name, { curve, length, items, group });
}

function makeDiffusion(side, center) {
  const group = new THREE.Group();
  const items = [];
  for (let i = 0; i < 8; i++) {
    const a = i * Math.PI / 4;
    const dir = RIGHT.clone().multiplyScalar(Math.cos(a)).addScaledVector(UP, Math.sin(a)).addScaledVector(DIR, i % 2 ? .25 : -.15).normalize();
    const mesh = new THREE.Mesh(arrowGeometry, greenMaterial);
    mesh.visible = false; group.add(mesh);
    items.push({ mesh, dir });
  }
  airflowGroup.add(group);
  diffuseSets.set(side, { center: vFromBlender(center), items, group });
}

function placeArrow(mesh, p, tangent, direction = 1, scale = 1) {
  const t = tangent.clone().multiplyScalar(direction).normalize();
  let side = DIR.clone().cross(t);
  if (side.lengthSq() < 1e-7) side = RIGHT.clone();
  side.normalize();
  const normal = t.clone().cross(side).normalize();
  const basis = new THREE.Matrix4().makeBasis(t, side, normal);
  mesh.quaternion.setFromRotationMatrix(basis);
  mesh.position.copy(p).addScaledVector(DIR, .012);
  mesh.scale.setScalar(scale);
  mesh.visible = true;
}

function hideArrows() {
  for (const set of arrowSets.values()) for (const mesh of set.items) mesh.visible = false;
  for (const set of diffuseSets.values()) for (const item of set.items) item.mesh.visible = false;
}

function setFlowMaterials(direction) {
  const material = state.sgb
    ? (direction === 1 ? redMaterial : orangeMaterial)
    : (direction === 1 ? greenMaterial : blueMaterial);
  currentFlowColor = state.sgb ? (direction === 1 ? RED : ORANGE) : (direction === 1 ? GREEN : BLUE);
  for (const set of arrowSets.values()) for (const mesh of set.items) mesh.material = material;
  for (const set of diffuseSets.values()) for (const item of set.items) item.mesh.material = material;
}

function animateSet(name, t, direction, travel, scale = 1) {
  const set = arrowSets.get(name);
  if (!set) return;
  const spacing = set.length / set.items.length;
  set.items.forEach((mesh, i) => {
    const u = mod(i * spacing + travel, set.length) / set.length;
    placeArrow(mesh, set.curve.getPointAt(u), set.curve.getTangentAt(u), direction, scale);
  });
}

function animateNormal(t) {
  const phase = 2 * Math.PI * t / DURATION;
  const cycling = state.direction === 'cycle';
  const direction = cycling ? (Math.sin(phase) >= 0 ? 1 : -1) : state.direction;
  currentFlowDirection = direction;
  setFlowMaterials(direction);
  const travel = cycling ? .075 * Math.sin(phase) : t * .12 * direction;
  const names = state.entry === '鼻' ? ['鼻外左', '鼻外右', '鼻'] : ['口外', '口'];
  names.push('左支气管', '右支气管');
  for (const name of names) animateSet(name, t, direction, travel, name.includes('外') ? 1.15 : 1);
  for (const set of diffuseSets.values()) {
    set.items.forEach((item, i) => {
      const u = mod(t * 2 + i / 8, 1);
      const p = set.center.clone().addScaledVector(item.dir, .003 + .035 * u);
      placeArrow(item.mesh, p, item.dir, direction, Math.max(.12, 1 - u));
    });
  }
  const b = cycling ? .5 - .5 * Math.cos(phase) : (direction === 1 ? 1 : 0);
  animateOrgans(b, false);
}

function animateSGB(t) {
  const phase = 2 * Math.PI * t / DURATION;
  const cycling = state.direction === 'cycle';
  const direction = cycling ? (Math.sin(phase) >= 0 ? 1 : -1) : state.direction;
  currentFlowDirection = direction;
  setFlowMaterials(direction);
  const travel = cycling ? .075 * Math.sin(phase) : t * .12 * direction;
  const pathName = state.entry === '鼻' ? 'SGB鼻' : 'SGB口';
  if (state.entry === '鼻') {
    animateSet('鼻外左', t, direction, travel, 1.15);
    animateSet('鼻外右', t, direction, travel, 1.15);
  } else {
    animateSet('口外', t, direction, travel, 1.15);
  }
  animateSet(pathName, t, direction, travel, 1.15);
  const b = cycling ? .5 - .5 * Math.cos(phase) : (direction === 1 ? 1 : 0);
  animateOrgans(b, true);
}

function animateOrgans(b, sgb) {
  for (const mesh of lungMeshes) {
    mesh.position.copy(mesh.userData.basePosition);
    mesh.scale.set(1 + (sgb ? 0 : .035 * b), 1 + (sgb ? 0 : .025 * b), 1 + (sgb ? 0 : .04 * b));
  }
  if (diaphragm) {
    diaphragm.position.copy(diaphragm.userData.basePosition);
    diaphragm.position.y -= (sgb ? .032 : .018) * b;
    diaphragm.scale.set(1 + (sgb ? .015 : .01) * b, 1 - (sgb ? .22 : .12) * b, 1 + (sgb ? .025 : .015) * b);
  }
}

function sample(t) {
  t = mod(t, DURATION);
  hideArrows();
  if (glottisRing) glottisRing.visible = state.sgb;
  if (state.sgb) animateSGB(t); else animateNormal(t);
}

function modeText() {
  const direction = state.direction === 'cycle' ? '呼吸（9 秒循环）' : (state.direction === 1 ? '吸气' : '呼气');
  return `${state.entry}${direction} · ${state.sgb ? 'SBG 红箭，经咽部到食管' : '正常绿箭，经气管到肺'}`;
}

function syncControls() {
  document.querySelectorAll('[data-entry]').forEach(btn => btn.classList.toggle('active', btn.dataset.entry === state.entry));
  document.querySelectorAll('[data-direction]').forEach(btn => btn.classList.toggle('active', btn.dataset.direction === String(state.direction)));
  const toggle = document.getElementById('sgbToggle');
  toggle.textContent = state.sgb ? 'SBG：开' : 'SBG：关';
  toggle.classList.toggle('active', state.sgb);
  toggle.setAttribute('aria-pressed', String(state.sgb));
  setStatus(modeText());
  sample(simT);
}
function setEntry(entry) { state.entry = entry; syncControls(); }
function setDirection(direction) { state.direction = direction; syncControls(); }
function setSGB(value) { state.sgb = Boolean(value); syncControls(); }
function toggleSGB() { setSGB(!state.sgb); }
function setMode(mode) {
  if (mode === 'mouth') setEntry('口');
  else if (mode === 'nose') setEntry('鼻');
  else if (mode === 'inhale') setDirection(1);
  else if (mode === 'exhale') setDirection(-1);
  else if (mode === 'sgb') setSGB(true);
}

const views = {
  overview: { target: new THREE.Vector3(0, 1.33, .10), distance: 1.50 },
  airway: { target: new THREE.Vector3(0, 1.48, .115), distance: .60 },
  chest: { target: new THREE.Vector3(0, 1.385, .095), distance: .55 },
};
function setView(name) {
  const view = views[name];
  if (!view) return;
  controls.target.copy(view.target);
  camera.position.copy(view.target).addScaledVector(DIR, view.distance);
  camera.lookAt(view.target);
  controls.update();
  document.querySelectorAll('[data-view]').forEach(btn => btn.classList.toggle('active', btn.dataset.view === name));
}

function setPanMode(value) {
  panMode = Boolean(value);
  controls.mouseButtons.LEFT = panMode ? THREE.MOUSE.PAN : THREE.MOUSE.ROTATE;
  controls.touches.ONE = panMode ? THREE.TOUCH.PAN : THREE.TOUCH.ROTATE;
  controls.touches.TWO = THREE.TOUCH.DOLLY_PAN;
  renderer.domElement.style.cursor = panMode ? 'grab' : '';
  const button = document.getElementById('panToggle');
  button.classList.toggle('active', panMode);
  button.setAttribute('aria-pressed', String(panMode));
  setStatus(panMode ? '手型模式 · 左键或单指拖动平移镜头' : modeText());
}

function recenterAnimatedMesh(mesh) {
  const center = new THREE.Box3().setFromObject(mesh).getCenter(new THREE.Vector3());
  mesh.geometry = mesh.geometry.clone();
  mesh.geometry.translate(-center.x, -center.y, -center.z);
  mesh.position.copy(center);
  mesh.userData.basePosition = center.clone();
}

function prepareModel(root) {
  root.traverse(obj => {
    if (!obj.isMesh) return;
    obj.frustumCulled = false;
    const materials = Array.isArray(obj.material) ? obj.material : [obj.material];
    for (const mat of materials) {
      if (mat.transparent || mat.opacity < .999) { mat.transparent = true; mat.depthWrite = false; }
      mat.side = THREE.DoubleSide;
      mat.needsUpdate = true;
    }
    if (obj.name.includes('FMA13295')) { diaphragm = obj; recenterAnimatedMesh(obj); }
    if (obj.name.startsWith('FMA') && obj.name.includes('肺')) { lungMeshes.push(obj); recenterAnimatedMesh(obj); }
  });
  scene.add(root);
  const ringGeo = new THREE.TorusGeometry(.009, .0018, 10, 64);
  glottisRing = new THREE.Mesh(ringGeo, redMaterial);
  glottisRing.position.set(0, 1.413, .103);
  glottisRing.quaternion.setFromUnitVectors(new THREE.Vector3(0, 0, 1), DIR);
  glottisRing.visible = false;
  scene.add(glottisRing);
}

function makePaths() {
  for (const [name, data] of Object.entries(manifest.paths)) makeSet(name, data.control_points, undefined, name === 'SGB');
  const ues = manifest.paths.SGB.control_points;
  const nasalSGB = manifest.paths['鼻'].control_points.slice(0, 7).concat(ues.slice(1));
  const oralSGB = manifest.paths['口'].control_points.slice(0, 6).concat(ues.slice(1));
  makeSet('SGB鼻', nasalSGB);
  makeSet('SGB口', oralSGB);
  makeDiffusion('左', [.075, -.085, 1.225]);
  makeDiffusion('右', [-.075, -.085, 1.225]);
}

function draw() {
  controls.update();
  renderer.render(scene, camera);
}

const clock = new THREE.Clock();
let accumulator = 0;
const STEP = 1 / 60;
renderer.setAnimationLoop(() => {
  const dt = Math.min(clock.getDelta(), .1);
  if (!state.paused && ready) {
    accumulator += dt;
    while (accumulator >= STEP) { accumulator -= STEP; simT += STEP; }
  }
  if (ready) sample(simT);
  draw();
});

function download(blob, filename) {
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url; a.download = filename; document.body.appendChild(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 30000);
}

let webmWriter = null;
let webmTimer = null;
let webmRecording = false;
const recordBtn = document.getElementById('recordBtn');
function stopWebM() {
  if (!webmRecording) return;
  webmRecording = false;
  clearInterval(webmTimer);
  recordBtn.disabled = true;
  setStatus('WebM 编码中，请稍候…');
  webmWriter.complete().then(blob => {
    download(blob, `SGB_${modeText().split(' · ')[0]}.webm`);
    recordBtn.textContent = '开始录制'; recordBtn.classList.remove('recording'); recordBtn.disabled = false;
    setStatus('WebM 已导出 · ' + modeText());
  }).catch(error => {
    console.error(error);
    recordBtn.textContent = '开始录制'; recordBtn.classList.remove('recording'); recordBtn.disabled = false;
    setStatus('WebM 编码失败，请改用 GIF 或系统录屏');
  });
}
function startWebM() {
  if (webmRecording) return;
  webmWriter = new WebMWriter({ quality: .94, frameRate: 24, transparent: false });
  webmRecording = true;
  webmTimer = setInterval(() => {
    if (!webmRecording) return;
    try { webmWriter.addFrame(renderer.domElement); } catch (error) { console.error(error); }
  }, 1000 / 24);
  recordBtn.textContent = '停止并下载'; recordBtn.classList.add('recording');
  setStatus('正在录制画布 · 再次点击停止');
}
recordBtn.addEventListener('click', () => { if (webmRecording) stopWebM(); else startWebM(); });

const gifBtn = document.getElementById('gifBtn');
let gifBusy = false;
gifBtn.addEventListener('click', () => {
  if (gifBusy) return;
  if (webmRecording) { setStatus('请先停止 WebM 录制，再导出 GIF'); return; }
  gifBusy = true; gifBtn.disabled = true;
  const gif = new GIF({ workers: 2, quality: 12, width: 960, height: 540, workerScript: gifWorkerUrl });
  const off = document.createElement('canvas'); off.width = 960; off.height = 540;
  const ctx = off.getContext('2d', { alpha: false });
  let frame = 0;
  const timer = setInterval(() => {
    ctx.drawImage(renderer.domElement, 0, 0, 960, 540);
    gif.addFrame(off, { copy: true, delay: 1000 / 24 });
    frame++;
    setStatus(`GIF 取帧 ${frame}/72`);
    if (frame >= 72) { clearInterval(timer); setStatus('GIF 编码中，请稍候…'); gif.render(); }
  }, 1000 / 24);
  gif.on('progress', p => setStatus(`GIF 编码 ${Math.round(p * 100)}%`));
  gif.on('finished', blob => {
    download(blob, `SGB_${modeText().split(' · ')[0]}.gif`);
    gifBusy = false; gifBtn.disabled = false; setStatus('GIF 已导出 · ' + modeText());
  });
  gif.on('abort', () => { gifBusy = false; gifBtn.disabled = false; setStatus('GIF 导出已中止'); });
});

document.getElementById('pauseBtn').addEventListener('click', event => {
  state.paused = !state.paused;
  event.currentTarget.textContent = state.paused ? '继续' : '暂停';
  setStatus((state.paused ? '已暂停 · ' : '已继续 · ') + modeText());
});
document.querySelectorAll('[data-entry]').forEach(btn => btn.addEventListener('click', () => setEntry(btn.dataset.entry)));
document.querySelectorAll('[data-direction]').forEach(btn => btn.addEventListener('click', () => setDirection(btn.dataset.direction === 'cycle' ? 'cycle' : Number(btn.dataset.direction))));
document.getElementById('sgbToggle').addEventListener('click', toggleSGB);
document.querySelectorAll('[data-view]').forEach(btn => btn.addEventListener('click', () => setView(btn.dataset.view)));
controls.addEventListener('start', () => {
  document.querySelectorAll('[data-view]').forEach(btn => btn.classList.remove('active'));
  if (panMode) renderer.domElement.style.cursor = 'grabbing';
});
controls.addEventListener('end', () => { if (panMode) renderer.domElement.style.cursor = 'grab'; });
document.getElementById('panToggle').addEventListener('click', () => setPanMode(!panMode));
document.getElementById('clean').addEventListener('click', () => document.body.classList.add('clean'));
document.getElementById('restore').addEventListener('click', () => document.body.classList.remove('clean'));
addEventListener('keydown', event => {
  if (event.target instanceof HTMLButtonElement) return;
  if (event.key === '1') setEntry('口');
  if (event.key === '2') setEntry('鼻');
  if (event.key === '3') setDirection(1);
  if (event.key === '4') setDirection(-1);
  if (event.key === '5') toggleSGB();
  if (event.key === '6') setDirection('cycle');
  if (event.key === 'Escape') document.body.classList.remove('clean');
});

window.__seek = t => {
  state.paused = true;
  simT = Number.isFinite(Number(t)) && Number(t) >= 0 ? Number(t) : 0;
  sample(simT); draw();
};
window.__play = () => { state.paused = false; clock.getDelta(); };
window.__APP__ = {
  setMode,
  setEntry,
  setDirection,
  setSGB,
  toggleSGB,
  setView,
  setPanMode,
  getCamera: () => ({ position: camera.position.toArray(), target: controls.target.toArray(), panMode }),
  getState: () => ({ ...state, simT, ready, flowDirection: currentFlowDirection, flowColor: currentFlowColor, diaphragmY: diaphragm?.position.y ?? null, diaphragmScaleY: diaphragm?.scale.y ?? null, lungScaleY: lungMeshes[0]?.scale.y ?? null, visibleArrows: airflowGroup.children.reduce((n, g) => n + g.children.filter(x => x.visible).length, 0) }),
  startWebM,
  stopWebM,
};

async function init() {
  try {
    const modelUrl = await Promise.resolve(offline?.modelUrl || './model.glb');
    const manifestPromise = offline
      ? Promise.resolve(offline.manifest)
      : fetch('./manifest.json').then(response => {
          if (!response.ok) throw new Error('气流路径读取失败');
          return response.json();
        });
    const [gltf, loadedManifest] = await Promise.all([
      new GLTFLoader().loadAsync(modelUrl),
      manifestPromise,
    ]);
    manifest = loadedManifest;
    prepareModel(gltf.scene);
    makePaths();
    setView('overview');
    setMode('nose');
    ready = true;
    poster.style.display = 'none'; loaderEl.style.display = 'none';
    sample(0); draw();
    window.__SCENE_READY__ = true;
  } catch (error) {
    console.error(error);
    loaderEl.textContent = '模型加载失败，请刷新重试；仍可查看静态图';
    window.__SCENE_ERROR__ = String(error);
  }
}
const T_PARAM = new URLSearchParams(location.search).get('t');
init().then(() => { if (T_PARAM !== null) window.__seek(T_PARAM); });
