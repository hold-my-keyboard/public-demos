import * as THREE from 'three';

export const SLOWED = 24;         // How many times slower than life the cutaway runs.
const BY_HAND = 70;               // Degrees a second when somebody turns the engine over by hand.
const GLOW = 75;                  // Crank degrees a combustion stays visible.
const { degToRad, radToDeg } = THREE.MathUtils;

// Angle since a point in the 720 degree cycle.
const since = (angle, point) => (((angle - point) % 720) + 720) % 720;

// Pin height over the crank along the bore, and the lean of the rod. All lengths in metres.
export function slider(angle, { pin, offset }, { throw: arm, rod }) {
  const turn = degToRad(pin - angle);
  const aside = arm * Math.sin(turn) - offset;
  return { height: arm * Math.cos(turn) + Math.sqrt(rod * rod - aside * aside), lean: Math.asin(aside / rod) };
}

// Runs crank, rods, pistons, cams and valves from one angle. The facts travel with the GLB:
// every piston knows its firing point and every pair of valves when it stands fully open.
export function createEngine(joints) {
  const crank = joints.get('Crank').node.userData;
  const pistons = [], valves = [];
  for (const id of joints.ids) {
    const facts = joints.get(id).node.userData;
    if (facts.cylinder) pistons.push({ id, rod: 'Rod.' + facts.cylinder, ...facts, rest: slider(0, facts, crank) });
    if (facts.duration) valves.push({ id, peak: facts.peak, duration: facts.duration, lift: facts.travel[0] });
  }
  pistons.sort((a, b) => a.phase - b.phase);

  // One soft glow per cylinder, brightest as it fires.
  const block = joints.get('Internals').node;
  const material = new THREE.MeshBasicMaterial({ blending: THREE.AdditiveBlending, transparent: true, depthWrite: false, toneMapped: false });
  const glows = new THREE.InstancedMesh(new THREE.SphereGeometry(.04, 20, 14), material, pistons.length);
  const origin = block.getWorldPosition(new THREE.Vector3());
  const colour = new THREE.Color(), spot = new THREE.Matrix4();
  pistons.forEach(({ top }, k) => {
    glows.setMatrixAt(k, spot.makeTranslation(top[0] - origin.x, top[1] - origin.y, top[2] - origin.z));
    glows.setColorAt(k, colour.setScalar(0));
  });
  glows.frustumCulled = false;
  glows.visible = false;
  block.add(glows);
  let angle = 0, still = true;

  function pose() {
    joints.set('Crank', angle);
    joints.set('Damper', angle);
    for (const shaft of ['Cam intake.L', 'Cam intake.R', 'Cam exhaust.L', 'Cam exhaust.R']) joints.set(shaft, angle / 2);
    for (const piston of pistons) {
      const { height, lean } = slider(angle, piston, crank);
      joints.set(piston.id, height - piston.rest.height);
      joints.set(piston.rod, radToDeg(piston.rest.lean - lean));
    }
    for (const { id, peak, duration, lift } of valves) {
      const off = Math.min(since(angle, peak), since(peak, angle));
      joints.set(id, off < duration / 2 ? lift * Math.cos(Math.PI * off / duration) ** 2 : 0);
    }
  }

  return {
    order: pistons.map(({ cylinder }) => cylinder),
    get angle() { return angle; },
    // Crank speed in turns a minute as the car runs it. The eye gets a slowed version. Returns whether anything moved.
    advance(dt, rpm, firing, byHand = true) {
      const speed = rpm > 0 ? rpm * 6 / SLOWED : byHand ? BY_HAND : 0;
      const moved = speed > 0 || glows.visible || still;
      still = false;
      angle = (angle + dt * speed) % 720;
      pose();
      glows.visible = firing && rpm > 0;
      if (!glows.visible) return moved;
      pistons.forEach(({ phase }, k) => {
        const left = Math.max(0, 1 - since(angle, phase) / GLOW);
        glows.setColorAt(k, colour.setRGB(1.5 * left, .62 * left * left, .16 * left ** 3));
      });
      glows.instanceColor.needsUpdate = true;
      return moved;
    },
    rest() { glows.visible = false; },
    dispose() {
      glows.geometry.dispose();
      material.dispose();
      glows.dispose();
    }
  };
}
