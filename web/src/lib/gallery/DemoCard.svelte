<script>
  import { ArrowRight } from '@lucide/svelte';
  import StudyMeta from './StudyMeta.svelte';
  import ToolList from './ToolList.svelte';

  let { study } = $props();
</script>

<a href={'./' + study.slug} aria-label={'Open ' + study.title}>
  <div class="cover">
    <img src={study.poster} alt="" />
  </div>
  <div class="description">
    <StudyMeta {study}/>
    <h2>{study.title}</h2>
    <p>{study.summary}</p>
    <ToolList tools={study.tools} />
    <span class="open">Open demo <ArrowRight size={18}/></span>
  </div>
</a>

<style>
  a { display: grid; grid-template-rows: auto 1fr; overflow: hidden; border: 1px solid var(--line); background: var(--surface); color: var(--ink); border-radius: 20px; transition: border-color .2s, box-shadow .2s; }
  a:hover { color: var(--ink); border-color: color-mix(in srgb, var(--muted-2) 48%, var(--line)); box-shadow: 0 10px 40px #1313130c; }
  .cover { background: radial-gradient(ellipse at 52% 50%, #a6a4a3, #636467 72%, #464649); position: relative; overflow: hidden; aspect-ratio: 1.47; }
  img { display: block; width: 100%; height: 100%; position: absolute; inset: 0; object-fit: contain; object-position: center bottom; transition: transform .36s; transform-origin: center 38%; }
  .description { display: flex; flex-direction: column; align-items: flex-start; padding: clamp(23px, 2.7vw, 44px); }
  h2 { letter-spacing: -.06em; line-height: 1.12; font-weight: 760; margin: 16px 0 12px; font-size: clamp(32px, 3.2vw, 54px); }
  p { color: var(--muted); line-height: 1.6; font-size: clamp(16px, 1.22vw, 19px); margin: 0; max-width: 39ch; }
  .open { display: inline-flex; align-items: center; gap: 14px; padding: 13px 21px; margin-top: auto; border-radius: 26px; background: var(--ink); color: var(--bg); font-size: 14px; font-weight: 700; }
  .open :global(svg) { transition: transform .2s; }
  @media(min-width:951px) {
    a:only-child { grid-template-columns: 1.13fr 1fr; grid-template-rows: 1fr; }
    a:only-child .cover { aspect-ratio: auto; min-height: clamp(420px, 36vw, 536px); }
    a:only-child img { height: 95%; top: auto; }
    a:only-child .description { padding: clamp(36px, 4.3vw, 76px); justify-content: center; }
    a:only-child .open { margin-top: 10px; }
    a:only-child h2 { font-size: clamp(44px, 4.2vw, 68px); }
  }
  @media(prefers-reduced-motion: no-preference) {
    a:hover img { transform: scale(1.034); }
    a:hover .open :global(svg) { transform: translateX(4px); }
  }
  @media(max-width:600px) {
    .cover { aspect-ratio: 1.08; }
    .description { padding: 23px 19px; }
    h2 { margin-top: 12px; }
    .open { padding: 11px 17px; }
  }
</style>
