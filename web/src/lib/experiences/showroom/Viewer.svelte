<script>
  import { onMount } from 'svelte';
  import { Maximize, Minimize, Moon, Mouse, Orbit, Pause, Pointer, Rotate3d, Sun, Sunset } from '@lucide/svelte';
  import Dock from './Dock.svelte';
  import { hint, LIVERIES, MOOD_NAMES, PANELS, VIEW_NAMES } from './menu.js';

  let { entry, updateStats } = $props();
  let study = $derived({
    model: entry.assets + entry.experience.model,
    shadow: entry.assets + entry.experience.shadow,
    airflow: entry.assets + entry.experience.airflow
  });
  let canvas, frame;
  let api = $state.raw();
  let problem = $state(false);
  let loaded = $state(0);
  let dark = $state(false);
  let expanded = $state(false);
  let spin = $state(false);
  let view = $state('Car');
  let mood = $state('Studio');
  let tip = $state.raw({ action: '', x: 0, y: 0 });
  let car = $state({
    open: Object.fromEntries(Object.keys(PANELS).map(key => [key, false])),
    raised: false, running: false, lit: false, hazard: false, sound: true, mode: 'Parked', steer: 0,
    xray: false, cutaway: false, air: false, apart: 0, livery: LIVERIES[0],
    readout: { speed: 0, front: 125, rear: 125, wing: 0, rpm: 0 }
  });
  // Lids and loose parts reach well above the roof, so the camera makes room for them.
  let reach = $derived(Math.max(car.open.cover && view !== 'Engine' ? .16 : 0, car.open.bonnet && view !== 'Luggage' ? .07 : 0, car.apart * .72));
  $effect(() => api?.room(1 + reach, reach * .55));
  let label = $derived(tip.action ? hint(tip.action, car) : '');
  const moods = { Studio: Moon, Gallery: Sun, Dusk: Sunset };
  let Mood = $derived(moods[mood]);

  onMount(() => {
    const controller = new AbortController();
    const hooks = {
      progress: share => { loaded = share; },
      fade: value => { dark = value; },
      readout: value => { car.readout = value; },
      hover: (action, x = 0, y = 0) => { if (action || tip.action) tip = { action, x, y }; },
      pick
    };
    import('./showroom.js').then(({ createShowroom }) => createShowroom(canvas, study, hooks, controller.signal))
      .then(showroom => {
        if (!showroom || controller.signal.aborted) return;
        api = showroom;
        updateStats(showroom.stats);
      })
      .catch(error => {
        if (controller.signal.aborted) return;
        problem = true;
        console.error(error);
      });
    const changed = () => expanded = document.fullscreenElement === frame;
    document.addEventListener('fullscreenchange', changed);
    return () => {
      controller.abort();
      document.removeEventListener('fullscreenchange', changed);
      api?.dispose();
    };
  });

  const act = {
    open(keys, wanted, from) {
      for (const key of keys) {
        car.open[key] = wanted;
        api.panel(key, wanted);
      }
      if (wanted && from && from !== view) look(from);
    },
    wing(raised) {
      if (car.mode !== 'Parked') act.drive('Parked');
      car.raised = raised;
      api.wing(raised);
    },
    everything(wanted) {
      act.open(Object.keys(PANELS), wanted);
      act.wing(wanted);
      if (wanted && ['Cockpit', 'Wheel'].includes(view)) look('Car');
    },
    drive(name) {
      if (name !== 'Parked') {
        // Nothing drives off with its doors open.
        act.open(Object.keys(PANELS).filter(key => car.open[key]), false);
        if (car.apart) act.explode(0);
        if (!car.running) act.ignite(true);
      }
      car.mode = name;
      car.raised = name === 'Handling' || name === 'Air brake';
      api.drive(name);
    },
    ignite(on) {
      if (!on && car.mode !== 'Parked') act.drive('Parked');
      car.running = on;
      api.ignite(on);
    },
    throttle: on => api.throttle(on),
    lights(on) { car.lit = on; api.lights(on); },
    sound(on) { car.sound = on; api.sound(on); },
    steer(value) { car.steer = value; api.steer(value); },
    livery(look) { car.livery = look; api.livery($state.snapshot(car.livery)); },
    xray(on) { car.xray = on; api.xray(on); },
    cutaway(on) {
      if (on && car.apart) act.explode(0);
      car.cutaway = on;
      api.cutaway(on);
      if (on || view === 'W16') look(on ? 'W16' : 'Engine');
    },
    air(on) { car.air = on; api.air(on); },
    explode(value) {
      if (value && car.mode !== 'Parked') act.drive('Parked');
      if (value && car.cutaway) act.cutaway(false);
      car.apart = value;
      api.explode(value);
    }
  };

  function pick(action) {
    if (PANELS[action]) act.open([action], !car.open[action]);
    else if (action === 'wing') act.wing(!car.raised);
    else if (action === 'start') act.ignite(!car.running);
    else if (action === 'hazard') { car.hazard = !car.hazard; api.hazard(car.hazard); }
    else if (action === 'steering') act.steer(car.steer > .5 ? -1 : car.steer < -.5 ? 0 : 1);
    else if (action === 'shifter') api.shift();
    else if (action === 'wheel') api.spinWheel();
  }
  function look(name) {
    view = name;
    if (spin) turn(false);
    api.view(name);
  }
  function turn(on) { spin = on; api.spin(on); }
  function light() {
    mood = MOOD_NAMES[(MOOD_NAMES.indexOf(mood) + 1) % MOOD_NAMES.length];
    api.mood(mood);
  }
  function fullscreen() {
    if (document.fullscreenElement) document.exitFullscreen();
    else if (frame.requestFullscreen && document.fullscreenEnabled) frame.requestFullscreen();
    else expanded = !expanded;
  }
