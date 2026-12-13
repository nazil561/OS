import * as THREE from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { MeshoptDecoder } from "three/addons/libs/meshopt_decoder.module.js";

const LAYERS = [
  { key: "skeleton", file: "models/skeleton.glb", color: 0xe8dcc0, label: "Bones", on: true, opacity: 1 },
  { key: "muscles", file: "models/muscles.glb", color: 0xb0443c, label: "Muscles", on: true, opacity: 0.55 },
  { key: "nerves", file: "models/nerves.glb", color: 0xf2c94c, label: "Nerves", on: false, opacity: 1 },
];

const stage = document.getElementById("anStage");
const overlay = document.getElementById("anOverlay");
const overlayText = document.getElementById("anOverlayText");
const pickedName = document.getElementById("anPickedName");
const pickedHint = document.getElementById("anPickedHint");
const resetBtn = document.getElementById("resetCameraBtn");

const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 1.5));
renderer.setSize(stage.clientWidth, stage.clientHeight);
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.05;
stage.appendChild(renderer.domElement);

const scene = new THREE.Scene();
scene.background = new THREE.Color(0x030711);

const camera = new THREE.PerspectiveCamera(38, stage.clientWidth / stage.clientHeight, 0.01, 400);
camera.position.set(0, 0.15, 4);

const controls = new OrbitControls(camera, renderer.domElement);
controls.enableDamping = true;
controls.dampingFactor = 0.08;
controls.enablePan = false;
controls.rotateSpeed = 0.75;
controls.zoomSpeed = 0.8;
controls.autoRotateSpeed = 1.1;

scene.add(new THREE.HemisphereLight(0xffffff, 0x1b2740, 2.1));
const keyLight = new THREE.DirectionalLight(0xffffff, 2.3);
keyLight.position.set(3, 4, 5);
scene.add(keyLight);
const rimLight = new THREE.DirectionalLight(0x00f5d4, 1.1);
rimLight.position.set(-4, -1, -3);
scene.add(rimLight);
const fillLight = new THREE.DirectionalLight(0xffb86b, 0.45);
fillLight.position.set(0, -3, -2);
scene.add(fillLight);

const body = new THREE.Group();
scene.add(body);

const layerBox = document.getElementById("anLayers");
const layerInputs = {};

const materials = new Map();

function materialFor(hex, opacity) {
  const key = hex + "|" + opacity.toFixed(2);
  let material = materials.get(key);
  if (!material) {
    material = new THREE.MeshStandardMaterial({
      color: new THREE.Color(hex),
      roughness: 0.62,
      metalness: 0.05,
      side: THREE.DoubleSide,
      transparent: opacity < 1,
      opacity,
      depthWrite: opacity >= 0.99,
    });
    materials.set(key, material);
  }
  return material;
}

function applyMaterials(layer) {
  layer.holder.traverse((o) => {
    if (o.isMesh) o.material = materialFor(o.userData.baseColor, layer.opacity);
  });
}

LAYERS.forEach((layer) => {
  const holder = new THREE.Group();
  holder.name = layer.key;
  holder.visible = layer.on;
  body.add(holder);

  layer.material = null;
  layer.holder = holder;

  const row = document.createElement("label");
  row.className = "an-toggle";
  row.innerHTML =
    '<input type="checkbox" ' +
    (layer.on ? "checked " : "") +
    'data-layer="' +
    layer.key +
    '"><span class="an-toggle__dot" style="background:#' +
    layer.color.toString(16).padStart(6, "0") +
    ';color:#' +
    layer.color.toString(16).padStart(6, "0") +
    '"></span><span class="an-toggle__label">' +
    layer.label +
    '</span><span class="an-toggle__state">' +
    (layer.on ? "ON" : "OFF") +
    "</span>";
  layerBox.appendChild(row);

  const input = row.querySelector("input");
  layerInputs[layer.key] = input;
  input.addEventListener("change", () => {
    holder.visible = input.checked;
    row.querySelector(".an-toggle__state").textContent = input.checked ? "ON" : "OFF";
    if (!input.checked && selectedMesh && selectedMesh.userData.layer === layer.key) select(null);
  });
});

