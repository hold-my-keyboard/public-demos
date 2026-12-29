import { error } from '@sveltejs/kit';
import { readFile, readdir } from 'node:fs/promises';
import { resolve } from 'node:path';
import { studies } from '#lib/studies/catalogue.js';

export const prerender = true;

const sources = new Map(studies.map(({slug}) => [slug, resolve('../demos', slug, 'assets')]));
const types = {
  glb: 'model/gltf-binary', json: 'application/json', png: 'image/png', webp: 'image/webp',
  jpg: 'image/jpeg', jpeg: 'image/jpeg', svg: 'image/svg+xml', avif: 'image/avif',
  html: 'text/html', js: 'text/javascript', css: 'text/css', mp4: 'video/mp4'
};

export async function entries() {
  const paths = [];
  for (const [demo, source] of sources) {
    const files = await readdir(source, { withFileTypes: true });
    for (const file of files) {
      if (file.isFile() && !file.name.startsWith('.')) paths.push({demo, asset: file.name});
    }
  }
  return paths;
}

export async function GET({ params: {demo, asset} }) {
  const source = sources.get(demo);
  if (!source || !/^[\w-][\w.-]*$/.test(asset)) error(404, 'Asset not found');
  const bytes = await readFile(resolve(source, asset)).catch(() => error(404, 'Asset not found'));
  const type = types[asset.split('.').pop()] ?? 'application/octet-stream';
  return new Response(bytes, {headers: { 'Content-Type': type }});
}
