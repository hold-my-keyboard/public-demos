import * as THREE from 'three';
import { DRACOLoader } from 'three/addons/loaders/DRACOLoader.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { finishMaterial } from './surface.js';
import { createMotion } from './motion.js';
import { createFace } from './face.js';

function illuminate(scene) {
  const lamps = new THREE.Group();
  scene.add(lamps);
  lamps.add(new THREE.HemisphereLight(0xfff7ed, 0xc8ada0, .9));
  function softbox(position, color, energy) {
    const light = new THREE.DirectionalLight(color, energy);
    light.position.set(...position);
    lamps.add(light);
    return light;
  }
  const key = softbox([72, 48, 46], 0xfff2e8, 2.57);
  softbox([-34, 17, 51], 0xdbe9ff, .55);
  softbox([-60, 15, -37], 0xdde8ff, 2.49);
  softbox([22, 28, -58], 0xffe3d3, 1.32);
  softbox([35, -12, 75], 0xffe7d8, .49);
  key.castShadow = true;
  key.shadow.intensity = .65;
  key.shadow.radius = 6.2;
  key.shadow.mapSize.set(2048, 2048);
  Object.assign(key.shadow.camera, { left: -36, right: 36, top: 34, bottom: -47, near: 3, far: 180 });
  key.shadow.normalBias = .052;
  key.shadow.bias = -.00018;
  const levels = lamps.children.map(light => light.intensity);
  return {
    change(angle, brightness) {
      lamps.rotation.y = THREE.MathUtils.degToRad(angle);
      lamps.children.forEach((light, i) => light.intensity = levels[i]*brightness);
    },
    dispose() { key.shadow.dispose(); }
  };
}

function freeTree(root) {
  const assets = new Set();
  root.traverse((mesh) => {
    if (!mesh.isMesh) return;
    assets.add(mesh.geometry);
    if (mesh.isSkinnedMesh) assets.add(mesh.skeleton);
    assets.add(mesh.material);
    for (const item of Object.values(mesh.material)) if (item?.isTexture) assets.add(item);
  });
  for (const asset of assets) asset.dispose();
}

