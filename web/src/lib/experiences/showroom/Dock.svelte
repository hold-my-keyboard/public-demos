<script>
  import { CarFront, Cog, Gauge, Lightbulb, Palette, Power, ScanLine, Volume2, VolumeX, Wind, Boxes } from '@lucide/svelte';
  import { FIRING, LIVERIES, MODES, OPENERS } from './menu.js';

  let { state: car, act } = $props();
  const tabs = [
    { id: 'open', label: 'Open', icon: CarFront }, { id: 'drive', label: 'Drive', icon: Gauge },
    { id: 'colour', label: 'Colour', icon: Palette }, { id: 'inside', label: 'Look inside', icon: ScanLine }
  ];
  const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
  let tab = $state('open');
  let everything = $derived(Object.values(car.open).every(Boolean) && car.raised);
  let isOpen = $derived(keys => keys.every(key => car.open[key]));
  let custom = $derived(!LIVERIES.some(look => look.name === car.livery.name));

  const swatch = value => value === 'carbon' ? 'repeating-linear-gradient(45deg, #2b2d30 0 2px, #0d0e10 2px 4px)'
    : value === 'aluminium' ? 'linear-gradient(120deg, #8d9298, #f3f5f6 45%, #8b9096)' : value;
  const plain = value => value.startsWith('#') ? value : value === 'carbon' ? '#17181a' : '#c9ccd0';

  function keys(event) {
    const step = { ArrowRight: 1, ArrowLeft: -1 }[event.key];
    if (!step) return;
    const next = tabs[(tabs.findIndex(({ id }) => id === tab) + step + tabs.length) % tabs.length].id;
    tab = next;
    event.currentTarget.querySelector(`#tab-${next}`)?.focus();
  }
</script>

