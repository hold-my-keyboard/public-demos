import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { PANELS } from '../src/lib/experiences/showroom/menu.js';

const demo = new URL('../../demos/veyron/', import.meta.url);
const file = readFileSync(new URL('assets/veyron.glb', demo));
const study = JSON.parse(readFileSync(new URL('content/study.json', demo)));
const gltf = JSON.parse(file.toString('utf8', 20, 20 + file.readUInt32LE(12)));
const joints = new Map(gltf.nodes.filter(node => node.extras?.kind).map(node => [node.extras.id, node]));
const parentOf = new Map(gltf.nodes.flatMap((node, k) => (node.children ?? []).map(child => [child, k])));

function meshesUnder(node) {
  return (node.children ?? []).flatMap(k => [...(gltf.nodes[k].mesh === undefined ? [] : [gltf.nodes[k]]), ...meshesUnder(gltf.nodes[k])]);
}

// Position of a point in the car, following the parents of the node it belongs to.
function place(index, point) {
  for (let k = index; k !== undefined; k = parentOf.get(k)) {
    const { translation: t = [0, 0, 0], rotation: [x, y, z, w] = [0, 0, 0, 1], scale: s = [1, 1, 1] } = gltf.nodes[k];
    const [a, b, c] = point.map((value, i) => value * s[i]);
    const u = 2 * (y * c - z * b), v = 2 * (z * a - x * c), n = 2 * (x * b - y * a);
    point = [a + w * u + y * n - z * v + t[0], b + w * v + z * u - x * n + t[1], c + w * n + x * v - y * u + t[2]];
  }
  return point;
}

test('the file is a compressed GLB of the size the page promises', () => {
  assert.equal(file.toString('ascii', 0, 4), 'glTF');
  assert.equal(file.readUInt32LE(8), file.length);
  assert.ok(gltf.extensionsRequired.includes('KHR_draco_mesh_compression'));
  assert.equal(study.experience.size, (file.length / 1e6).toFixed(1) + ' MB');
  const copy = study.steps.flat().join(' ').match(/([\d.]+) MB/);
  assert.equal(copy[1] + ' MB', study.experience.size);
});

test('every control has a joint with a sound axis, travel and something to move', () => {
  const needed = [...Object.values(PANELS).map(({ joint }) => joint), 'WingLift', 'WingTilt', 'Spoiler', 'Steering', 'Shifter', 'Start',
    'Hazard', ...['Tach', 'Power', 'Speed', 'Fuel'].map(name => 'Needle.' + name),
    ...['FL', 'FR', 'RL', 'RR'].flatMap(corner => ['Hub.' + corner, 'Wheel.' + corner])];
  for (const id of needed) {
    const joint = joints.get(id);
    assert.ok(joint, id + ' is missing');
    const { axis, travel, kind } = joint.extras;
    assert.ok(Math.abs(Math.hypot(...axis) - 1) < 1e-3, id + ' has a stretched axis');
    if (kind !== 'fixed') assert.ok(travel[1] > travel[0], id + ' cannot move');
    assert.ok(meshesUnder(joint).length, id + ' moves nothing');
  }
});

test('left and right mirror each other', () => {
  for (const [id, joint] of joints) {
    if (!/\.(L|FL|RL)$/.test(id)) continue;
    const twin = joints.get(id.replace(/L$/, 'R'));
    assert.ok(twin, id + ' has no counterpart');
    assert.deepEqual(twin.extras.travel, joint.extras.travel);
    const [x, y, z] = joint.translation ?? [0, 0, 0], [p, q, r] = twin.translation ?? [0, 0, 0];
    assert.ok(Math.hypot(x + p, y - q, z - r) < 1e-4, id + ' and its counterpart are out of line');
  }
});

test('the body measures 4462 by 1998 by 1204 mm and stands on its tyres', () => {
  const low = [Infinity, Infinity, Infinity], high = low.map(value => -value);
  gltf.nodes.forEach((node, index) => {
    if (node.mesh === undefined) return;
    // Steering, needles and tilted trim rotate their boxes, so only upright nodes count.
    for (let k = index; k !== undefined; k = parentOf.get(k)) if (gltf.nodes[k].rotation) return;
    for (const { attributes } of gltf.meshes[node.mesh].primitives) {
      const { min, max } = gltf.accessors[attributes.POSITION];
      for (const corner of [min, max]) place(index, corner).forEach((value, axis) => {
        low[axis] = Math.min(low[axis], value);
        high[axis] = Math.max(high[axis], value);
      });
    }
  });
  const [width, height, length] = high.map((value, axis) => value - low[axis]);
  assert.ok(Math.abs(length - 4.462) < .012, `length ${length}`);
  assert.ok(Math.abs(width - 1.998) < .012, `width ${width}`);
  assert.ok(Math.abs(height - 1.204) < .012, `height ${height}`);
  assert.ok(Math.abs(low[1]) < .004, `lowest point ${low[1]}`);
});

test('every surface carries its baked shading', () => {
  for (const mesh of gltf.meshes) for (const { attributes, material } of mesh.primitives) {
    assert.ok(attributes.NORMAL !== undefined && attributes.COLOR_0 !== undefined, mesh.name + ' has no shading');
    assert.ok(gltf.materials[material].name, mesh.name + ' has no finish');
  }
});

test('the showreel opens the doors, lids, windows and wing', () => {
  const reel = gltf.animations.find(({ name }) => name === 'Showreel');
  const moved = new Set(reel.channels.map(({ target }) => gltf.nodes[target.node].extras?.id));
  for (const id of ['Door.L', 'Door.R', 'Window.L', 'Window.R', 'Bonnet', 'Deck', 'WingLift', 'WingTilt']) assert.ok(moved.has(id), id + ' stays shut');
});

test('both ends of every strut point at each other', () => {
  const ends = [...joints].filter(([, { extras }]) => extras.kind === 'aim');
  assert.equal(ends.length, 4);
  for (const [id, { extras }] of ends) {
    const other = joints.get(extras.target)?.extras;
    assert.equal(other?.target, id, id + ' has no other end');
    extras.axis.forEach((value, k) => assert.ok(Math.abs(value + other.axis[k]) < 1e-3, id + ' looks past its other end'));
  }
});
