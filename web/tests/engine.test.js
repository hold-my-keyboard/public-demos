import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { slider } from '../src/lib/experiences/showroom/engine.js';
import { FIRING } from '../src/lib/experiences/showroom/menu.js';

const file = readFileSync(new URL('../../demos/veyron/assets/veyron.glb', import.meta.url));
const gltf = JSON.parse(file.toString('utf8', 20, 20 + file.readUInt32LE(12)));
const facts = gltf.nodes.map(node => node.extras).filter(Boolean);
const crank = facts.find(({ id }) => id === 'Crank');
const pistons = facts.filter(({ cylinder }) => cylinder);
const valves = facts.filter(({ duration }) => duration);
const round = angle => ((angle % 360) + 360) % 360;

test('sixteen cylinders fire every 45 degrees in the published order', () => {
  assert.equal(pistons.length, 16);
  const order = [...pistons].sort((a, b) => a.phase - b.phase);
  assert.deepEqual(order.map(({ cylinder }) => cylinder), FIRING);
  order.forEach(({ phase }, k) => assert.equal(phase, k * 45));
});

test('each piston reaches the top of an 86 mm stroke when its cylinder fires', () => {
  assert.ok(Math.abs(crank.throw - .043) < 1e-9);
  for (const piston of pistons) {
    const heights = Array.from({ length: 1440 }, (_, k) => slider(k / 2, piston, crank).height);
    const top = Math.max(...heights), stroke = top - Math.min(...heights);
    assert.ok(Math.abs(stroke - .086) < .0006, `cylinder ${piston.cylinder} has a stroke of ${stroke}`);
    assert.ok(top - slider(piston.phase, piston, crank).height < 1e-6, `cylinder ${piston.cylinder} fires away from the top`);
  }
});

test('the two rods of every crankpin agree about where it is', () => {
  // A bore's lean from upright, towards the car's left, is read from the direction its piston slides in.
  const lean = ({ axis }) => Math.atan2(axis[0], axis[1]) * 180 / Math.PI;
  for (let k = 1; k <= 8; k++) {
    const [left, right] = [k, k + 8].map(number => pistons.find(({ cylinder }) => cylinder === number));
    assert.ok(Math.abs(lean(left) - lean(right) - 90) < .01, `bores ${k} and ${k + 8} are not 90 degrees apart`);
    const gap = round(left.pin + lean(left) - right.pin - lean(right));
    assert.ok(Math.min(gap, 360 - gap) < .01, `cylinders ${k} and ${k + 8} want the pin in different places`);
  }
  const rows = new Set(pistons.map(piston => Math.abs(lean(piston)).toFixed(1)));
  assert.deepEqual([...rows].sort(), ['37.5', '52.5'], 'each bank must be split by 15 degrees');
});

test('no open valve meets a piston', () => {
  assert.equal(valves.length, 32);
  for (const { id, peak, duration, travel } of valves) {
    const piston = pistons.find(({ cylinder }) => cylinder === Number(id.split('.')[1]));
    const top = slider(piston.phase, piston, crank).height;
    for (let angle = 0; angle < 720; angle += 2) {
      const off = Math.min((angle - peak + 720) % 720, (peak - angle + 720) % 720);
      const open = off < duration / 2 ? -travel[0] * Math.cos(Math.PI * off / duration) ** 2 : 0;
      // Shut valves clear the highest crown by a little over 4 mm.
      assert.ok(open < .004 + top - slider(angle, piston, crank).height, `${id} touches its piston at ${angle} degrees`);
    }
  }
});
