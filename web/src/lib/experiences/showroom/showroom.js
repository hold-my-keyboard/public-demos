import * as THREE from 'three';
import { DRACOLoader } from 'three/addons/loaders/DRACOLoader.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { createAirflow } from './airflow.js';
import { createCamera } from './camera.js';
import { createEngine } from './engine.js';
import { createFinishes } from './finishes.js';
import { createJoints } from './joints.js';
import { LIVERIES, MODES, PANELS } from './menu.js';
import { createMirrors } from './mirrors.js';
import { createPicker } from './picking.js';
import { createStudio } from './studio.js';
import { createVoice } from './voice.js';

// What a click does, by joint. Several joints can lead to one action.
const ACTIONS = {
  'Door.L': 'door-left', 'Door.R': 'door-right', 'Window.L': 'window-left', 'Window.R': 'window-right',
  Bonnet: 'bonnet', Deck: 'cover', WingLift: 'wing', WingTilt: 'wing', Spoiler: 'wing', 'Cap.L': 'oil', 'Cap.R': 'fuel',
  Glovebox: 'glovebox', Steering: 'steering', Start: 'start', Hazard: 'hazard', Shifter: 'shifter',
  'Wheel.FL': 'wheel', 'Wheel.FR': 'wheel', 'Wheel.RL': 'wheel', 'Wheel.RR': 'wheel'
};

const SHELL = /^(Nose|Wing panel|Sill|Quarter|Roof|Screen|Tail|Door|Window|Bonnet|Deck|WingTilt|WingLift|Spoiler|Cap|Luggage|Strut rod)/;
// Castings and pipes that fade in the cutaway to show what runs inside them.
const CASING = /^(Block|Sump|Head|Cam cover|Manifold|Charge cooler|Bend|Air filter|Ancillaries|Reservoirs|Turbo|Exhaust|Silencer)(\.[LR])?$/;
// As outlines only the large bodies help. Screws, clips and cables would bury the pistons.
const OUTLINED = { shell: /^(Paint|Metal \| Brushed)/, casing: /^(Metal \| (Cast|Graphite|Satin|Titanium|Heat)|Plastic|Carbon)/ };
const RUNNING = /^(Internals|Valve gear|Crank|Damper|Piston|Rod|Cam (intake|exhaust)|Intake valve|Exhaust valve)/;
// Nothing of these can be seen while the car is shut, so they are left out until something opens.
const BURIED = ['Turbo.L', 'Turbo.R', 'Exhaust.L', 'Exhaust.R', 'Sump', 'Gearbox', 'Plumbing', 'Oil system', 'Hydraulics'];
// The cutaway puts all of this away, so that the engine stands alone in a hint of the car.
const ASIDE = /^(Cabin|Chassis|Rear structure|Luggage|Hub\.[FR][LR])$/;
const INTERIOR = /^(Cabin|Luggage|Engine|Chassis|Rear structure|Steering|Needle|Shifter|Glovebox|Start|Hazard|Gearbox|Plumbing|Oil system|Hydraulics)/;
const SOFTWARE = /swiftshader|llvmpipe|softpipe|software|basic render/i;

function measure(gl) {
  const info = gl.getExtension('WEBGL_debug_renderer_info');
  const name = info ? gl.getParameter(info.UNMASKED_RENDERER_WEBGL) : '';
  const asked = new URLSearchParams(location.search).get('quality');
  const small = matchMedia('(pointer: coarse)').matches;
  if (asked === 'low' || (asked !== 'high' && SOFTWARE.test(name))) {
    return { probe: 128, shadows: false, mirror: false, bloom: false, ratio: 1, fixed: true };
  }
  return {
    probe: small ? 256 : 512, shadows: true, mirror: true, bloom: true,
    // Shut lines are finer than a pixel on ordinary screens, so draw those a little larger.
    ratio: small ? Math.min(devicePixelRatio, 1.6) : Math.min(Math.max(devicePixelRatio, 1.5), 2), fixed: asked === 'high'
  };
}

function xrayMaterial() {
  return new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, side: THREE.DoubleSide, toneMapped: false,
    blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor,
    uniforms: { level: { value: 1 }, tint: { value: new THREE.Color('#7db4ff') } },
    vertexShader: `
      varying vec3 facing, ray;
      void main() {
        vec4 seen = modelViewMatrix * vec4(position, 1.);
        facing = normalMatrix * normal; ray = -seen.xyz;
        gl_Position = projectionMatrix * seen;
      }`,
    fragmentShader: `
      uniform float level; uniform vec3 tint; varying vec3 facing, ray;
      void main() {
        float rim = 1. - abs(dot(normalize(facing), normalize(ray)));
        gl_FragColor = vec4(tint * (.006 + .20 * pow(rim, 2.8)) * level, 1.);
      }`
  });
}

