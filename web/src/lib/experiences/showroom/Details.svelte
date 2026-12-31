<script>
  import { ArrowUpRight, Download } from '@lucide/svelte';
  import { repository } from '#lib/studies/catalogue.js';

  let { study, stats } = $props();
</script>

<dl>
  {#if study.time}
    <dt>Built start to finish</dt><dd>{study.time.build}</dd>
    <dt>Regenerate the car</dt><dd>{study.time.regenerate}</dd>
  {/if}
  {#if stats}
    <dt>Triangles drawn</dt><dd>{Math.round(stats.triangles).toLocaleString('en-US')}</dd>
    <dt>Moving joints</dt><dd>{stats.joints}</dd>
    <dt>Finishes</dt><dd>{stats.materials}</dd>
    <dt>Download</dt><dd>{study.experience.size}</dd>
  {/if}
</dl>
<p>Each moving part carries its hinge, axis and travel in the file. The GLB also includes a clip that opens everything in turn, for viewers without controls.</p>
<div>
  <a href={study.assets + study.experience.model} download><Download size={16} /> Download GLB</a>
  {#if study.experience.original}<a href={repository + '/' + study.experience.original} target="_blank" rel="noreferrer">Blender scene <ArrowUpRight size={16} /></a>{/if}
</div>

<style>
  dl { display: grid; grid-template-columns: 1fr auto; gap: 10px; font-size: 14px; margin-top: 0; }
  dd { font: 500 14px var(--mono); text-align: right; margin: 0; }
  p { color: var(--muted); font-size: 15px; line-height: 1.6; margin: 6px 0 12px; }
  div { display: flex; gap: 0 24px; flex-wrap: wrap; }
  a { display: inline-flex; align-items: center; gap: 7px; font-weight: 700; font-size: 14px; margin: 9px 0 23px; }
</style>
