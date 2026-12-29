<script>
  import { onMount } from 'svelte';
  import MotionDeck from './MotionDeck.svelte';
  import { Box, Columns2, Maximize, Minimize, RotateCcw, Orbit, PersonStanding, ScanFace, Image, Pause, ChevronsLeftRight, Mouse, Cuboid, Rotate3d } from '@lucide/svelte';

  let { entry, updateStats } = $props();
  let study = $derived({
    ...entry,
    model: entry.assets + entry.experience.model,
    shot: entry.assets + entry.experience.shot,
    crop: entry.experience.crop
  });
  let canvas, frame;
  let api = $state.raw();
  let problem = $state(false);
  let mode = $state('portrait');
  let position = $state(42);
  let wire = $state(false);
  let spin = $state(false);
  let projection = $state(true);
  let expanded = $state(false);
  let selected = $state('');
  let elapsed = $state(0);
  let speed = $state(1);
  let playing = $state(false);
  let rig = $state(false);
  let compare = $derived(mode === 'compare');

  onMount(() => {
    const controller = new AbortController();
    import('./scene.js').then(({createViewer}) => createViewer(canvas, study, controller.signal, time => elapsed = time))
      .then(viewer => {
        if (!viewer || controller.signal.aborted) return;
        api = viewer;
        updateStats(viewer.stats);
      })
      .catch(error => {
        if (!controller.signal.aborted) {
          problem = true;
          console.error(error);
        }
      });
    function changed() { expanded = document.fullscreenElement === frame; }
    document.addEventListener('fullscreenchange', changed);
    return () => {
      controller.abort();
      document.removeEventListener('fullscreenchange', changed);
      api?.dispose();
    };
  });

  function rotate(value) {
    spin = value;
    api?.rotate(value);
  }
  function change(next) {
    rotate(false);
    if (selected) api.select('');
    selected = '';
    playing = false;
    rig = false;
    api?.rig(false);
    mode = next;
    wire = false;
    projection = true;
    api?.wireframe(false);
    api?.projection(true);
    api?.reset(next);
  }
  function select(name) {
    if (!name) return change('portrait');
    selected = name;
    playing = true;
    projection = false;
    api.select(name);
    mode = name === 'Walk' || name === 'Attention' ? 'body' : 'drill';
    api.reset(mode);
  }
  function reframe() {
    mode = mode === 'body' ? (selected ? 'drill' : 'portrait') : 'body';
    api.reset(mode);
  }
  function fullscreen() {
    if (document.fullscreenElement) document.exitFullscreen();
    else if (frame.requestFullscreen && document.fullscreenEnabled) frame.requestFullscreen();
    else expanded = !expanded;
  }
  function keys(event) {
    if (expanded && event.key === 'Escape' && !document.fullscreenElement) expanded = false;
  }
</script>

<svelte:window onkeydown={keys} />

