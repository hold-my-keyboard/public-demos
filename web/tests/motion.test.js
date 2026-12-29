import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import test from 'node:test';

const file = readFileSync(new URL('../../demos/captain/assets/captain.glb', import.meta.url));
assert.equal(file.toString('ascii', 0, 4), 'glTF');
assert.equal(file.readUInt32LE(4), 2);
assert.equal(file.readUInt32LE(8), file.length);
const jsonEnd = 20 + file.readUInt32LE(12);
const gltf = JSON.parse(file.toString('utf8', 20, jsonEnd));
const binary = file.subarray(jsonEnd + 8);
assert.equal(binary.length, file.readUInt32LE(jsonEnd));

// Blender leaves animation samplers uncompressed even when meshes use Draco.
function samples(index, width) {
  const accessor = gltf.accessors[index];
  const view = gltf.bufferViews[accessor.bufferView];
  assert.equal(view.buffer, 0);
  assert.equal(accessor.componentType, 5126);
  assert.equal(accessor.type, width === 1 ? 'SCALAR' : `VEC${width}`);
  const offset = accessor.byteOffset ?? 0;
  const stride = view.byteStride ?? width * 4;
  assert.ok(offset + (accessor.count - 1) * stride + width * 4 <= view.byteLength);
  return Array.from({ length: accessor.count }, (_, i) => {
    const start = (view.byteOffset ?? 0) + offset + stride * i;
    return Array.from({ length: width }, (_, k) => binary.readFloatLE(start + 4 * k));
  });
}

function distance(a, b) {
  if (a.length === 3) return Math.hypot(...a.map((x, i) => x - b[i]));
  // q and -q describe the same orientation. Compare their shortest rotation.
  const dot = a.reduce((sum, x, i) => sum + x * b[i], 0);
  const cosine = Math.abs(dot) / (Math.hypot(...a) * Math.hypot(...b));
  return 2 * Math.acos(Math.min(1, cosine)) * 180 / Math.PI;
}

const movingJoints = {
  Attention: ['Shin.R', 'Shin.L'],
  Idle: ['Chest'],
  'Look around': ['Head'],
  Salute: ['UpperArm.R', 'Forearm.R'],
  Walk: ['Thigh.R', 'Thigh.L', 'Shin.R', 'Shin.L']
};

test('the captain ships every motion exactly once', () => {
  assert.deepEqual(gltf.animations.map(clip => clip.name).sort(), Object.keys(movingJoints).sort());
});

for (const clip of gltf.animations) {
  test(`${clip.name} has finite, continuous joint tracks and closes its loop`, () => {
    const targets = new Set();
    const moving = new Set();
    for (const { target, sampler } of clip.channels) {
      const { node, path } = target;
      const joint = gltf.nodes[node].name;
      const label = `${joint} ${path}`;
      assert.ok(gltf.skins.some(skin => skin.joints.includes(node)), label);
      assert.ok(['rotation', 'translation', 'scale'].includes(path), label);
      assert.ok(!targets.has(label), `duplicate track for ${label}`);
      targets.add(label);
      const { input, output, interpolation = 'LINEAR' } = clip.samplers[sampler];
      assert.ok(['LINEAR', 'STEP'].includes(interpolation), label);
      const times = samples(input, 1).flat();
      const values = samples(output, path === 'rotation' ? 4 : 3);
      assert.equal(times.length, values.length, label);
      assert.ok(times.length > 1 && times[0] === 0, label);
      for (const [i, value] of values.entries()) {
        const key = `${label} at key ${i}`;
        assert.ok(Number.isFinite(times[i]) && value.every(Number.isFinite), key);
        if (path === 'rotation') {
          assert.ok(Math.abs(Math.hypot(...value) - 1) < 1e-4, `non-unit quaternion for ${key}`);
          if (distance(values[0], value) > .1) moving.add(joint);
        }
        if (path === 'scale') assert.ok(value.every(x => Math.abs(x - 1) < 1e-4), key);
        if (!i) continue;
        assert.ok(times[i] > times[i - 1], `repeated or reversed time for ${key}`);
        // Limits per 30 fps sample in degrees and local centimetres.
        const limit = interpolation === 'STEP' ? .001 : path === 'rotation' ? 35 : 3;
        const step = distance(values[i - 1], value);
        assert.ok(step <= limit, `jump of ${step} for ${key}`);
      }
      assert.ok(distance(values[0], values.at(-1)) < .001, `open loop for ${label}`);
    }
    for (const joint of movingJoints[clip.name]) {
      assert.ok(moving.has(joint), `${joint} must move during ${clip.name}`);
    }
  });
}