export async function createShowroom(canvas, study, hooks, signal) {
  const draco = new DRACOLoader().setWorkerLimit(4);
  const reader = new GLTFLoader().setDRACOLoader(draco);
  const [gltf, shadow, flow] = await Promise.all([
    reader.loadAsync(study.model, event => hooks.progress(event.total ? event.loaded / event.total : 0)),
    new THREE.TextureLoader().loadAsync(study.shadow),
    fetch(study.airflow, { signal }).then(response => response.json())
  ]).finally(() => draco.dispose());
  if (signal.aborted) return;

  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance', outputBufferType: THREE.HalfFloatType });
  const quality = measure(renderer.getContext());
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = .92;
  renderer.setPixelRatio(quality.ratio);
  renderer.shadowMap.enabled = quality.shadows;
  renderer.shadowMap.type = THREE.PCFShadowMap;
  renderer.shadowMap.autoUpdate = false;
  renderer.shadowMap.needsUpdate = true;

  const scene = new THREE.Scene();
  const root = gltf.scene;
  scene.add(root);
  const studio = createStudio(renderer, scene, shadow, quality);
  const finishes = createFinishes(root, renderer);
  const joints = createJoints(root);
  const mirrors = createMirrors(renderer, scene, root);
  const airflow = createAirflow(flow);
  scene.add(airflow.mesh);
  const bloom = new UnrealBloomPass(new THREE.Vector2(256, 256), .5, .55, 0);
  // Take only what the lamps marked, whatever its colour or brightness.
  bloom.materialHighPassFilter.fragmentShader = `
    uniform sampler2D tDiffuse; varying vec2 vUv;
    void main() {
      vec4 seen = texture2D(tDiffuse, vUv);
      gl_FragColor = vec4(min(seen.rgb, vec3(9.)) * clamp(seen.a - 1., 0., 1.), 1.);
    }`;
  if (quality.bloom) renderer.setEffects([bloom]);

  const ghost = xrayMaterial(), casing = xrayMaterial();
  const shell = [], casings = [];
  const motor = createEngine(joints);
  const stats = { triangles: 0, meshes: 0, materials: finishes.materials.size, joints: 0 };
  root.traverse(mesh => {
    if (!mesh.isMesh || mesh.isInstancedMesh) return;
    let owner = mesh.parent;
    while (owner && !owner.userData.id) owner = owner.parent;
    const id = owner?.userData.id ?? '';
    const glass = mesh.material.name.startsWith('Glass');
    mesh.castShadow = !glass && !id.startsWith('Needle');
    // Lacquer shows reflections, not cast shadows. The baked cavities do the rest.
    mesh.receiveShadow = !glass && !mesh.material.name.startsWith('Paint');
    // Only the outside shows up in the floor.
    if (!INTERIOR.test(id) && !CASING.test(id) && !RUNNING.test(id)) mesh.layers.enable(1);
    if (SHELL.test(id)) shell.push({ mesh, material: mesh.material });
    if (CASING.test(id)) casings.push({ mesh, material: mesh.material });
    stats.triangles += (mesh.geometry.index?.count ?? mesh.geometry.attributes.position.count) / 3;
    stats.meshes += 1;
  });
  stats.joints = joints.ids.filter(id => ['hinge', 'slide', 'spin'].includes(joints.get(id).kind)).length;

  // Turning spokes smear into a disc once the wheels are quick.
  const smear = new THREE.MeshStandardMaterial({ color: '#8c9196', metalness: 1, roughness: .34, transparent: true, opacity: 0, depthWrite: false });
  const discs = ['FL', 'FR', 'RL', 'RR'].map(corner => {
    const front = corner[0] === 'F';
    const disc = new THREE.Mesh(new THREE.RingGeometry(.092, front ? .213 : .231, 72, 1).rotateY(Math.PI / 2), smear);
    const side = corner[1] === 'L' ? 1 : -1;
    disc.position.x = side * (front ? .1095 : .1545);
    if (side < 0) disc.rotation.y = Math.PI;
    disc.visible = false;
    disc.layers.enable(1);
    joints.get('Wheel.' + corner).node.add(disc);
    return disc;
  });

  const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const view = createCamera(canvas, invalidate, hooks.fade);
  const { camera } = view;
  const picker = createPicker(renderer, root, ACTIONS);
  let mode = MODES.Parked;
  let active = true, frame = 0, last = 0, dirty = true, reveal = calm ? 1 : 0;
  let voice = null, loud = true;
  const engine = { on: false, clock: 0, rpm: 0, load: 0, throttle: false };
  const ride = { front: 125, rear: 125, roll: 0 };
  const motion = { speed: 0, turn: 0, air: 0, airWanted: false, wash: 0, steer: 0, steerTo: 0 };
  const lamps = { head: false, hazard: false, time: 0 };
  const apart = { now: 0, to: 0 };
  const rays = { now: 0, asked: 0 };
  const cut = { now: 0, to: 0 };
  const inner = ['Internals', 'Valve gear.L', 'Valve gear.R', ...joints.ids.filter(id => /^(Cam (intake|exhaust)|Intake valve|Exhaust valve)/.test(id))].map(id => joints.get(id).node);
  const buried = BURIED.map(id => joints.get(id).node);
  const aside = joints.ids.filter(id => ASIDE.test(id)).map(id => joints.get(id).node);
  let bared = null;
  let nudges = 0, slow = 0, told = '';

  function invalidate() {
    dirty = true;
    if (!frame && active) frame = requestAnimationFrame(tick);
  }
  const ease = (from, to, dt, rate) => Math.abs(to - from) < 1e-4 ? to : from + (to - from) * (1 - Math.exp(-dt * rate));

  function setLamps() {
    const lit = lamps.head;
    finishes.lamp('Light | Head', lit ? 1 : 0);
    finishes.lamp('Light | Day', lit || engine.on ? 1 : 0);
    finishes.lamp('Light | Tail', lit ? 1 : 0);
    finishes.lamp('Light | Brake', mode.brake ? 1 : lit ? .10 : 0);
    for (const name of ['Dial | Mark', 'Dial | Needle', 'Dial | Screen']) finishes.lamp(name, engine.on ? 1 : lit ? .45 : 0);
  }

  function wing({ lift, tilt, spoiler }, seconds = 1.1) {
    // Rise before pitching up, and lie flat again before sinking home.
    const rising = lift * .262 >= joints.get('WingLift').value;
    const quick = tilt === 55 ? .4 : seconds * .7;
    joints.move('WingLift', lift, seconds, rising ? 0 : quick * .8);
    joints.moveTo('WingTilt', tilt, quick, rising && tilt !== 55 ? seconds * .45 : 0);
    joints.moveTo('Spoiler', spoiler, seconds, rising ? .15 : 0);
  }

  function gauges() {
    const { rpm, load, clock, on } = engine;
    // All needles sweep once to their stops and back when the ignition comes on.
    const sweep = on && clock < 1.7 ? Math.sin(Math.min(1, clock / 1.7) * Math.PI) : 0;
    const reading = share => 270 * THREE.MathUtils.clamp(Math.max(sweep, share), 0, 1);
    joints.set('Needle.Tach', reading(rpm / 8000));
    joints.set('Needle.Power', reading(load * Math.min(1, rpm / 6000)));
    joints.set('Needle.Speed', reading(motion.speed / 420));
    joints.set('Needle.Fuel', reading(on ? .78 : 0));
  }

  function run(dt) {
    let alive = false;
    if (engine.on || engine.rpm > 0) {
      engine.clock += dt;
      const pull = engine.throttle ? 1 : motion.speed > 1 && !mode.brake ? .55 : 0;
      const cruise = 2100 + motion.speed * 9.4;
      let goal = engine.throttle ? 6350 : motion.speed > 2 ? cruise : 850;
      if (engine.on && engine.clock < .55) goal = 260;                       // Starter motor.
      else if (engine.on && engine.clock < 1.05) goal = 1650;                // Catches and flares.
      if (!engine.on) goal = 0;
      engine.load = ease(engine.load, engine.on ? pull : 0, dt, 6);
      engine.rpm = ease(engine.rpm, goal, dt, goal > engine.rpm ? 3.4 : 2.6);
      if (engine.rpm > 6280 && engine.throttle) engine.rpm -= 170 * Math.random();
      if (!engine.on && engine.rpm < 40) engine.rpm = 0;
      voice?.follow(Math.max(180, engine.rpm + (engine.on ? 14 * Math.sin(engine.clock * 9) : 0)), engine.load);
      if (!engine.rpm) voice?.hush();
      gauges();
      alive = true;
    }
    if (motion.speed !== mode.speed) {
      motion.speed = ease(motion.speed, mode.speed, dt, mode.brake ? .9 : 1.15);
      if (Math.abs(motion.speed - mode.speed) < .5) motion.speed = mode.speed;
      gauges();
      alive = true;
    }
    if (motion.speed > 0) {
      // Real wheel speed would strobe, so the disc carries the impression instead.
      motion.turn = (motion.turn + dt * Math.min(motion.speed / 1.22, 23) * 57.3) % 360;
      for (const corner of ['FL', 'FR', 'RL', 'RR']) joints.set('Wheel.' + corner, motion.turn);
      alive = true;
    }
    smear.opacity = .74 * THREE.MathUtils.smoothstep(motion.speed, 25, 130);
    for (const disc of discs) disc.visible = smear.opacity > .01;
    studio.uniforms.rush.value = THREE.MathUtils.smoothstep(motion.speed, 20, 260);
    if (motion.speed > 0) studio.uniforms.time.value += dt * motion.speed / 400;

    const front = ease(ride.front, mode.front, dt, 2.6), rear = ease(ride.rear, mode.rear, dt, 2.6);
    const roll = ease(ride.roll, engine.throttle ? .0034 : 0, dt, 7);
    if (front !== ride.front || rear !== ride.rear || roll !== ride.roll) {
      Object.assign(ride, { front, rear, roll });
      joints.stance((front - 125) / 1000, (rear - 125) / 1000);
      joints.get('Body').node.rotation.z = roll;
      alive = true;
    }
    const air = ease(motion.air, motion.airWanted || motion.speed > 30 ? 1 : 0, dt, 2);
    motion.wash = ease(motion.wash, mode.brake ? 1 : 0, dt, 3);
    airflow.mesh.visible = air > .01 && !view.inside;
    if (air !== motion.air || airflow.mesh.visible) {
      motion.air = air;
      airflow.uniforms.level.value = air * (studio.mood === 'Gallery' ? .35 : .62);
      airflow.uniforms.brake.value = motion.wash;
      airflow.uniforms.time.value += dt * (.5 + motion.speed / 260);
      alive = true;
    }
    const steer = ease(motion.steer, motion.steerTo, dt, 5);
    if (steer !== motion.steer) {
      motion.steer = steer;
      joints.set('Hub.FL', steer * 24);
      joints.set('Hub.FR', steer * 24);
      joints.set('Steering', -steer * 200);
      alive = shadows();
    }
    if (lamps.hazard) {
      lamps.time += dt;
      finishes.lamp('Light | Turn', lamps.time % .74 < .37 ? 1 : 0);
      alive = true;
    }
    const spread = ease(apart.now, apart.to, dt, 4);
    if (spread !== apart.now) {
      apart.now = spread;
      joints.explode(spread);
      studio.uniforms.lift.value = Math.min(.75, spread);
      alive = shadows();
    }
    if (fade(rays, Math.max(rays.asked, cut.to), shell, dt)) alive = true;
    if (fade(cut, cut.to, casings, dt)) alive = true;
    ghost.uniforms.level.value = rays.now * (1 - .86 * cut.now);
    casing.uniforms.level.value = .36 * cut.now;
    bare();
    if (cut.now > .02 || (apart.now > .02 && engine.rpm > 0)) {
      // Those who asked for less motion see it stand still until they start the engine.
      if (motor.advance(dt, engine.rpm, cut.now > .02, !calm)) alive = true;
    } else motor.rest();
    return alive;
  }

  // Dissolve a group of parts into outlines, or bring it back.
  function fade(state, to, parts, dt) {
    const next = ease(state.now, to, dt, 5);
    if (next === state.now) return false;
    const was = state.now > .02, is = next > .02;
    state.now = next;
    const glass = parts === shell ? ghost : casing;
    if (was !== is) {
      for (const part of parts) part.mesh.material = is ? glass : part.material;
      shadows();
    }
    return true;
  }

  // Draw the works only when there is a way to see them.
  function bare() {
    const running = cut.now > .02 || apart.now > .02;
    const open = running || rays.now > .02 || joints.get('Deck').value > 0;
    const state = cut.now > .02 ? 3 : running ? 2 : open ? 1 : 0;
    if (state === bared) return;
    bared = state;
    for (const node of inner) node.visible = running;
    for (const node of buried) node.visible = open;
    for (const node of aside) node.visible = state < 3;
    for (const { mesh, material } of shell) mesh.visible = state < 3 || OUTLINED.shell.test(material.name);
    for (const { mesh, material } of casings) mesh.visible = state < 3 || OUTLINED.casing.test(material.name);
    shadows();
  }

  function shadows() {
    renderer.shadowMap.needsUpdate = quality.shadows;
    return true;
  }

  function report() {
    const now = [Math.round(motion.speed), Math.round(ride.front), Math.round(ride.rear), Math.round(joints.get('WingTilt').value), Math.round(engine.rpm / 50) * 50];
    const text = now.join();
    if (text === told) return;
    told = text;
    hooks.readout({ speed: now[0], front: now[1], rear: now[2], wing: now[3], rpm: now[4] });
  }

  // Trade sharpness for smooth motion. Below thirty frames a second the floor goes, then the glow.
  function relax(dt) {
    slow = slow * .92 + dt * .08;
    if (quality.fixed || slow < (quality.ratio > 1 ? .0215 : .034) || ++nudges < 30) return;
    nudges = 0;
    slow = .016;
    if (quality.ratio > 1.3) quality.ratio = 1.25;
    else if (quality.ratio > 1) quality.ratio = 1;
    else if (quality.mirror) quality.mirror = false;
    else if (quality.bloom) { quality.bloom = false; renderer.setEffects([]); }
    else quality.fixed = true;
    resize();
  }

  function tick(time) {
    if (!active) return;
    // `frame` stays set while drawing, so requests made on the way only mark the picture dirty.
    // Slow frames still keep real time. Only a long pause is cut short.
    const dt = last ? Math.min((time - last) / 1000, .25) : .016;
    let alive = view.advance(dt);
    if (joints.advance(dt)) alive = shadows();
    alive = finishes.advance(dt) || alive;
    alive = run(dt) || alive;
    studio.uniforms.beams.value = lamps.head ? Math.min(1, studio.uniforms.beams.value + dt * 4) : Math.max(0, studio.uniforms.beams.value - dt * 4);
    if (reveal < 1) {
      reveal = Math.min(1, reveal + dt / 2.6);
      alive = true;
    }
    if (alive || dirty) {
      dirty = false;
      draw();
      report();
      if (alive && last && !document.hidden) relax((time - last) / 1000);
    }
    last = alive ? time : 0;
    frame = alive || dirty ? requestAnimationFrame(tick) : 0;
  }

  function draw() {
    // Loose parts carry shade from the places they came out of, so an opened-up car gets more light.
    const base = (view.inside ? 1.15 : 1) * (1 + .6 * apart.now);
    scene.environmentIntensity = base * THREE.MathUtils.smootherstep(reveal, 0, 1);
    // Outside the floor reflects the car. In the driver's seat the mirrors do the work.
    studio.polish(!view.inside && quality.mirror);
    if (!view.inside || !quality.mirror) mirrors.rest();
    if (quality.mirror) (view.inside ? mirrors.update(camera) : studio.reflect(camera));
    renderer.render(scene, camera);
  }

  function resize() {
    const { clientWidth: width, clientHeight: height } = canvas;
    if (!width || !height) return;
    // Seven megapixels is plenty, whatever the size of the wall it hangs on.
    const ratio = Math.min(quality.ratio, Math.sqrt(7e6 / (width * height)));
    renderer.setPixelRatio(ratio);
    renderer.setSize(width, height, false);
    studio.resize(width * ratio, height * ratio);
    view.resize(width / height);
    invalidate();
  }

  // Pointer: a short press works a part, a drag turns the camera.
  let press = null, hovering = 0;
  const spot = event => {
    const box = canvas.getBoundingClientRect();
    return [event.clientX - box.left, event.clientY - box.top, box.width, box.height];
  };
  function down(event) {
    view.release();
    press = { x: event.clientX, y: event.clientY, time: event.timeStamp };
    hooks.hover('');
  }
  async function up(event) {
    if (!press || Math.hypot(event.clientX - press.x, event.clientY - press.y) > 6 || event.timeStamp - press.time > 600) { press = null; return; }
    press = null;
    const action = await picker.at(camera, ...spot(event));
    if (action && active) hooks.pick(action);
  }
  async function hover(event) {
    if (event.pointerType !== 'mouse' || event.buttons || event.timeStamp - hovering < 90 || view.moving) return;
    hovering = event.timeStamp;
    const [x, y, width, height] = spot(event);
    const action = await picker.at(camera, x, y, width, height);
    if (action === undefined || !active || press) return;
    canvas.style.cursor = action ? 'pointer' : 'grab';
    hooks.hover(action, x, y);
  }
  const leave = () => hooks.hover('');
  const wheel = event => {
    view.release();
    if (view.zoom(event.deltaY)) event.preventDefault();
  };
  canvas.addEventListener('pointerdown', down);
  canvas.addEventListener('pointerup', up);
  canvas.addEventListener('pointermove', hover);
  canvas.addEventListener('pointerleave', leave);
  canvas.addEventListener('wheel', wheel, { passive: false });
  const observer = new ResizeObserver(resize);

  studio.set('Studio');
  finishes.livery(LIVERIES[0]);
  setLamps();
  gauges();
  view.resize(Math.max(1, canvas.clientWidth) / Math.max(1, canvas.clientHeight));
  view.cut('Car');
  if (!calm && !quality.fixed) view.arrive(3.4);
  observer.observe(canvas);
  bare();
  resize();
  // Compile everything before the poster lifts, so the first move is smooth.
  await renderer.compileAsync(scene, camera);
  if (signal.aborted) return;
  draw();
  last = 0;
  invalidate();

  const api = {
    stats,
    panel(key, wanted) {
      const { joint, seconds } = PANELS[key];
      joints.move(joint, wanted ? 1 : 0, seconds);
      invalidate();
    },
    wing(raised) {
      wing(raised ? MODES.Handling : MODES.Parked);
      invalidate();
    },
    drive(name) {
      mode = MODES[name];
      wing(mode, 1.0);
      setLamps();
      invalidate();
    },
    ignite(on) {
      if (on === engine.on) return;
      engine.on = on;
      engine.throttle = false;
      if (on) {
        engine.clock = 0;
        voice ??= createVoice();
        if (loud) voice.wake(.55);
      }
      joints.moveTo('Start', .0022, .12);
      joints.moveTo('Start', 0, .2, .16);
      setLamps();
      invalidate();
    },
    throttle(on) { engine.throttle = on && engine.on; invalidate(); },
    sound(on) {
      loud = on;
      if (engine.on) on ? voice?.wake(.55) : voice?.hush();
    },
    lights(on) { lamps.head = on; setLamps(); invalidate(); },
    hazard(on) {
      lamps.hazard = on;
      lamps.time = 0;
      if (!on) finishes.lamp('Light | Turn', 0);
      invalidate();
    },
    steer(value) { motion.steerTo = value; invalidate(); },
    shift() {
      joints.moveTo('Shifter', 9, .16);
      joints.moveTo('Shifter', 0, .28, .2);
      invalidate();
    },
    spinWheel() {
      for (const corner of ['FL', 'FR', 'RL', 'RR']) {
        const { value } = joints.get('Wheel.' + corner);
        joints.set('Wheel.' + corner, value % 360);
        joints.moveTo('Wheel.' + corner, value % 360 + 720, 2.4);
      }
      invalidate();
    },
    explode(value) { apart.to = value; invalidate(); },
    xray(on) { rays.asked = on ? 1 : 0; invalidate(); },
    cutaway(on) { cut.to = on ? 1 : 0; invalidate(); },
    air(on) { motion.airWanted = on; invalidate(); },
    mood(name) { studio.set(name); invalidate(); },
    livery(look) { finishes.livery(look); invalidate(); },
    view(name) { view.go(name, calm ? .01 : 1.7); },
    room(scale, rise) { view.give(scale, rise); },
    spin(on) { view.spin(on); },
    dispose() {
      active = false;
      cancelAnimationFrame(frame);
      observer.disconnect();
      canvas.removeEventListener('pointerdown', down);
      canvas.removeEventListener('pointerup', up);
      canvas.removeEventListener('pointermove', hover);
      canvas.removeEventListener('pointerleave', leave);
      canvas.removeEventListener('wheel', wheel);
      view.dispose();
      picker.dispose();
      mirrors.dispose();
      airflow.dispose();
      studio.dispose();
      voice?.dispose();
      for (const part of [...shell, ...casings]) part.mesh.material = part.material;
      motor.dispose();
      finishes.dispose();
      ghost.dispose();
      casing.dispose();
      smear.dispose();
      root.traverse(mesh => mesh.geometry?.dispose());
      bloom.dispose();
      renderer.dispose();
    }
  };
  return api;
}
