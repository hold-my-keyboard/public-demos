<script>
  import { Bone, ChevronDown, Pause, Play } from '@lucide/svelte';

  let { clips, selected, playing, speed, elapsed, rig, onselect, ontoggle, onrate, onseek, onrig } = $props();
  let current = $derived(clips.find(clip => clip.name === selected));
  let first = $derived(clips.find(clip => clip.name === 'Walk') ?? clips[0]);
  let duration = $derived(current?.duration ?? 0);
  let time = $derived(Math.min(duration, Math.max(0, elapsed)));
  let action = $derived((playing ? 'Pause ' : 'Play ') + (current ?? first)?.name);
</script>

{#if clips.length}
  <div class="deck" role="group" aria-label="Animation controls">
    <div class="transport">
      <button class="play" type="button" aria-label={action} title={action}
        onclick={() => current ? ontoggle() : onselect(first.name)}>
        {#if playing}
          <Pause size={16} fill="currentColor" />
        {:else}
          <Play size={16} fill="currentColor" />
        {/if}
      </button>
      <div class="clips" role="group" aria-label="Animation clips">
        <button type="button" aria-pressed={!current} onclick={() => onselect('')}>Rest</button>
        {#each clips as clip (clip.name)}
          <button type="button" aria-pressed={selected === clip.name}
            onclick={() => onselect(clip.name)}>{clip.name}</button>
        {/each}
      </div>
      {#if onrig}
        <button class="rig" type="button" aria-label="Show rig" aria-pressed={rig}
          title={rig ? 'Hide rig' : 'Show rig'} onclick={() => onrig()}>
          <Bone size={17} /><span>Rig</span>
        </button>
      {/if}
    </div>
    {#if duration > 0}
      <div class="timeline">
        <span class="clock">{time.toFixed(2)}<i>/</i>{duration.toFixed(2)}s</span>
        <input type="range" min="0" max={duration} step="0.001" value={time}
          style:--position={100 * time / duration + '%'}
          aria-label="Seek animation" aria-valuetext={time.toFixed(2) + ' seconds'}
          oninput={event => onseek(event.currentTarget.valueAsNumber)} />
        <div class="rate">
          <select value={speed} aria-label="Playback speed" onchange={event => onrate(Number(event.currentTarget.value))}>
            {#each [0.25, 0.5, 1, 1.5, 2] as rate}
              <option value={rate}>{rate}×</option>
            {/each}
          </select>
          <ChevronDown size={14} />
        </div>
      </div>
    {/if}
  </div>
{/if}

<style>
  .deck { container-type: inline-size; margin-top: 12px; }
  .transport, .timeline, .clips, button, .rate { display: flex; align-items: center; }
  .transport, .timeline { gap: 12px; }
  button {
    justify-content: center;
    gap: 6px;
    border-radius: 24px;
    min-height: 34px;
    font-size: 13px;
    font-weight: 680;
    color: var(--muted);
  }
  button:hover, .rate:hover { color: var(--flame); }
  .play { width: 40px; height: 40px; flex: none; background: var(--ink); color: var(--bg); }
  .play:hover { background: var(--flame); color: var(--bg); }
  .play :global(.lucide-play) { margin-left: 2px; }
  .clips {
    flex: 1;
    gap: 2px;
    padding: 4px;
    background: var(--pill);
    border-radius: 24px;
  }
  .clips button { flex: 1 0 auto; padding: 0 6px; }
  .clips [aria-pressed=true] {
    background: var(--surface);
    color: var(--ink);
    box-shadow: 0 1px 3px #0002;
  }
  .clips [aria-pressed=true]:not(:first-child) { color: var(--flame); }
  .rig { flex: none; min-width: 38px; min-height: 38px; padding-inline: 9px; }
  .rig[aria-pressed=true] {
    color: var(--flame);
    background: color-mix(in srgb, var(--flame) 10%, transparent);
  }
  .timeline { margin-top: 5px; padding-inline: 3px; color: var(--muted); font: 500 12px var(--mono); }
  .clock { white-space: nowrap; }
  .clock i { font-style: normal; color: var(--slash); margin-inline: 5px; }
  input {
    appearance: none;
    margin: 0;
    flex: 1;
    min-width: 0;
    height: 34px;
    background: linear-gradient(to right, var(--flame) var(--position), var(--line) var(--position))
      center / 100% 4px no-repeat;
    cursor: pointer;
  }
  input::-webkit-slider-thumb {
    appearance: none;
    width: 12px;
    height: 12px;
    border-radius: 50%;
    background: var(--flame);
  }
  input::-moz-range-thumb {
    width: 12px;
    height: 12px;
    border: 0;
    border-radius: 50%;
    background: var(--flame);
  }
  .rate { position: relative; }
  select {
    appearance: none;
    background: var(--pill);
    color: inherit;
    font: inherit;
    border: 0;
    border-radius: 9px;
    height: 32px;
    padding: 0 23px 0 9px;
    text-align: center;
    cursor: pointer;
  }
  .rate :global(svg) { position: absolute; right: 7px; pointer-events: none; }
  @container (max-width: 580px) {
    .rig span { display: none; }
    .transport, .timeline { gap: 7px; }
    button { font-size: 12px; }
  }
  @container (max-width: 465px) {
    .clips { display: grid; grid-template-columns: 1fr 1fr 1.35fr; border-radius: 18px; }
    .clips button { padding-inline: 2px; line-height: 1.15; }
    .clock i { margin-inline: 3px; }
  }
</style>
