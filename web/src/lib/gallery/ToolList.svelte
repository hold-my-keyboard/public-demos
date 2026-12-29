<script>
  import { siPython, siBlender, siThreedotjs } from 'simple-icons';
  import Icon from './Icon.svelte';
  let { tools } = $props();
  const icons = new Map([siPython, siBlender, siThreedotjs].map(icon => [icon.title, icon]));
  let items = $derived(tools?.map(tool => ({tool, icon: icons.get(tool)})));
</script>

{#if tools?.length}
  <ul aria-label="Tools">
    {#each items as {tool, icon}}
      <li>{#if icon}<Icon {icon} color={tool === 'Three.js' ? 'currentColor' : '#' + icon.hex} size={16} />{/if}{tool}</li>
    {/each}
  </ul>
{/if}

<style>
  ul { display: flex; gap: 9px; padding: 0; margin: 22px 0 30px; flex-wrap: wrap; }
  li { display: flex; gap: 8px; align-items: center; border-radius: 7px; font-size: 13px; font-weight: 650; background: var(--pill); padding: 7px 11px; }
  @media(max-width: 600px) { ul { gap: 7px; } li { padding: 7px 9px; } }
</style>
