<script>
  import { ArrowUpRight, Download } from '@lucide/svelte';
  import { repository } from '#lib/studies/catalogue.js';
  let { study, stats } = $props();
</script>

{#if stats}
  <dl>
    <dt>Triangles</dt><dd>{stats.triangles.toLocaleString('en-US')}</dd>
    <dt>Materials</dt><dd>{stats.materials}</dd>
    <dt>Rig</dt><dd>{stats.bones} bones</dd>
    <dt>Motion clips</dt><dd>{stats.animations}</dd>
    <dt>Height</dt><dd>{Math.round(stats.height)} cm</dd>
  </dl>
{/if}
{#if stats?.animations}<p>The GLB includes the skeleton, animations and baked materials. The viewer adds studio lights and projects the original portrait onto the resting pose. Select Rig to see the joints in motion.</p>{/if}
<div class="files">
  <a href={study.assets + study.experience.model} download><Download size={16} /> Download GLB</a>
  {#if study.experience.original}<a href={repository + '/' + study.experience.original} target="_blank" rel="noreferrer">Original Blender scene <ArrowUpRight size={16} /></a>{/if}
</div>

<style>
  p { color: var(--muted); font-size: 15px; line-height: 1.6; margin: 6px 0 12px; }
  dl { display: grid; grid-template-columns: 1fr auto; gap: 10px; font-size: 14px; margin-top: 0; }
  dd { font: 500 14px var(--mono); text-align: right; }
  .files { display: flex; gap: 24px; flex-wrap: wrap; }
  a { display: inline-flex; align-items: center; gap: 7px; font-weight: 700; font-size: 14px; margin: 9px 0 23px; }
</style>
