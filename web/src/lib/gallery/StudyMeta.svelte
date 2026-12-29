<script>
  let { study } = $props();
</script>
<div><span>Demo {study.id}</span><b>/</b>{study.category}</div>

<style>
  div { font: 500 12px var(--mono); display: flex; align-items: center; gap: 14px; text-transform: uppercase; letter-spacing: .075em; color: var(--eyebrow); }
  span { color: var(--flame); display: flex; gap: 10px; align-items: center; }
  span::before { content: ''; width: 24px; height: 2px; background: currentColor; }
  b { font-weight: 400; color: var(--slash); }
  @media(max-width: 460px) { div { gap: 9px; font-size: 11px; } span::before { width: 17px; } }
</style>