const loader = new GLTFLoader();
loader.setMeshoptDecoder(MeshoptDecoder);
let done = 0;

function setProgress(fraction) {
  overlayText.textContent = "LOADING ANATOMY " + Math.round(Math.min(fraction, 1) * 100) + "%";
}

function originalName(gltf, object) {
  const parser = gltf.parser;
  const association = parser.associations ? parser.associations.get(object) : null;
  const index = association ? association.nodes : undefined;
  const node = parser.json && parser.json.nodes && index !== undefined ? parser.json.nodes[index] : null;
  return (node && node.name) || object.name;
}

LAYERS.forEach((layer) => {
  loader.load(
    layer.file,
    (gltf) => {
      gltf.scene.traverse((o) => {
        if (!o.isMesh) return;
        const source = Array.isArray(o.material) ? o.material[0] : o.material;
        o.userData.baseColor =
          source && source.color
            ? "#" + source.color.getHexString()
            : "#" + layer.color.toString(16).padStart(6, "0");
        o.userData.layer = layer.key;
        o.userData.label = originalName(gltf, o);
        o.material = materialFor(o.userData.baseColor, layer.opacity);
      });
      layer.holder.add(gltf.scene);
      done += 1;
      setProgress(done / LAYERS.length);
      if (done === LAYERS.length) ready();
    },
    (event) => {
      if (event.lengthComputable && event.total) setProgress((done + event.loaded / event.total) / LAYERS.length);
    },
    (error) => {
      done += 1;
      console.error("GLB failed:", layer.file, error && error.message ? error.message : error);
      overlayText.textContent = "FAILED " + layer.file.toUpperCase();
    }
  );
});

let framed = false;

function frame() {
  const box = new THREE.Box3().setFromObject(body);
  if (box.isEmpty()) return;
  const size = box.getSize(new THREE.Vector3());
  const center = box.getCenter(new THREE.Vector3());
  body.position.sub(center);
  const span = Math.max(size.x, size.y, size.z);
  const distance = span / 2 / Math.tan((camera.fov * Math.PI) / 360) * 1.22;
  camera.position.set(0, 0, distance);
  camera.near = Math.max(distance / 500, 0.01);
  camera.far = distance * 30;
  camera.updateProjectionMatrix();
  controls.minDistance = distance * 0.22;
  controls.maxDistance = distance * 5;
  controls.target.set(0, 0, 0);
  controls.update();
  framed = true;
}

function ready() {
  camera.aspect = stage.clientWidth / stage.clientHeight;
  camera.updateProjectionMatrix();
  frame();
  overlay.classList.add("is-hidden");
  document.querySelectorAll(".an-toggle").forEach((el) => el.classList.add("is-ready"));
}

const raycaster = new THREE.Raycaster();
const pointer = new THREE.Vector2();
let selectedMesh = null;
let selectedMaterial = null;
let highlightMaterial = null;

function select(mesh) {
  if (selectedMesh) selectedMesh.material = selectedMaterial;
  if (highlightMaterial) {
    highlightMaterial.dispose();
    highlightMaterial = null;
  }
  selectedMesh = mesh;
  if (!mesh) {
    pickedHint.hidden = false;
    pickedName.textContent = "";
    pickedName.hidden = true;
    return;
  }
  selectedMaterial = mesh.material;
  highlightMaterial = mesh.material.clone();
  highlightMaterial.emissive = new THREE.Color(0x00f5d4);
  highlightMaterial.emissiveIntensity = 0.6;
  mesh.material = highlightMaterial;
  pickedHint.hidden = true;
  pickedName.hidden = false;
  pickedName.textContent = pretty(mesh.userData.label || mesh.name);
}

