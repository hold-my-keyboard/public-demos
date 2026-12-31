import test from 'node:test';
import assert from 'node:assert/strict';
import { ready, tab, visit } from './browser.js';

test('the cutaway runs the engine, fires it once started and gives way to the exploded view', { timeout: 120000 }, async t => {
  const { page, errors, button, pressed, home } = await visit(t, { viewport: { width: 1200, height: 820 } });
  await page.goto(home + 'veyron?quality=low');
  await ready(page);
  const canvas = page.locator('canvas');
  await tab(page, 'Look inside');
  await button('Engine cutaway').click();
  assert.ok(await pressed('Engine cutaway'));
  await page.getByText('Turning over by hand.').waitFor();
  await page.getByText('1-14-9-4-7-12-15-6-13-8-3-16-11-2-5-10').waitFor();
  // Nobody touches anything here, so any change comes from the pistons.
  await page.waitForTimeout(3500);
  const one = await canvas.screenshot();
  await page.waitForTimeout(500);
  assert.ok(!one.equals(await canvas.screenshot()), 'the crank must turn');

  await tab(page, 'Drive');
  await button('Start engine').click();
  await tab(page, 'Look inside');
  await page.getByText('Slowed 24 times.').waitFor();

  await page.getByRole('slider', { name: 'Take apart' }).fill('1');
  assert.ok(!await pressed('Engine cutaway'), 'the exploded view shows the castings again');
  await page.getByRole('slider', { name: 'Take apart' }).fill('0');
  await button('Engine cutaway').click();
  await button('Car').click();
  await button('Engine cutaway').click();
  assert.ok(await pressed('Car'), 'leaving the cutaway must not move a camera that already left the engine');
  assert.deepEqual(errors, []);
});

test('parts that nobody can see are not drawn until something opens', { timeout: 120000 }, async t => {
  const { page, errors, button, home } = await visit(t, { viewport: { width: 1200, height: 820 } });
  await page.addInitScript(() => {
    const draw = WebGL2RenderingContext.prototype.drawElements;
    window.drawn = 0;
    WebGL2RenderingContext.prototype.drawElements = function (...all) { window.drawn += all[1] / 3; return draw.apply(this, all); };
  });
  await page.goto(home + 'veyron?quality=low');
  await ready(page);
  // Triangles in one picture, taken while nothing but the view changes.
  const picture = async () => {
    await page.waitForTimeout(3200);
    return page.evaluate(() => new Promise(done => {
      window.drawn = 0;
      const canvas = document.querySelector('canvas');
      canvas.dispatchEvent(new WheelEvent('wheel', { deltaY: 1, cancelable: true }));
      requestAnimationFrame(() => requestAnimationFrame(() => done(window.drawn)));
    }));
  };
  const shut = await picture();
  await button('Engine cover').click();
  const open = await picture();
  assert.ok(shut > 0 && open > shut * 1.1, `shut ${shut}, open ${open}`);
  assert.deepEqual(errors, []);
});

test('the cutaway stands still for people who asked for less motion', { timeout: 60000 }, async t => {
  const { page, errors, button, home } = await visit(t, { viewport: { width: 1200, height: 820 }, reducedMotion: 'reduce' });
  await page.goto(home + 'veyron?quality=low');
  await ready(page);
  await tab(page, 'Look inside');
  await button('Engine cutaway').click();
  await page.getByText('Start the engine to see it fire.').waitFor();
  assert.equal(await page.getByText('Turning over by hand.').count(), 0);
  await page.waitForTimeout(4000);
  const canvas = page.locator('canvas');
  const one = await canvas.screenshot();
  await page.waitForTimeout(700);
  assert.ok(one.equals(await canvas.screenshot()), 'nothing may move by itself');
  assert.deepEqual(errors, []);
});