export async function createViewer(canvas, study, signal, onTime) {
  const decoder = new DRACOLoader().setWorkerLimit(3);
  const reader = new GLTFLoader().setDRACOLoader(decoder);
  const [gltf, shot] = await Promise.all([
    reader.loadAsync(study.model),
    fetch(study.shot, { signal }).then(response => response.json())
  ]).finally(() => decoder.dispose());
  if (signal.aborted) {
    freeTree(gltf.scene);

    return;
  }
  const renderer = new THREE.WebGLRenderer({ canvas, alpha: true, antialias: true, powerPreference: 'high-performance' });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 1.75));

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
  const portraitUp = new THREE.Vector3(...shot.up);
  const lighting = illuminate(scene);
  const materials = new Set();
  const outer = [];
  let triangles = 0;
  model.traverse((mesh) => {
    if (!mesh.isMesh) return;
    mesh.castShadow = !mesh.material.name.includes("Loose fibres");
    mesh.receiveShadow = true;
    if (mesh.isSkinnedMesh) mesh.frustumCulled = false;
    // Blender splits the continuous skin into two primitives at the collar.
    // Facial targets have zero displacement below it. Skip their GPU work.
    if (mesh.material.name.startsWith('Base layer |')) {
      mesh.geometry.morphAttributes = {};
      delete mesh.morphTargetDictionary;
      delete mesh.morphTargetInfluences;
      mesh.castShadow = false;
    }
    triangles += (mesh.geometry.index?.count ?? mesh.geometry.attributes.position.count) / 3;
    materials.add(mesh.material);
    if (/^(Cloth|Armor|Lights|Leather|Rubber) \|/.test(mesh.material.name)) outer.push(mesh);
  });
  for (const material of materials) finishMaterial(material, shot.unitsPerMeter);
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFShadowMap;
  renderer.shadowMap.autoUpdate = false;
  renderer.shadowMap.needsUpdate = true;
  const bounds = new THREE.Box3().setFromObject(model, true);
  const fullHeight = bounds.max.y - bounds.min.y;
  const motion = createMotion(scene, model, gltf.animations, bounds.min.y, onTime);
  const face = createFace(model);
  const wire = new THREE.MeshBasicMaterial({ color: 0xc4d4e1, wireframe: true, side: THREE.DoubleSide });
  let view = 'portrait', spin = false, frame, previous = 0, active = true;

  function draw() {
    if (!active) return;
    motion.prepare(view === 'body', scene.overrideMaterial === wire);
    renderer.render(scene, camera);
  }
  let travel;
  const up = new THREE.Vector3(0,1,0);
  const center = bounds.getCenter(new THREE.Vector3());
  center.y -= fullHeight*.031;
  const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
  function frameHeight() {
    const width = canvas.clientWidth, height = canvas.clientHeight;
    if (!width || !height) return;
    const ratio = width / height;
    const vertical = view === 'body' ? fullHeight * Math.max(1.31, 1 + 164/height) :
      view === 'drill' ? 108 : view === 'compare' ? shot.size : shot.size * 1.07;
    return vertical / Math.min(1, ratio / (view === 'body' ? .44 : view === 'compare' ? 1 : .85));
  }
  function frameCamera(size) {
    const ratio = canvas.clientWidth / canvas.clientHeight;
    Object.assign(camera, { top: size/2, bottom: -size/2, left: -ratio*size/2, right: ratio*size/2 });
    camera.updateProjectionMatrix();
  }
  function resize() {
    if (!canvas.clientWidth || !canvas.clientHeight) return;
    frameCamera(frameHeight());
    renderer.setSize(canvas.clientWidth, canvas.clientHeight, false);
    draw();
  }
  function reset(mode = view, smooth = false) {
    travel = null;
    const source = { position: camera.position.clone(), target: controls.target.clone(),
      rotation: camera.quaternion.clone(), size: camera.top*2/camera.zoom };
    view = mode;
    camera.zoom = 1;
    controls.enabled = mode !== 'compare';
    if (mode === 'body') {
      camera.up.set(0, 1, 0);
      controls.target.copy(center);
      camera.position.copy(controls.target).add(motion.active ? new THREE.Vector3(-148, 24, 190) : new THREE.Vector3(65, 4, 235));
    } else if (mode === 'drill') {
      camera.up.set(0, 1, 0);
      controls.target.set(-6, -12, 0);
      camera.position.copy(controls.target).add(new THREE.Vector3(-18, 3, 240));
    } else {
      camera.up.copy(portraitUp);
      controls.target.copy(aim);
      if (mode === 'portrait') controls.target.addScaledVector(portraitUp, 1.15);
      camera.position.copy(controls.target).addScaledVector(axis, 240);
    }
    camera.lookAt(controls.target);
    if (smooth && !reducedMotion.matches && !spin && source.target.distanceTo(controls.target) > .05) {
      travel = { source, destination: controls.target.clone(), orientation: camera.quaternion.clone(),
        distance: camera.position.distanceTo(controls.target), time: 0 };
      controls.enabled = false;
      schedule();
    } else {
      frameCamera(frameHeight());
      controls.update();
      draw();
    }
  }
  function moveCamera(dt) {
    const { source, destination, orientation, distance } = travel;
    travel.time += dt;
    const t = THREE.MathUtils.smootherstep(travel.time, 0, .43);
    camera.quaternion.slerpQuaternions(source.rotation, orientation, t);
    controls.target.lerpVectors(source.target, destination, t);
    camera.position.set(0,0,THREE.MathUtils.lerp(source.position.distanceTo(source.target), distance, t))
      .applyQuaternion(camera.quaternion).add(controls.target);
    frameCamera(THREE.MathUtils.lerp(source.size,frameHeight(),t));
    if (t >= 1) {
      travel = null;
      controls.enabled = true;
      controls.update();
    }
  }
  function tick(time) {
    frame = 0;
    if (!active) return;
    if (!(travel || spin || motion.playing || face.changing)) { previous = 0; return; }
    const dt = previous ? Math.min((time-previous)/1000, .1) : 0;
    previous = time;
    if (motion.playing) {
      motion.advance(dt);
    }
    if (motion.playing || face.changing) {
      face.advance(dt * (motion.playing ? motion.speed : 1), motion.playing, motion.name, motion.time);
      renderer.shadowMap.needsUpdate = true;
    }
    if (travel) moveCamera(dt);
    if (spin && !travel) {
      camera.position.sub(controls.target).applyAxisAngle(up, dt*.32).add(controls.target);
      controls.update();
    } else draw();
    schedule();
  }
  function schedule() {
    if (!frame && (travel || spin || motion.playing || face.changing)) frame = requestAnimationFrame(tick);
    else if (!frame) previous = 0;
  }
  const observer = new ResizeObserver(resize);
  observer.observe(canvas);
  controls.addEventListener('change', draw);
  reset();
  resize();
  return {
    stats: { triangles, materials: materials.size, height: fullHeight,
      bones: model.getObjectsByProperty('isBone', true).length, animations: motion.clips.length },
    clips: motion.clips,
    lighting(angle, brightness) {
      lighting.change(angle, brightness);
      renderer.shadowMap.needsUpdate = true;
      draw();
    },
    baseLayer: [...materials].some(mat => mat.name.startsWith('Base layer |')),
    uniform(visible) {
      for (const mesh of outer) mesh.visible = visible;
      renderer.shadowMap.needsUpdate = true;
      draw();
    },
    expressions: face.expressions,
    express(name, amount) {
      face.set(name, amount);
      schedule();
    },
    select(name) {
      if (!name) face.reset();
      motion.select(name);
      renderer.shadowMap.needsUpdate = true;
      schedule();
    },
    pause(value) { motion.pause(value); schedule(); draw(); },
    seek(value) {
      motion.seek(value);
      face.advance(1, true, motion.name, value, true);
      renderer.shadowMap.needsUpdate = true;
      schedule();
      draw();
    },
    rate: motion.rate,
    rig(value) { motion.showRig(value); draw(); },
    reset,
    rotate(value) {
      spin = value;
      schedule();
    },
    wireframe(value) { scene.overrideMaterial = value ? wire : null; draw(); },
    dispose() {
      active = false;
      cancelAnimationFrame(frame);
      observer.disconnect();
      controls.dispose();
      motion.dispose();
      lighting.dispose();

      wire.dispose();
      freeTree(model);
      renderer.dispose();
    }
  };
}
