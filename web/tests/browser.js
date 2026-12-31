import assert from 'node:assert/strict';
import { chromium } from '@playwright/test';
import { preview } from 'vite';

// Serves the finished build and opens a page that records everything that goes wrong.
export async function visit(t, options) {
  const server = await preview({ preview: { host: '127.0.0.1', port: 0 } });
  t.after(() => server.close());
  // Use a graphics card when there is one. Chromium falls back to software without it.
  const browser = await chromium.launch({ executablePath: process.env.CHROMIUM_PATH, args: ['--enable-gpu', '--ignore-gpu-blocklist'] });
  t.after(() => browser.close());
  const page = await browser.newPage(options);
  const errors = [], models = [];
  page.on('pageerror', error => errors.push(error.message));
  page.on('response', response => { if (response.status() >= 400) errors.push(response.status() + ' ' + response.url()); });
  page.on('console', message => { if (message.type() === 'error') errors.push(message.text()); });
  page.on('request', request => { if (request.url().endsWith('.glb')) models.push(request.url()); });
  const button = (name, from = page) => from.getByRole('button', { name, exact: true });
  const pressed = async name => (await button(name).getAttribute('aria-pressed')) === 'true';
  return { page, errors, models, button, pressed, home: server.resolvedUrls.local[0] };
}

export const ready = page => page.getByRole('group', { name: 'Camera' }).waitFor({ timeout: 90000 });
export const tab = (page, name) => page.getByRole('tab', { name, exact: true }).click();

// The readout next to a label, without its unit.
export const reading = (page, label) => page.locator('.dock dl div', { hasText: label }).locator('dd').evaluate(node => node.firstChild.textContent.trim());

export async function settles(read, expected, what) {
  const until = Date.now() + 60000;
  let last;
  while (Date.now() < until) {
    last = await read();
    if (String(last) === String(expected)) return;
    await new Promise(resolve => setTimeout(resolve, 150));
  }
  assert.fail(`${what} stopped at ${last}, expected ${expected}`);
}
