import test from 'node:test';
import assert from 'node:assert/strict';
import { ready, tab, visit } from './browser.js';

test('the gallery leads to a car whose parts open, change colour and come apart', { timeout: 120000 }, async t => {
  const { page, errors, models, button, pressed, home } = await visit(t, { viewport: { width: 1200, height: 820 } });
  await page.goto(home);
  const card = page.getByRole('link', { name: 'Open Bugatti Veyron 16.4' });
  await card.waitFor();
  assert.equal(models.length, 0, 'the gallery must not fetch the model');
  await card.click();
  await page.waitForURL('**/veyron');
  await page.goto(home + 'veyron?quality=low');
  await ready(page);
  assert.equal(models.length > 0, true);

  const canvas = page.locator('canvas');
  const look = async () => { await page.waitForTimeout(700); return canvas.screenshot(); };
  const shut = await look();

  await button('Doors').click();
  assert.ok(await pressed('Doors'));
  await page.waitForTimeout(2500);
  const doors = await look();
  assert.ok(!doors.equals(shut), 'opening the doors must change the picture');

  await button('Open everything').click();
  for (const name of ['Doors', 'Windows', 'Bonnet', 'Engine cover', 'Filler caps', 'Glovebox', 'Rear wing']) assert.ok(await pressed(name), name + ' stayed shut');
  await button('Close everything').click();
  assert.ok(!await pressed('Doors') && !await pressed('Rear wing'));

  await tab(page, 'Colour');
  await button('Bleu de France').click();
  assert.ok(await pressed('Bleu de France'));
  const blue = await look();
  assert.ok(!blue.equals(shut), 'new paint must change the picture');
  await page.getByLabel('Sides colour').fill('#1f7a4d');
  await page.getByText('Your own', { exact: true }).waitFor();

  await tab(page, 'Look inside');
  await button('X-ray').click();
  assert.ok(await pressed('X-ray'));
  await button('X-ray').click();
  await page.getByRole('slider', { name: 'Take apart' }).fill('1');
  await page.waitForTimeout(1500);
  assert.ok(!(await look()).equals(blue), 'taking the car apart must change the picture');
  await page.getByRole('slider', { name: 'Take apart' }).fill('0');

  await button('Cockpit').click();
  assert.ok(await pressed('Cockpit'));
  await page.getByText('Drag to look around').waitFor();
  await button('Lighting: Studio').click();
  await button('Lighting: Gallery').waitFor();
  assert.deepEqual(errors, []);
});

test('a click on the car works the part under the pointer', { timeout: 120000 }, async t => {
  const { page, errors, button, pressed, home } = await visit(t, { viewport: { width: 1200, height: 820 } });
  await page.goto(home + 'veyron?quality=low');
  await ready(page);
  await button('Side').click();
  const box = await page.locator('canvas').boundingBox();
  // The middle of the car seen from the side is a door. Labels wait until the camera has
  // arrived, so keep the pointer alive until one appears.
  const label = page.getByText(/^Open the (driver|passenger)’s door$/);
  for (let nudge = 0; nudge < 100 && !await label.isVisible(); nudge++) {
    await page.mouse.move(box.x + box.width * .5 + nudge % 2, box.y + box.height * .52);
    await page.waitForTimeout(300);
  }
  assert.ok(await label.isVisible(), 'pointing at the door must name it');
  const shut = await page.locator('canvas').screenshot();
  await page.mouse.down();
  await page.mouse.up();
  await page.waitForTimeout(2500);
  assert.ok(!shut.equals(await page.locator('canvas').screenshot()), 'the click must open the door');
  assert.ok(!await pressed('Doors'), 'one door is not both doors');
  await button('Doors').click();
  assert.ok(await pressed('Doors'), 'the button must open the other door too');
  assert.deepEqual(errors, []);
});

test('a turning car is drawn once per frame', { timeout: 60000 }, async t => {
  const { page, errors, button, home } = await visit(t, { viewport: { width: 1200, height: 820 } });
  await page.addInitScript(() => {
    const request = window.requestAnimationFrame.bind(window);
    window.ticks = [];
    window.requestAnimationFrame = work => request(time => { window.ticks.push(time); work(time); });
  });
  await page.goto(home + 'veyron?quality=low');
  await ready(page);
  await button('Turntable').click();
  await page.waitForTimeout(2500);
  const ticks = (await page.evaluate(() => window.ticks)).slice(-40);
  assert.equal(new Set(ticks).size, ticks.length, 'the drawing loop must not book itself twice');
  assert.deepEqual(errors, []);
});

test('phones get the whole car, reachable controls and no sideways scroll', { timeout: 120000 }, async t => {
  const { page, errors, button, home } = await visit(t, { viewport: { width: 390, height: 844 }, hasTouch: true, isMobile: true });
  await page.goto(home + '?demo=veyron');
  await page.waitForURL('**/veyron');
  await page.goto(home + 'veyron?quality=low');
  await ready(page);
  assert.equal(await page.evaluate(() => document.documentElement.scrollWidth), 390);
  await button('Open everything').scrollIntoViewIfNeeded();
  await button('Open everything').click();
  await button('Close everything').waitFor();
  assert.deepEqual(errors, []);
});

test('the page still explains itself without WebGL, and retired studies are gone', { timeout: 60000 }, async t => {
  const { page, home } = await visit(t, { viewport: { width: 1000, height: 760 } });
  await page.addInitScript(() => { HTMLCanvasElement.prototype.getContext = () => null; });
  await page.goto(home + 'veyron');
  await page.getByText('3D is unavailable here. This still was rendered in Blender.').waitFor();
  const theme = () => page.evaluate(() => getComputedStyle(document.body).backgroundColor);
  const before = await theme();
  await page.getByRole('button', { name: /theme/i }).click();
  assert.notEqual(await theme(), before);
  const { status } = await page.evaluate(url => fetch(url).then(({ status }) => ({ status })), home + 'captain');
  assert.equal(status, 404);
});
