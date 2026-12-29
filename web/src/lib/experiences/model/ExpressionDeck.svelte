<script>
  import { ScanFace } from '@lucide/svelte';
  let { expressions, selected, strength, change } = $props();
</script>

{#if expressions.length}
  <div class="expressions" role="group" aria-label="Facial expression">
    <label>
      <ScanFace size={17} />
      <span>Expression</span>
      <select aria-label="Facial expression" value={selected} onchange={e => change(e.currentTarget.value, strength)}>
        {#each expressions as name}
          <option value={name}>{name}</option>
        {/each}
      </select>
    </label>
    <div class="amount">
      <input type="range" aria-label="Expression strength" min="0" max="100" value={strength} disabled={selected === 'Neutral'}
        oninput={e => change(selected, e.currentTarget.valueAsNumber)} />
      <output>{selected === 'Neutral' ? '—' : strength + '%'}</output>
    </div>
  </div>
{/if}

<style>
  .expressions, label, .amount { display: flex; align-items: center; }
  .expressions { gap: 18px; border-top: 1px solid var(--line); margin-top: 9px; padding: 10px 2px 0; }
  label { font-size: 13px; font-weight: 670; gap: 9px; }
  select { font: inherit; color: var(--ink); background: var(--pill); border: 0; border-radius: 9px; padding: 0 10px; height: 34px; min-width: 118px; cursor: pointer; }
  .amount { flex: 1; gap: 7px; min-width: 0; }
  input { margin: 0; width: 100%; min-width: 0; height: 28px; accent-color: var(--flame); cursor: pointer; }
  input:disabled { opacity: .45; cursor: default; }
  output { font: 500 12px var(--mono); text-align: right; min-width: 4ch; color: var(--muted); }
  @media(max-width: 600px) {
    label span { display: none; }
    .expressions { gap: 11px; }
    select { min-width: 102px; }
  }
</style>
