import { MathUtils, PerspectiveCamera, Spherical, Vector3 } from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';

// Metres from the middle of the car: x to its left, y up, z towards the nose.
export const VIEWS = {
  Car: { eye: [-3.64, 1.10, 5.20], aim: [.04, .46, .12], fov: 27 },
  Side: { eye: [-8.2, .92, .02], aim: [0, .53, 0], fov: 27 },
  Rear: { eye: [-3.62, 1.36, -5.08], aim: [.02, .48, -.25], fov: 27 },
  Engine: { eye: [-.62, 2.42, -3.25], aim: [0, .90, -.92], fov: 28 },
  Wheel: { eye: [-3.05, .62, 2.35], aim: [-.93, .37, 1.33], fov: 27 },
  Cockpit: { eye: [.388, .995, -.045], aim: [.27, .772, .78], fov: 62, inside: true },
  Luggage: { eye: [-1.75, 1.92, 4.85], aim: [.02, .72, 1.35], fov: 28 },
  W16: { eye: [1.62, 1.30, -2.55], aim: [.02, .49, -.86], fov: 27 }
};
const FRAME = 1.62;       // Aspect ratio the outside views were composed for.
const LOOK = .02;         // Inside, the camera circles a point this close, which reads as turning the head.

export function createCamera(canvas, invalidate, onfade) {
  const camera = new PerspectiveCamera(27, 1.6, .03, 90);
  const controls = new OrbitControls(camera, canvas);
  controls.enableDamping = true;
  controls.dampingFactor = .075;
  controls.zoomSpeed = .7;
  controls.panSpeed = .6;
  controls.autoRotateSpeed = .55;
  controls.addEventListener('change', invalidate);
  let current = 'Car', travel = null, pending = null, spin = false, inside = false;
  // Extra distance and height for a car that stands open or in pieces.
  let room = { scale: 1, rise: 0 }, wanted = room;
  const a = new Spherical(), b = new Spherical(), eye = new Vector3(), aim = new Vector3();

  function compose(name) {
    const view = VIEWS[name];
    const to = { aim: new Vector3(...view.aim), eye: new Vector3(...view.eye), fov: view.fov };
    if (view.inside) {
      to.fov = MathUtils.clamp(view.fov * Math.sqrt(FRAME / camera.aspect), 50, 88);
    } else {
      // Step back on narrow screens so the whole subject still fits.
      to.eye.sub(to.aim).multiplyScalar(wanted.scale * Math.max(1, FRAME / camera.aspect));
      to.aim.y += wanted.rise;
      to.eye.add(to.aim);
    }
    return to;
  }

  function limits() {
    controls.enableZoom = !inside;
    controls.enablePan = !inside;
    controls.rotateSpeed = inside ? -.28 : .62;
    controls.minDistance = inside ? 0 : .75;
    controls.maxDistance = inside ? 1 : 15;
    controls.minPolarAngle = inside ? .55 : .06;
    controls.maxPolarAngle = inside ? 2.5 : Math.PI / 2 - .012;
    controls.autoRotate = spin && !inside;
    camera.near = inside ? .02 : .06;
    camera.updateProjectionMatrix();
  }

  function settle({ eye: at, aim: to, fov }) {
    camera.fov = fov;
    if (inside) {
      camera.position.copy(at);
      controls.target.copy(to).sub(at).setLength(LOOK).add(at);
    } else {
      camera.position.copy(at);
      controls.target.copy(to);
    }
    limits();
    controls.update();
  }

  return {
    camera, controls,
    get inside() { return inside; },
    get view() { return current; },
    get moving() { return Boolean(travel || pending); },
    cut(name) {
      current = name;
      inside = Boolean(VIEWS[name].inside);
      travel = pending = null;
      settle(compose(name));
    },
    give(scale, rise) {
      wanted = { scale, rise };
      if (travel) travel.to = compose(current);
      invalidate();
    },
    go(name, seconds = 1.7) {
      if (!VIEWS[name]) return;
      current = name;
      const next = Boolean(VIEWS[name].inside);
      if (next || inside) {
        // Blink on the way through the bodywork instead of flying through it.
        travel = null;
        pending = { name, time: .22 };
        onfade(true);
      } else {
        travel = { from: { eye: camera.position.clone(), aim: controls.target.clone(), fov: camera.fov }, to: compose(name), time: 0, seconds };
        controls.enabled = false;
      }
      invalidate();
    },
    // Opening shot: low beside the grille, then back to the full car.
    arrive(seconds) {
      const to = compose('Car');
      const from = { eye: new Vector3(-.78, .47, 3.75), aim: new Vector3(-.12, .43, 2.1), fov: 34 };
      travel = { from, to, time: 0, seconds };
      controls.enabled = false;
      this.follow(0);
    },
    follow(share) {
      const { from, to } = travel;
      const t = MathUtils.smootherstep(share, 0, 1);
      aim.lerpVectors(from.aim, to.aim, t);
      a.setFromVector3(eye.copy(from.eye).sub(from.aim));
      b.setFromVector3(eye.copy(to.eye).sub(to.aim));
      let swing = b.theta - a.theta;
      if (swing > Math.PI) swing -= 2 * Math.PI;
      if (swing < -Math.PI) swing += 2 * Math.PI;
      // Swing around the car and pull out a little on long moves, never through it.
      const out = 1 + .16 * Math.sin(Math.PI * t) * Math.min(1, Math.abs(swing) / 1.6);
      const orbit = new Spherical(MathUtils.lerp(a.radius, b.radius, t) * out, MathUtils.lerp(a.phi, b.phi, t), a.theta + swing * t);
      camera.position.setFromSpherical(orbit).add(aim);
      controls.target.copy(aim);
      camera.fov = MathUtils.lerp(from.fov, to.fov, t);
      camera.updateProjectionMatrix();
      camera.lookAt(aim);
    },
    // Someone took hold of the camera, so stop steering it for them.
    release() {
      if (!travel) return;
      room = wanted;
      travel = null;
      controls.enabled = true;
      limits();
    },
    spin(value) {
      spin = value;
      limits();
      invalidate();
    },
    zoom(step) {
      if (!inside) return false;
      camera.fov = MathUtils.clamp(camera.fov * (1 + step * .0009), 26, 88);
      camera.updateProjectionMatrix();
      invalidate();
      return true;
    },
    resize(aspect) {
      camera.aspect = aspect;
      camera.updateProjectionMatrix();
    },
    advance(dt) {
      if (pending) {
        pending.time -= dt;
        if (pending.time > 0) return true;
        inside = Boolean(VIEWS[pending.name].inside);
        settle(compose(pending.name));
        room = wanted;
        pending = null;
        controls.enabled = true;
        onfade(false);
        return true;
      }
      if (travel) {
        travel.time += dt;
        const share = travel.time / travel.seconds;
        this.follow(Math.min(1, share));
        if (share >= 1) {
          travel = null;
          room = wanted;
          controls.enabled = true;
          inside = false;
          limits();
          controls.update();
        }
        return true;
      }
      let stepping = false;
      if (inside) room = wanted;
      else if (room !== wanted) {
        const near = Math.abs(room.scale - wanted.scale) + Math.abs(room.rise - wanted.rise) < .0004;
        const next = near ? wanted : {
          scale: MathUtils.damp(room.scale, wanted.scale, 5, dt), rise: MathUtils.damp(room.rise, wanted.rise, 5, dt)
        };
        eye.copy(camera.position).sub(controls.target).multiplyScalar(next.scale / room.scale);
        controls.target.y += next.rise - room.rise;
        camera.position.copy(controls.target).add(eye);
        room = next;
        stepping = !near;
      }
      const moved = controls.update(dt);
      return moved || stepping || (spin && !inside);
    },
    dispose() { controls.dispose(); }
  };
}