<div class="dock">
  <div class="panel" role="tabpanel" id="dock-panel" aria-labelledby={'tab-' + tab}>
    {#if tab === 'open'}
      <div class="row">
        {#each OPENERS as { label, keys, view } (label)}
          <button class="chip" aria-pressed={isOpen(keys)} onclick={() => act.open(keys, !isOpen(keys), view)}>{label}</button>
        {/each}
        <button class="chip" aria-pressed={car.raised} onclick={() => act.wing(!car.raised)}>Rear wing</button>
        <i></i>
        <button class="chip strong" aria-pressed={everything} onclick={() => act.everything(!everything)}>{everything ? 'Close everything' : 'Open everything'}</button>
      </div>
    {:else if tab === 'drive'}
      <div class="row">
        <button class="start" aria-pressed={car.running} aria-label={car.running ? 'Stop engine' : 'Start engine'} title={car.running ? 'Stop engine' : 'Start engine'} onclick={() => act.ignite(!car.running)}>
          <Power size={17} strokeWidth={2.4} />
        </button>
        <button class="chip" disabled={!car.running} onpointerdown={() => act.throttle(true)} onpointerup={() => act.throttle(false)} onpointerleave={() => act.throttle(false)}
          onkeydown={event => { if (event.key === ' ' && !event.repeat) act.throttle(true); }} onkeyup={() => act.throttle(false)}>Hold to rev</button>
        <div class="modes" role="group" aria-label="Driving mode">
          {#each Object.keys(MODES) as name (name)}
            <button aria-pressed={car.mode === name} onclick={() => act.drive(name)}>{name}</button>
          {/each}
        </div>
        <button class="chip icon" aria-pressed={car.lit} aria-label="Lights" title="Lights" onclick={() => act.lights(!car.lit)}><Lightbulb size={17} /></button>
        <button class="chip icon" aria-pressed={car.sound} aria-label="Engine sound" title="Engine sound" onclick={() => act.sound(!car.sound)}>
          {#if car.sound}<Volume2 size={17} />{:else}<VolumeX size={17} />{/if}
        </button>
        <label class="slide">Steer<input type="range" min="-1" max="1" step="0.01" value={car.steer} aria-label="Steering"
          oninput={event => act.steer(event.currentTarget.valueAsNumber)} ondblclick={() => act.steer(0)} /></label>
      </div>
      <dl>
        <div><dt>Speed</dt><dd>{car.readout.speed}<small>km/h</small></dd></div>
        <div><dt>Clearance</dt><dd>{car.readout.front}<small>/</small>{car.readout.rear}<small>mm</small></dd></div>
        <div><dt>Wing</dt><dd>{car.readout.wing}<small>°</small></dd></div>
        <div><dt>Engine</dt><dd>{car.readout.rpm.toLocaleString('en-US')}<small>rpm</small></dd></div>
      </dl>
    {:else if tab === 'colour'}
      <div class="row">
        {#each LIVERIES as look (look.name)}
          <button class="livery" aria-pressed={car.livery.name === look.name} title={look.name} aria-label={look.name} onclick={() => act.livery(look)}>
            <span style:background={swatch(look.secondary)}><span style:background={swatch(look.primary)}></span></span>
          </button>
        {/each}
        <i></i>
        {#each [['primary', 'Centre'], ['secondary', 'Sides'], ['main', 'Leather']] as [part, label] (part)}
          <label class={['mix', { custom }]}><input type="color" value={plain(car.livery[part])} aria-label={label + ' colour'}
            oninput={event => act.livery({ ...car.livery, name: 'Your own', [part]: event.currentTarget.value })} />{label}</label>
        {/each}
      </div>
      <p>{car.livery.name}</p>
    {:else}
      <div class="row">
        <button class="chip" aria-pressed={car.xray} onclick={() => act.xray(!car.xray)}><ScanLine size={16} />X-ray</button>
        <button class="chip" aria-pressed={car.cutaway} onclick={() => act.cutaway(!car.cutaway)}><Cog size={16} />Engine cutaway</button>
        <button class="chip" aria-pressed={car.air} onclick={() => act.air(!car.air)}><Wind size={16} />Airflow</button>
        <label class="slide wide"><Boxes size={16} />Take apart<input type="range" min="0" max="1" step="0.01" value={car.apart} aria-label="Take apart"
          oninput={event => act.explode(event.currentTarget.valueAsNumber)} /></label>
      </div>
      {#if car.cutaway}
        <p>{car.running ? 'Slowed 24 times.' : (calm ? '' : 'Turning over by hand. ') + 'Start the engine to see it fire.'} Firing order {FIRING.join('-')}</p>
      {/if}
    {/if}
  </div>
  <!-- svelte-ignore a11y_interactive_supports_focus -->
  <div class="tabs" role="tablist" aria-label="Controls" onkeydown={keys}>
    {#each tabs as { id, label, icon: Icon } (id)}
      <button role="tab" id={'tab-' + id} aria-selected={tab === id} aria-controls="dock-panel" tabindex={tab === id ? 0 : -1} onclick={() => tab = id}><Icon size={16} />{label}</button>
    {/each}
  </div>
</div>

<style>
  .dock { container-type: inline-size; position: absolute; left: 50%; bottom: var(--inset); transform: translateX(-50%); width: min(820px, calc(100% - 2 * var(--inset))); color: #f3f4f5; background: rgb(17 20 25 / .74); border: 1px solid #ffffff1f; border-radius: 20px; backdrop-filter: blur(22px) saturate(1.25); box-shadow: 0 14px 44px #0006; }
  .panel { padding: 13px 14px 9px; }
  .row { display: flex; align-items: center; justify-content: center; gap: 7px; min-height: 40px; }
  .row > i { width: 1px; height: 22px; background: #ffffff26; margin-inline: 4px; flex: none; }
  button { border-radius: 40px; display: inline-flex; align-items: center; justify-content: center; gap: 7px; white-space: nowrap; font-size: 13px; font-weight: 650; transition: background .18s, color .18s, box-shadow .18s; }
  .chip { height: 38px; padding: 0 15px; background: #ffffff14; }
  .chip:hover:not(:disabled, [aria-pressed=true]) { background: #ffffff29; }
  .chip:disabled { opacity: .38; cursor: default; }
  .chip.icon { width: 38px; padding: 0; flex: none; }
  .chip[aria-pressed=true], .modes [aria-pressed=true] { background: #f3f4f5; color: #14171b; }
  .chip.strong[aria-pressed=false] { background: var(--accent); color: #fff; }
  .chip.strong[aria-pressed=false]:hover { background: #f25a2f; }
  .start { width: 42px; height: 42px; flex: none; color: #fff; background: radial-gradient(circle at 50% 35%, #d9dde1, #878d94 70%); color: #22262b; box-shadow: 0 0 0 2px #0a0c0f, 0 0 0 3px #ffffff45; }
  .start[aria-pressed=true] { background: radial-gradient(circle at 50% 35%, #ff7350, #c8240a 75%); color: #fff; box-shadow: 0 0 0 2px #0a0c0f, 0 0 16px #ff4a2099; }
  .modes { display: flex; gap: 2px; padding: 3px; border-radius: 40px; background: #ffffff14; }
  .modes button { height: 32px; padding: 0 13px; }
  .modes button:hover:not([aria-pressed=true]) { background: #ffffff1f; }
  .slide { display: flex; align-items: center; gap: 9px; font-size: 13px; font-weight: 650; color: #cfd3d8; padding-left: 6px; }
  .slide input { width: 84px; accent-color: var(--accent); margin: 0; height: 26px; cursor: pointer; }
  .slide.wide { flex: 0 1 380px; }
  .slide.wide input { flex: 1; width: auto; min-width: 80px; }
  dl { display: flex; justify-content: center; gap: 30px; margin: 9px 0 1px; }
  dl div { display: flex; align-items: baseline; gap: 8px; }
  dt { font-size: 12px; color: #b3b9c1; font-weight: 600; }
  dd { margin: 0; font: 500 15px var(--mono); font-variant-numeric: tabular-nums; }
  dd small { font-size: 11px; color: #b3b9c1; margin-inline: 3px; }
  .livery { width: 38px; height: 38px; flex: none; padding: 3px; }
  .livery > span { width: 100%; height: 100%; border-radius: 50%; overflow: hidden; display: block; box-shadow: inset 0 0 0 1px #ffffff30; }
  .livery > span > span { display: block; height: 100%; clip-path: polygon(0 0, 100% 0, 0 100%); }
  .livery[aria-pressed=true] { box-shadow: 0 0 0 2px #f3f4f5; }
  .livery:hover:not([aria-pressed=true]) { box-shadow: 0 0 0 2px #ffffff55; }
  .mix { display: flex; align-items: center; gap: 7px; font-size: 12px; font-weight: 600; color: #cfd3d8; cursor: pointer; }
  .mix input { appearance: none; width: 26px; height: 26px; padding: 0; border: 0; border-radius: 50%; overflow: hidden; cursor: pointer; background: none; box-shadow: 0 0 0 1px #ffffff55; }
  .mix input::-webkit-color-swatch-wrapper { padding: 0; }
  .mix input::-webkit-color-swatch { border: 0; }
  .mix input::-moz-color-swatch { border: 0; }
  p { margin: 6px 0 0; text-align: center; font-size: 12px; font-weight: 600; color: #b3b9c1; }
  .tabs { display: flex; justify-content: center; gap: 2px; padding: 0 10px 7px; }
  .tabs button { height: 32px; padding: 0 14px; color: #bcc2c9; }
  .tabs button:hover { color: #fff; }
  .tabs [aria-selected=true] { color: #fff; background: #ffffff17; }
  button:focus-visible, input:focus-visible { outline-color: #fff; }
  @container (max-width: 700px) {
    .row { justify-content: flex-start; overflow-x: auto; scrollbar-width: none; margin-inline: -14px; padding-inline: 14px; scroll-snap-type: x proximity; }
    .row::-webkit-scrollbar { display: none; }
    .row > :global(*) { flex-shrink: 0; }
    .slide.wide { flex: 1 0 210px; }
    dl { gap: 4px 16px; flex-wrap: wrap; }
    dl div { gap: 5px; }
    dd { font-size: 13px; }
    .tabs button { padding: 0 10px; font-size: 12px; gap: 5px; }
  }
  @container (max-width: 400px) { .tabs :global(svg) { display: none; } dt { font-size: 11px; } }
</style>
