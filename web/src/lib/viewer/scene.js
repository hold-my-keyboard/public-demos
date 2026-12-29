import * as THREE from 'three';
import { DRACOLoader } from 'three/addons/loaders/DRACOLoader.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { makeProjector } from './surface.js';

function illuminate(scene) {
  scene.add(new THREE.HemisphereLight(0xfff4f1, 0xd8c5bf, 1.08));
  function softbox(position, color, energy) {
    const light = new THREE.DirectionalLight(color, energy);
    light.position.set(...position);
    scene.add(light);
    return light;
  }
  const key = softbox([45, 55, 44], 0xffede2, 1.98);
  softbox([-44, 20, 35], 0xdbe4ff, .63);
  softbox([-50, 31, -39], 0xd7edff, 2.12);
  softbox([22, 41, -45], 0xffdcca, 1.67);
  key.castShadow = true;
  key.shadow.mapSize.set(2048, 2048);
  Object.assign(key.shadow.camera, { left: -36, right: 36, top: 34, bottom: -47, near: 3, far: 180 });
  key.shadow.normalBias = .052;
  key.shadow.bias = -.00018;
  return key;
}

function freeTree(root) {
  const assets = new Set();
  root.traverse((mesh) => {
    if (!mesh.isMesh) return;
    assets.add(mesh.geometry);
    assets.add(mesh.material);
    for (const item of Object.values(mesh.material)) if (item?.isTexture) assets.add(item);
  });
  for (const asset of assets) asset.dispose();
}

export async function createViewer(canvas, study, signal) {
  const decoder = new DRACOLoader().setWorkerLimit(3);
  const reader = new GLTFLoader().setDRACOLoader(decoder);
  const [gltf, shot, board] = await Promise.all([
    reader.loadAsync(study.model),
    fetch(study.shot, { signal }).then(response => response.json()),
    new THREE.TextureLoader().loadAsync(study.board)
  ]).finally(() => decoder.dispose());
  if (signal.aborted) {
    freeTree(gltf.scene);
    board.dispose();
    return;
  }
  const renderer = new THREE.WebGLRenderer({ canvas, alpha: true, antialias: true, powerPreference: 'high-performance' });
  renderer.setPixelRatio(Math.min(Math.max(window.devicePixelRatio, 1.4), 2));
  board.colorSpace = THREE.SRGBColorSpace;
  const scene = new THREE.Scene();
  const model = gltf.scene;
  model.scale.setScalar(shot.unitsPerMeter);
  scene.add(model);
  const camera = new THREE.OrthographicCamera(-1, 1, 1, -1, 1, 500);
  const controls = new OrbitControls(camera, canvas);
  controls.enableDamping = false;
  controls.zoomToCursor = true;
  controls.minPolarAngle = .18;
  controls.maxPolarAngle = Math.PI - .18;
  controls.minZoom = .34;
  controls.maxZoom = 5;
  controls.rotateSpeed = .64;
  const aim = new THREE.Vector3(...shot.target);
  const axis = new THREE.Vector3(...shot.eye).normalize();
  const reference = new THREE.OrthographicCamera(-shot.size/2, shot.size/2, shot.size/2, -shot.size/2, 1, 500);
  reference.up.set(...shot.up);
  reference.position.copy(aim).addScaledVector(axis, 240);
  reference.lookAt(aim);
  const projector = makeProjector(renderer, scene, reference, board, study.crop);
  const key = illuminate(scene);
  const materials = new Set();
  let triangles = 0;
  model.traverse((mesh) => {
    if (!mesh.isMesh) return;
    mesh.castShadow = mesh.receiveShadow = true;
    triangles += (mesh.geometry.index?.count ?? mesh.geometry.attributes.position.count) / 3;
    materials.add(mesh.material);
  });
  for (const material of materials) projector.apply(material);
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFShadowMap;
  renderer.shadowMap.autoUpdate = false;
  renderer.shadowMap.needsUpdate = true;
  const bounds = new THREE.Box3().setFromObject(model, true);
  const fullHeight = bounds.max.y - bounds.min.y;
  const wire = new THREE.MeshBasicMaterial({ color: 0xc4d4e1, wireframe: true, side: THREE.DoubleSide });
  let view = 'portrait', projection = true, spin = false, frame, previous = 0, active = true;
  const facing = new THREE.Vector3();

  function draw() {
    if (!active) return;
    facing.subVectors(camera.position, controls.target).normalize();
    projector.amount.value = projection ? 1 - THREE.MathUtils.smoothstep(facing.angleTo(axis), .01, .285) : 0;
    renderer.render(scene, camera);
  }
  function resize() {
    const width = canvas.clientWidth, height = canvas.clientHeight;
    if (!width || !height) return;
    const ratio = width / height;
    const vertical = view === 'body' ? fullHeight * Math.max(1.31, 1 + 164/height) : view === 'compare' ? shot.size : shot.size * 1.07;
    const size = vertical / Math.min(1, ratio / (view === 'body' ? .44 : view === 'compare' ? 1 : .85));
    Object.assign(camera, { top: size/2, bottom: -size/2, left: -ratio*size/2, right: ratio*size/2 });
    camera.updateProjectionMatrix();
    renderer.setSize(width, height, false);
    draw();
  }
  function reset(mode = view) {
    view = mode;
    camera.zoom = 1;
    controls.enabled = mode !== 'compare';
    if (mode === 'body') {
      camera.up.set(0, 1, 0);
      controls.target.copy(bounds.getCenter(new THREE.Vector3()));
      controls.target.y -= fullHeight*.019;
      camera.position.copy(controls.target).add(new THREE.Vector3(65, 4, 235));
    } else {
      camera.up.copy(reference.up);
      controls.target.copy(aim);
      if (mode === 'portrait') controls.target.addScaledVector(reference.up, 1.15);
      camera.position.copy(controls.target).addScaledVector(axis, 240);
    }
    controls.update();
    resize();
  }
  function tick(time) {
    if (!active || !spin) return;
    if (previous) {
      const angle = Math.min(time-previous, 60)*.00032;
      camera.position.sub(controls.target).applyAxisAngle(new THREE.Vector3(0,1,0), angle).add(controls.target);
      controls.update();
    }
    previous = time;
    frame = requestAnimationFrame(tick);
  }
  const observer = new ResizeObserver(resize);
  observer.observe(canvas);
  controls.addEventListener('change', draw);
  reset();
  return {
    stats: { triangles, materials: materials.size, height: fullHeight },
    reset,
    rotate(value) {
      spin = value;
      previous = 0;
      cancelAnimationFrame(frame);
      if (spin) frame = requestAnimationFrame(tick);
    },
    projection(value) { projection = value; draw(); },
    wireframe(value) { scene.overrideMaterial = value ? wire : null; draw(); },
    dispose() {
      active = false;
      cancelAnimationFrame(frame);
      observer.disconnect();
      controls.dispose();
      projector.dispose();
      key.shadow.dispose();
      board.dispose();
      wire.dispose();
      freeTree(model);
      renderer.dispose();
    }
  };
}
