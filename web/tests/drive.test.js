import test from 'node:test';
import assert from 'node:assert/strict';
import { reading, ready, settles, tab, visit } from './browser.js';

test('each driving mode reaches its own speed, ride height and wing angle', { timeout: 180000 }, async t => {
  const { page, errors, button, pressed, home } = await visit(t, { viewport: { width: 1200, height: 820 } });
  await page.goto(home + 'veyron?quality=low');
  await ready(page);
  await button('Doors').click();
  await tab(page, 'Drive');
  await button('Handling').click();
  await settles(() => reading(page, 'Speed'), 250, 'speed');
  await settles(() => reading(page, 'Wing'), 15, 'wing angle');
  await tab(page, 'Open');
  assert.ok(!await pressed('Doors'), 'driving off must shut the doors');
  await tab(page, 'Drive');
  await button('Top speed').click();
  await settles(() => reading(page, 'Speed'), 407, 'speed');
  await settles(() => reading(page, 'Clearance'), 65, 'front clearance');
  await button('Air brake').click();
  await settles(() => reading(page, 'Wing'), 55, 'air brake angle');
  await button('Stop engine').click();
  await settles(() => reading(page, 'Speed'), 0, 'speed');
  await settles(() => reading(page, 'Engine'), 0, 'engine speed');
  assert.ok(await pressed('Parked'));
  assert.deepEqual(errors, []);
});