function pretty(raw) {
  return String(raw || "structure")
    .replace(/\.l$/i, " (left)")
    .replace(/\.r$/i, " (right)")
    .replace(/_/g, " ");
}

function visibleMeshes() {
  const out = [];
  body.traverse((o) => {
    if (o.isMesh && o.visible) {
      let p = o;
      let shown = true;
      while (p && p !== body) {
        if (!p.visible) shown = false;
        p = p.parent;
      }
      if (shown) out.push(o);
    }
  });
  return out;
}

let downAt = null;

renderer.domElement.addEventListener("pointerdown", (e) => {
  downAt = { x: e.clientX, y: e.clientY };
});

renderer.domElement.addEventListener("pointerup", (e) => {
  if (!downAt) return;
  const moved = Math.hypot(e.clientX - downAt.x, e.clientY - downAt.y);
  downAt = null;
  if (moved > 4) return;
  const rect = renderer.domElement.getBoundingClientRect();
  pointer.x = ((e.clientX - rect.left) / rect.width) * 2 - 1;
  pointer.y = -((e.clientY - rect.top) / rect.height) * 2 + 1;
  raycaster.setFromCamera(pointer, camera);
  const hit = raycaster.intersectObjects(visibleMeshes(), false)[0];
  select(hit ? hit.object : null);
});

const opacityInput = document.getElementById("anMuscleOpacity");
const opacityValue = document.getElementById("anMuscleOpacityValue");
if (opacityInput) {
  opacityInput.addEventListener("input", () => {
    const value = Number(opacityInput.value);
    const muscles = LAYERS.find((l) => l.key === "muscles");
    muscles.opacity = value;
    select(null);
    applyMaterials(muscles);
    if (opacityValue) opacityValue.textContent = Math.round(value * 100) + "%";
  });
}

const spinInput = document.getElementById("anSpin");
if (spinInput) {
  spinInput.addEventListener("change", () => {
    controls.autoRotate = spinInput.checked;
  });
}

if (resetBtn) {
  resetBtn.addEventListener("click", () => {
    const current = LAYERS.filter((l) => layerInputs[l.key].checked);
    if (!current.length) return;
    frame();
    select(null);
  });
}

function resize() {
  const w = stage.clientWidth;
  const h = stage.clientHeight;
  if (!w || !h) return;
  renderer.setSize(w, h);
  camera.aspect = w / h;
  camera.updateProjectionMatrix();
}

window.addEventListener("resize", resize);
if (window.ResizeObserver) new ResizeObserver(resize).observe(stage);

function animate() {
  requestAnimationFrame(animate);
  controls.update();
  renderer.render(scene, camera);
}

animate();

window.__an = {
  renderer,
  scene,
  camera,
  body,
  layers: LAYERS,
  probe() {
    const box = new THREE.Box3().setFromObject(body);
    let meshes = 0;
    body.traverse((o) => {
      if (o.isMesh) meshes += 1;
    });
    const round = (v) => v.map((n) => +n.toFixed(3));
    return {
      meshes,
      size: round(box.getSize(new THREE.Vector3()).toArray()),
      boxCenter: round(box.getCenter(new THREE.Vector3()).toArray()),
      bodyOffset: round(body.position.toArray()),
      camera: round(camera.position.toArray()),
      triangles: renderer.info.render.triangles,
      calls: renderer.info.render.calls,
      glError: renderer.getContext().getError(),
      framed,
    };
  },
  pickAt(x, y) {
    const rect = renderer.domElement.getBoundingClientRect();
    pointer.x = ((x - rect.left) / rect.width) * 2 - 1;
    pointer.y = -((y - rect.top) / rect.height) * 2 + 1;
    raycaster.setFromCamera(pointer, camera);
    const hit = raycaster.intersectObjects(visibleMeshes(), false)[0];
    return hit
      ? { name: hit.object.name, layer: hit.object.userData.layer, distance: +hit.distance.toFixed(3) }
      : null;
  },
};