<div class={['stage', { expanded, moving: !!selected }]} bind:this={frame}>
<div class={['viewer', { compare, body: mode === 'body' }]}>
  <canvas bind:this={canvas} aria-label="Interactive character model" onpointerdown={() => rotate(false)}></canvas>
  {#if !api}
    <img src={study.poster} alt="Blender render of the captain" class="poster" />
  {/if}
  {#if compare}
    <div class="split" style:--divider={position + '%'}>
      <div class="before">
        <div class="crop">
          <img src={study.board} alt="Original captain portrait" draggable="false"
            style:width={100*study.crop.width/study.crop.size + '%'}
            style:left={-100*study.crop.x/study.crop.size + '%'}
            style:top={-100*study.crop.y/study.crop.size + '%'} />
        </div>
      </div>
      <span class="line"><i><ChevronsLeftRight size={22} /></i></span>
      <input type="range" min="0" max="100" bind:value={position} aria-label="Before and after split" />
      <div class="compare-key">
        <span>Before · Portrait</span>
        {#if api}
          <button title="Toggle portrait projection" aria-label="Comparison projection" aria-pressed={projection}
            onclick={() => { projection = !projection; api.projection(projection); }}>
            <Image size={15} /> After · {projection ? 'Projected' : 'Relit'}
          </button>
        {:else}
          <span>After · Blender</span>
        {/if}
      </div>
    </div>
  {/if}
  <div class="switch glass">
    <button class={{selected: !compare}} aria-pressed={!compare} onclick={() => change('portrait')}>
      <Box size={16} /> 3D model
    </button>
    <button class={{selected: compare}} aria-pressed={compare} disabled={!api && !problem} onclick={() => change('compare')}>
      <Columns2 size={16} /> Before / After
    </button>
  </div>
  <button class="glass enlarge" aria-label={expanded ? 'Exit fullscreen' : 'Fullscreen'} title={expanded ? 'Exit fullscreen' : 'Fullscreen'} onclick={fullscreen}>
    {#if expanded}<Minimize size={19} />{:else}<Maximize size={18} />{/if}
  </button>
  {#if !compare}
    {#if api}
      <div class="glass tools">
        <button title={spin ? 'Pause rotation' : 'Auto-rotate'} aria-label="Auto-rotate" aria-pressed={spin} onclick={() => rotate(!spin)}>
          {#if spin}<Pause />{:else}<Orbit />{/if}
        </button>
        <button class="framing" title={mode === 'body' ? 'Portrait' : 'Full body'} aria-label={mode === 'body' ? 'Portrait' : 'Full body'} aria-pressed={mode === 'body'} onclick={reframe}>
          {#if mode === 'body'}<ScanFace /> Portrait{:else}<PersonStanding /> Full body{/if}
        </button>
        <button title="Wireframe" aria-label="Wireframe" aria-pressed={wire} onclick={() => { wire = !wire; api.wireframe(wire); }}>
          <Cuboid />
        </button>
        <button title={selected ? 'Return to Rest for portrait projection' : projection ? 'Disable portrait projection' : 'Enable portrait projection'} aria-label="Portrait projection" aria-pressed={projection} disabled={wire || !!selected} onclick={() => { projection = !projection; api.projection(projection); }}>
          <Image />
        </button>
        <span></span>
        <button title="Reset view" aria-label="Reset view" onclick={() => change('portrait')}><RotateCcw /></button>
      </div>
    {:else}
      <span class="glass status" role="status">{problem ? 'Blender preview · 3D unavailable' : 'Loading model…'}</span>
    {/if}
  {/if}
</div>

{#if api && !compare}
  <MotionDeck clips={api.clips} {selected} {playing} {speed} {elapsed} {rig}
    onselect={select}
    ontoggle={() => { playing = !playing; api.pause(!playing); }}
    onrate={rate => { speed = rate; api.rate(rate); }}
    onseek={time => { playing = false; api.seek(time); }}
    onrig={() => { rig = !rig; api.rig(rig); }} />
{/if}
</div>

<div class="hints">
  {#if compare}
    <span><ChevronsLeftRight size={17} /> Drag the slider to compare</span>
  {:else if api}
    <span><Rotate3d size={17} /> Drag to rotate</span>
    <i></i>
    <span><Mouse size={15} /> Scroll to zoom</span>
  {:else}
    <span>{problem ? 'Check WebGL 2 support or download the model below.' : 'Preparing the 3D view…'}</span>
  {/if}
</div>

<style>
  .viewer {
    width: 100%;
    position: relative;
    isolation: isolate;
    container-type: size;
    overflow: hidden;
    height: clamp(480px, calc(100svh - 260px), 870px);
    background: radial-gradient(ellipse 75% 72% at 53% 42%, #929190 0%, #6b6b6c 49%, #424345 88%, #38393c);
    border-radius: 18px;
    color: white;
    --inset: 20px;
  }
  .viewer.body { background: radial-gradient(ellipse at 50% 40%, #a5a5a4, #545556 84%); }
  .viewer.compare { background: #999699; }
  .stage.expanded { position: fixed; inset: 0; width: 100vw; height: 100dvh; z-index: 20; display: flex; flex-direction: column; background: var(--bg); }
  .expanded .viewer { flex: 1; height: auto; border-radius: 0; }
  .expanded :global(.deck) { width: min(96vw, 780px); margin: 10px auto; }
  .viewer::after {
    position: absolute;
    inset: 0;
    content: '';
    box-shadow: inset 0 0 0 1px var(--viewer-ring);
    border-radius: inherit;
    pointer-events: none;
  }
  canvas { position: absolute; width: 100%; height: 100%; inset: 0; cursor: grab; }
  canvas:active { cursor: grabbing; }
  .poster { position: absolute; left: 50%; bottom: 0; width: 94cqh; height: 94cqh; transform: translateX(-50%); }
  .compare .poster { width: 100cqmin; height: 100cqmin; top: 50%; transform: translate(-50%,-50%); }
  .glass {
    position: absolute;
    background: rgb(23 24 26 / .75);
    border: 1px solid #ffffff30;
    border-radius: 40px;
    backdrop-filter: blur(20px);
    box-shadow: 0 3px 12px #1111;
  }
  button { height: 36px; display: flex; align-items: center; justify-content: center; gap: 8px; border-radius: 40px; transition: background .15s; }
  button:hover { background-color: #ffffff20; }
  button:disabled { opacity: .45; cursor: default; }
  .switch { display: flex; top: var(--inset); left: var(--inset); padding: 4px; gap: 2px; }
  .switch button { font-size: 13px; font-weight: 650; padding: 0 15px; }
  .switch .selected { color: #171819; background: #fff; }
  .enlarge { top: var(--inset); right: var(--inset); width: 46px; height: 46px; }
  .enlarge:hover { background: #24282c; }
  .tools, .status { display: flex; align-items: center; padding: 5px 9px; gap: 4px; left: 50%; bottom: var(--inset); transform: translateX(-50%); }
  .status { padding: 12px 18px; white-space: nowrap; font-size: 13px; }
  .tools button { width: 40px; height: 40px; }
  .tools .framing { width: auto; padding: 0 12px 0 8px; font-size: 13px; font-weight: 650; gap: 5px; white-space: nowrap; }
  .tools :global(svg) { width: 19px; height: 19px; }
  .tools span { margin: 0 3px; height: 18px; width: 1px; background: #fff4; }
  .tools [aria-pressed=true] { background: #ffffff1f; color: #ff865e; }
  .hints, .hints span { display: flex; align-items: center; justify-content: center; gap: 8px; }
  .hints { margin-top: 16px; font-size: 13px; color: var(--hint); font-weight: 550; gap: 14px; }
  .hints i { height: 3px; width: 3px; border-radius: 50%; background: var(--hint-dot); }
  .split, .before, .split input { position: absolute; inset: 0; }
  .before { background: #999699; clip-path: inset(0 calc(100% - var(--divider)) 0 0); }
  .crop { position: absolute; width: 100cqmin; height: 100cqmin; left: 50%; top: 50%; transform: translate(-50%, -50%); overflow: hidden; }
  .crop img { position: absolute; max-width: none; }
  .line { position: absolute; left: var(--divider); top: 0; bottom: 0; width: 2px; background: white; transform: translateX(-50%); }
  .line i { position: absolute; left: 50%; top: 50%; transform: translate(-50%,-50%); display: grid; place-items: center; width: 42px; height: 42px; border-radius: 50%; background: white; color: #181818; box-shadow: 0 2px 12px #0003; }
  .split input { width: 100%; margin: 0; height: 100%; opacity: 0; cursor: ew-resize; touch-action: pan-y; appearance: none; }
  .split input::-webkit-slider-thumb { appearance: none; width: 1px; height: 100%; }
  .split input::-moz-range-thumb { width: 1px; height: 100%; }
  .split:focus-within .line i { outline: 2px solid #fb612e; }
  .compare-key { position: absolute; bottom: var(--inset); left: var(--inset); right: var(--inset); display: flex; justify-content: space-between; pointer-events: none; }
  .compare-key span, .compare-key button { display: flex; align-items: center; background: #191a1acc; font-size: 12px; font-weight: 600; border-radius: 18px; padding: 8px 13px; }
  .compare-key button { pointer-events: auto; }
  .compare-key button:hover { background: #222; }
  .compare-key button[aria-pressed=true] :global(svg) { color: #ff865e; }
  @media(max-width: 950px) { .viewer {height: clamp(520px, 91vw, 75svh);} }
  @media(max-width: 600px) {
    .viewer { height: 117vw; --inset: 12px; border-radius: 13px; }
    .switch { gap: 0; padding: 3px; }
    .switch button { height: 31px; padding: 0 11px; font-size: 12px; gap: 6px; }
    .tools { gap: 1px; padding: 3px 7px; }
    .tools button { height: 36px; width: 34px; }
    .tools .framing { padding: 0 8px; font-size: 12px; }
    .enlarge { height: 39px; width: 39px; }
  }
</style>