</script>

<svelte:window onkeydown={event => { if (expanded && event.key === 'Escape' && !document.fullscreenElement) expanded = false; }} />

<div class={['stage', { expanded }]} bind:this={frame}>
  <canvas bind:this={canvas} aria-label="Interactive 3D model of a Bugatti Veyron" onpointerdown={() => { if (spin) turn(false); }}></canvas>
  <div class={['blink', { dark }]}></div>
  <div class={['poster', { gone: api }]}>
    <img src={entry.assets + entry.experience.poster} alt="Black and red Bugatti Veyron in a dark studio" />
    {#if !api}
      <div class="status" role="status">
        {#if problem}
          3D is unavailable here. This still was rendered in Blender.
        {:else}
          <span>Wheeling it in</span><progress max="1" value={loaded || undefined} aria-label="Loading the car"></progress>
        {/if}
      </div>
    {/if}
  </div>
  {#if api}
    <div class="glass views" role="group" aria-label="Camera">
      {#each VIEW_NAMES as name (name)}
        <button aria-pressed={view === name} onclick={() => look(name)}>{name}</button>
      {/each}
    </div>
    <div class="glass tools">
      <button aria-label={'Lighting: ' + mood} title={'Lighting: ' + mood} onclick={light}><Mood size={18} /></button>
      <button aria-label="Turntable" title="Turntable" aria-pressed={spin} onclick={() => { if (view === 'Cockpit') look('Car'); turn(!spin); }}>{#if spin}<Pause size={17} />{:else}<Orbit size={18} />{/if}</button>
      <button aria-label={expanded ? 'Exit fullscreen' : 'Fullscreen'} title={expanded ? 'Exit fullscreen' : 'Fullscreen'} onclick={fullscreen}>{#if expanded}<Minimize size={18} />{:else}<Maximize size={17} />{/if}</button>
    </div>
    {#if label}<span class="tip" style:left={tip.x + 'px'} style:top={tip.y + 'px'}>{label}</span>{/if}
    <Dock state={car} {act} />
  {/if}
</div>

<div class="hints">
  {#if api}
    <span><Pointer size={16} /><b class="mouse">Click any part to work it</b><b class="touch">Tap a part to work it</b></span><i></i>
    <span><Rotate3d size={17} /> Drag to {view === 'Cockpit' ? 'look around' : 'orbit'}</span><i></i>
    <span class="mouse"><Mouse size={15} /> Scroll to zoom</span><span class="touch">Pinch to zoom</span>
  {:else}
    <span>{problem ? 'Check WebGL 2 support, or download the model below.' : 'Preparing the showroom…'}</span>
  {/if}
</div>

<style>
  .stage { --inset: 18px; --accent: #e5451c; position: relative; isolation: isolate; overflow: hidden; width: 100%; height: clamp(540px, calc(100svh - 178px), 1000px); border-radius: 20px; background: #0b0e13; color: #f3f4f5; }
  .stage::after { content: ''; position: absolute; inset: 0; pointer-events: none; border-radius: inherit; box-shadow: inset 0 0 0 1px var(--viewer-ring); }
  .stage.expanded { position: fixed; inset: 0; width: 100vw; height: 100dvh; border-radius: 0; z-index: 20; }
  canvas { position: absolute; inset: 0; width: 100%; height: 100%; cursor: grab; touch-action: none; }
  canvas:active { cursor: grabbing; }
  .blink { position: absolute; inset: 0; background: #06080b; opacity: 0; pointer-events: none; transition: opacity .24s; }
  .blink.dark { opacity: 1; transition-duration: .18s; }
  .poster { position: absolute; inset: 0; transition: opacity .9s .1s, visibility 0s 1s; }
  .poster.gone { opacity: 0; visibility: hidden; pointer-events: none; }
  .poster img { width: 100%; height: 100%; object-fit: cover; display: block; }
  .status { position: absolute; left: 50%; bottom: 34px; transform: translateX(-50%); display: flex; align-items: center; gap: 16px; padding: 13px 22px; border-radius: 40px; font-size: 13px; font-weight: 650; background: rgb(17 20 25 / .72); border: 1px solid #ffffff1f; backdrop-filter: blur(18px); width: max-content; max-width: calc(100% - 32px); }
  progress { appearance: none; width: 130px; height: 3px; border: 0; border-radius: 3px; overflow: hidden; background: #ffffff2b; }
  progress::-webkit-progress-bar { background: #ffffff2b; }
  progress::-webkit-progress-value { background: var(--accent); transition: width .2s; }
  progress::-moz-progress-bar { background: var(--accent); }
  .glass { position: absolute; top: var(--inset); display: flex; gap: 2px; padding: 4px; background: rgb(17 20 25 / .72); border: 1px solid #ffffff1f; border-radius: 40px; backdrop-filter: blur(20px) saturate(1.25); }
  .views { left: var(--inset); max-width: calc(100% - 2 * var(--inset) - 146px); overflow-x: auto; scrollbar-width: none; }
  .views::-webkit-scrollbar { display: none; }
  .tools { right: var(--inset); }
  .glass button { height: 34px; padding: 0 13px; border-radius: 40px; font-size: 13px; font-weight: 650; color: #d4d8dd; flex: none; transition: background .18s, color .18s; }
  .tools button { width: 38px; padding: 0; display: grid; place-items: center; }
  .glass button:hover { background: #ffffff1f; color: #fff; }
  .glass [aria-pressed=true], .glass [aria-pressed=true]:hover { background: #f3f4f5; color: #14171b; }
  .glass button:focus-visible { outline-color: #fff; outline-offset: 1px; }
  .tip { position: absolute; transform: translate(-50%, calc(-100% - 16px)); padding: 7px 12px; border-radius: 9px; font-size: 12px; font-weight: 650; background: #f3f4f5; color: #14171b; pointer-events: none; white-space: nowrap; box-shadow: 0 6px 20px #0007; }
  .hints { display: flex; justify-content: center; align-items: center; flex-wrap: wrap; gap: 6px 14px; margin-top: 15px; font-size: 13px; font-weight: 550; color: var(--hint); min-height: 20px; }
  .hints span { display: flex; align-items: center; gap: 8px; }
  .hints b { font-weight: inherit; }
  .hints .touch { display: none; }
  @media (hover: none) and (pointer: coarse) { .hints .touch { display: flex; } .hints .mouse, .hints :global(svg) { display: none; } }
  .hints i { width: 3px; height: 3px; border-radius: 50%; background: var(--hint-dot); }
  @media (max-width: 950px) { .stage { height: clamp(520px, 78svh, 820px); } }
  @media (max-width: 600px) {
    .stage { --inset: 10px; border-radius: 15px; height: clamp(500px, 74svh, 700px); }
    .glass button { height: 32px; padding: 0 11px; font-size: 12px; }
    .tools button { width: 34px; }
    .views { max-width: calc(100% - 2 * var(--inset) - 122px); }
  }
  @media (prefers-reduced-motion: reduce) { .poster, .blink { transition: none; } }
</style>
