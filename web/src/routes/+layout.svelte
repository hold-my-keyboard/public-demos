<script>
  import '@fontsource-variable/manrope';
  import '@fontsource/ibm-plex-mono/latin-500.css';
  import '#lib/styles/base.css';
  import { onMount } from 'svelte';
  import { ArrowLeft, ArrowUpRight, Monitor, Moon, Sun } from '@lucide/svelte';
  import { siGithub } from 'simple-icons';
  import { page } from '$app/state';
  import { repository } from '#lib/studies/catalogue.js';
  import Icon from '#lib/gallery/Icon.svelte';

  const THEME_KEY = 'second-pass-theme';
  const THEME_LABELS = { system: 'Theme: OS default', light: 'Theme: Light', dark: 'Theme: Dark' };

  let { children } = $props();
  let theme = $state('system');

  onMount(() => {
    try {
      const saved = localStorage.getItem(THEME_KEY);
      if (saved === 'light' || saved === 'dark') theme = saved;
    } catch {}
  });

  function cycleTheme() {
    const osDark = window.matchMedia('(prefers-color-scheme: dark)').matches;
    const order = osDark ? ['system', 'light', 'dark'] : ['system', 'dark', 'light'];
    const next = order[(order.indexOf(theme) + 1) % order.length];
    theme = next;
    if (next === 'system') {
      delete document.documentElement.dataset.theme;
      try { localStorage.removeItem(THEME_KEY); } catch {}
    } else {
      document.documentElement.dataset.theme = next;
      try { localStorage.setItem(THEME_KEY, next); } catch {}
    }
  }

</script>

<header>
  <div class="wrap">
    <a class="name" href="./"><img src="./mark.svg" width="37" height="37" alt="" />Second Pass</a>
    <nav>
      {#if page.params.demo}
        <a href="./"><ArrowLeft size={17} />All demos</a>
        <i></i>
      {/if}
      <button class="theme" aria-label={THEME_LABELS[theme]} title={THEME_LABELS[theme]} onclick={cycleTheme}>
        {#if theme === 'light'}<Sun size={17} />{:else if theme === 'dark'}<Moon size={17} />{:else}<Monitor size={17} />{/if}
      </button>
      <i></i>
      <a aria-label="GitHub repository" href={repository} target="_blank" rel="noreferrer">
        <Icon icon={siGithub} size={19} /><span>GitHub <ArrowUpRight size={15} /></span>
      </a>
    </nav>
  </div>
</header>

<div class="wrap content">
  {@render children()}
</div>

<style>
  .wrap { width: min(90%, 1550px); margin: auto; }
  header { border-bottom: 1px solid var(--line); }
  header .wrap { display: flex; align-items: center; justify-content: space-between; }
  header .wrap { height: 84px; }
  nav, nav a, nav button, nav span, .name { display: flex; align-items: center; }
  .name { gap: 10px; font-size: 25px; font-weight: 800; letter-spacing: -.064em; }
  .name:hover { color: inherit; }
  nav { gap: 22px; font-size: 14px; font-weight: 650; }
  nav a, nav button { gap: 9px; padding: 9px 0; }
  nav .theme { padding: 9px 2px; }
  nav span { gap: 5px; }
  nav i { height: 19px; width: 1px; background: var(--line); }
  nav button:hover { color: var(--flame); }
  .content { padding: clamp(30px,4.7vh,68px) 0 45px; }
  @media(max-width: 950px) { .wrap { width: min(91%, 720px); } }
  @media(max-width: 600px) {
    header .wrap { height: 66px; }
    .name { font-size: 21px; gap: 5px; }
    .name img { width: 31px; }
    nav { gap: 12px; font-size: 13px; }
    nav span { display: none; }
    nav i { display: none; }
    .content { padding: 20px 0 32px; }
  }
  @media(max-width: 360px) { nav { gap: 8px; } .name { font-size: 18px; } nav a { gap: 3px; } }
</style>
