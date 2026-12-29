import test from 'node:test';
import assert from 'node:assert/strict';
import { chromium } from '@playwright/test';
import { preview } from 'vite';

test('the production study renders a mesh, changes camera, and compares against the board', async t => {
  const server = await preview({ preview: { host: '127.0.0.1', port: 0 } });
  t.after(() => server.close());
  const browser = await chromium.launch({ executablePath: process.env.CHROMIUM_PATH });
  t.after(() => browser.close());
  const page = await browser.newPage({ viewport: { width: 1360, height: 940 } });
  const errors = [];
  page.on('pageerror', error => errors.push(error.message));
  page.on('response', response => {
    if (response.status() >= 400) errors.push(response.url());
  });
  page.on('console', message => {
    if (message.type() === 'error') errors.push(message.text());
  });
  const gallery = server.resolvedUrls.local[0];
  const models = [];
  page.on('request', request => {
    if (request.url().endsWith('.glb')) models.push(request.url());
  });
  await page.goto(gallery);
  const button = name => page.getByRole('button', { name, exact: true });
  const card = page.getByRole('link', {name: 'Open The Captain'});
  await card.waitFor();
  assert.equal(models.length, 0);
  await card.click();
  await page.waitForURL('**/captain');
  const canvas = page.locator('canvas');
  await button('Full body').waitFor();
  const portrait = await canvas.screenshot();
  const box = await canvas.boundingBox();
  const x = box.x + box.width/2, y = box.y + box.height/2;
  await page.mouse.move(x, y);
  await page.mouse.down();
  await page.mouse.move(x + 135, y);
  await page.mouse.up();
  assert.ok(!portrait.equals(await canvas.screenshot()), 'orbit must change the canvas');
  await button('Reset view').click();
  await button('Full body').click();
  await button('Portrait').waitFor();
  assert.ok(!portrait.equals(await canvas.screenshot()), 'body mode must reframe');
  await button('Wireframe').click();
  assert.equal(await button('Wireframe').getAttribute('aria-pressed'), 'true');
  await button('Before / After').click();
  const slider = page.getByRole('slider');
  await slider.press('Home');
  assert.equal(await slider.inputValue(), '0');
  const projected = await canvas.screenshot();
  await button('Comparison projection').click();
  assert.ok(!projected.equals(await canvas.screenshot()), 'relighting must change the model');
  await slider.press('End');
  assert.equal(await slider.inputValue(), '100');
  await button('3D model').click();
  await button('Walk').click();
  const playhead = page.getByRole('slider', {name: 'Seek animation'});
  await page.waitForFunction(() => document.querySelector('[aria-label="Seek animation"]')?.valueAsNumber > .025);
  await button('Pause Walk').click();
  await playhead.fill('0.12');
  const step = await canvas.screenshot();
  await playhead.fill('0.64');
  assert.ok(!step.equals(await canvas.screenshot()), 'walking must move the model');
  await button('Show rig').click();
  assert.equal(await button('Show rig').getAttribute('aria-pressed'), 'true');
  await page.getByLabel('Playback speed').selectOption({ label: '0.5×' });
  for (const clip of ['Salute', 'Idle', 'Attention', 'Look around']) {
    await button(clip).click();
    await button('Pause ' + clip).click();
    await playhead.fill('1.45');
    assert.equal(await button(clip).getAttribute('aria-pressed'), 'true');
    assert.equal(await button('Portrait projection').isDisabled(), true);
  }
  await button('Before / After').click();
  assert.equal(await playhead.count(), 0);
  await button('3D model').click();
  assert.equal(await button('Rest').getAttribute('aria-pressed'), 'true');
  assert.equal(await button('Portrait projection').getAttribute('aria-pressed'), 'true');
  const source = page.getByRole('link', { name: 'r/aigamedev' });
  assert.equal(await source.getAttribute('href'), 'https://www.reddit.com/r/aigamedev/comments/1yw1yz4/astra_image_generation_to_blender_am_i_doing_this/');
  assert.equal(await source.getAttribute('target'), '_blank');
  await button('Enlarge original post').click();
  await page.getByRole('dialog').waitFor();
  await page.keyboard.press('Escape');
  await page.getByText('Workflow', { exact: true }).click();
  await page.getByText('Fit the portrait', { exact: true }).waitFor();
  await page.getByText('Model details', { exact: true }).click();
  const height = parseFloat(await page.locator('dd').last().textContent());
  assert.ok(height > 175 && height < 190, 'height including the bun must be in centimetres');
  await page.setViewportSize({ width: 375, height: 812 });
  assert.equal(await page.evaluate(() => document.documentElement.scrollWidth), 375);
  await page.getByRole('link', {name: 'All demos'}).click();
  await card.waitFor();
  assert.equal(page.url(), gallery);
  assert.equal(await page.evaluate(() => document.documentElement.scrollWidth), 375);

  // Verify OS color-scheme tracking and manual theme toggle.
  await page.emulateMedia({ colorScheme: 'light' });
  const lightBg = await page.evaluate(() => getComputedStyle(document.body).backgroundColor);
  await page.emulateMedia({ colorScheme: 'dark' });
  const darkBg = await page.evaluate(() => getComputedStyle(document.body).backgroundColor);
  assert.notEqual(lightBg, darkBg, 'OS dark mode must switch the page background');
  await page.getByRole('button', { name: 'Theme: OS default' }).click();
  assert.equal(await page.evaluate(() => document.documentElement.dataset.theme), 'light');
  assert.equal(await page.evaluate(() => getComputedStyle(document.body).backgroundColor), lightBg);
  await page.getByRole('button', { name: 'Theme: Light' }).click();
  assert.equal(await page.evaluate(() => document.documentElement.dataset.theme), 'dark');
  assert.equal(await page.evaluate(() => getComputedStyle(document.body).backgroundColor), darkBg);

  await page.goto(gallery + '?demo=captain');
  await page.waitForURL('**/captain');
  await button('Salute').waitFor();

  assert.deepEqual(errors, []);
});
