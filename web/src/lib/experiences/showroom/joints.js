import { MathUtils, Quaternion, Vector3 } from 'three';

const turn = new Quaternion();
const here = new Vector3(), there = new Vector3();
const WHEELBASE = 2.71;

// Every moving node carries its axis and travel in the GLB, in glTF axes.
// Hinges are in degrees and slides in metres. Two `aim` nodes are the ends of one strut:
// each keeps pointing at the other, so the rod runs in and out of its cylinder.
export function createJoints(root) {
  const joints = new Map();
  const moves = new Map();
  root.traverse(node => {
    const { id, kind, axis, travel, explode, label, target } = node.userData;
    if (!id || node.isMesh) return;
    joints.set(id, {
      id, node, kind, label, target, travel: travel ?? [0, 0], value: 0, apart: 0,
      axis: axis ? new Vector3(...axis) : null,
      explode: explode ? new Vector3(...explode) : null,
      home: node.position.clone(), rest: node.quaternion.clone()
    });
  });

  const struts = [...joints.values()].filter(({ kind }) => kind === 'aim');
  function follow() {
    for (const { node } of struts) node.parent.updateWorldMatrix(true, false);
    for (const { node, axis, rest, target } of struts) {
      const other = joints.get(target).node;
      node.parent.worldToLocal(there.copy(other.position).applyMatrix4(other.parent.matrixWorld));
      node.quaternion.copy(turn.setFromUnitVectors(axis, here.copy(there).sub(node.position).normalize())).multiply(rest);
    }
  }

  function place(joint) {
    const { node, kind, axis, value, home, rest } = joint;
    node.position.copy(home);
    if (joint.explode && joint.apart) node.position.addScaledVector(joint.explode, joint.apart);
    if (kind === 'slide') node.position.addScaledVector(axis, value);
    else if (kind === 'hinge' || kind === 'spin') {
      node.quaternion.copy(rest).multiply(turn.setFromAxisAngle(axis, MathUtils.degToRad(value)));
    }
  }

  function set(id, value) {
    const joint = joints.get(id);
    if (!joint || joint.value === value) return;
    joint.value = value;
    place(joint);
  }

  return {
    get: id => joints.get(id),
    ids: [...joints.keys()],
    set,
    // Share of full travel, eased over a time that suits the part.
    move(id, share, seconds, delay = 0) {
      const joint = joints.get(id);
      if (!joint) return;
      const to = MathUtils.lerp(joint.travel[0] < 0 ? 0 : joint.travel[0], joint.travel[1], share);
      this.moveTo(id, to, seconds, delay);
    },
    moveTo(id, to, seconds, delay = 0) {
      const joint = joints.get(id);
      if (!joint) return;
      const span = Math.abs(joint.travel[1] - joint.travel[0]) || 1;
      const far = Math.min(1, Math.abs(to - joint.value) / span);
      if (far < 1e-5) moves.delete(id);
      else moves.set(id, { from: joint.value, to, time: -delay, seconds: Math.max(.12, seconds * Math.sqrt(far)) });
    },
    explode(amount) {
      for (const joint of joints.values()) {
        if (!joint.explode) continue;
        joint.apart = amount;
        place(joint);
      }
      follow();
    },
    // Ground clearance is adjusted per axle, so the body also changes its rake.
    stance(front, rear) {
      const body = joints.get('Body');
      if (!body) return;
      body.node.position.copy(body.home);
      body.node.position.y += (front + rear) / 2;
      body.node.rotation.x = Math.atan2(rear - front, WHEELBASE);
    },
    advance(dt) {
      const stirring = moves.size > 0;
      for (const [id, move] of moves) {
        move.time += dt;
        if (move.time < 0) continue;
        const t = MathUtils.smootherstep(move.time / move.seconds, 0, 1);
        set(id, t >= 1 ? move.to : MathUtils.lerp(move.from, move.to, t));
        if (t >= 1) moves.delete(id);
      }
      if (stirring) follow();
      return moves.size > 0;
    },
    get busy() { return moves.size > 0; }
  };
}
