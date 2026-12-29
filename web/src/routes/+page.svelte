<script>
  import '@fontsource-variable/manrope';
  import '@fontsource/ibm-plex-mono/latin-500.css';
  import '#lib/styles/base.css';
  import { onMount } from 'svelte';
  import { ArrowUpRight, LayoutGrid, Monitor, Moon, Sun, X } from '@lucide/svelte';
  import { siGithub } from 'simple-icons';
  import { page } from '$app/state';
  import { studies, repository } from '#lib/studies/catalogue.js';
  import Study from '#lib/gallery/Study.svelte';
  import Icon from '#lib/gallery/Icon.svelte';

  const THEME_KEY = 'second-pass-theme';
  const THEME_LABELS = { system: 'Theme: OS default', light: 'Theme: Light', dark: 'Theme: Dark' };

  let listing;
  let index = $state(0);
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

  $effect(() => {
    const slug = page.url.searchParams.get('demo');
    index = Math.max(0, studies.findIndex(entry => entry.slug === slug));
  });
  let study = $derived(studies[index]);
</script>

<svelte:head>
  <title>{study.title} — Second Pass</title>
  <meta name="description" content="A gallery of projects found online and rebuilt from scratch at Hold My Keyboard. Compare the results and explore the process." />
</svelte:head>

<header>
  <div class="wrap">
    <a class="name" href="./"><img src="./mark.svg" width="37" height="37" alt="" />Second Pass</a>
    <nav>
      <button onclick={() => listing.showModal()}><LayoutGrid size={17} />All demos</button>
      <i></i>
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
  {#key study.slug}
    <Study {study} number={index+1} />
  {/key}
</div>

<dialog bind:this={listing} aria-label="All demos" onclick={event => { if (event.target === listing) listing.close(); }}>
  <div class="heading"><h2>All demos</h2><button aria-label="Close all demos" onclick={() => listing.close()}><X /></button></div>
  <p>Things found online, rebuilt by Hold My Keyboard. Compare each attempt with its starting point.</p>
  {#each studies as entry, i}
    <a class="entry" href={'./?demo=' + entry.slug} onclick={() => listing.close()}>
      <img src={entry.poster} alt="" width="72" height="72" />
      <div><small>DEMO {String(i+1).padStart(3,'0')}</small><strong>{entry.title}</strong></div>
      <ArrowUpRight />
    </a>
  {/each}
</dialog>

<style>
  .wrap { width: min(90%, 1550px); margin: auto; }
  header { border-bottom: 1px solid var(--line); }
  header .wrap, .heading { display: flex; align-items: center; justify-content: space-between; }
  header .wrap { height: 84px; }
  nav, nav a, nav button, nav span, .name, .entry { display: flex; align-items: center; }
  .name { gap: 10px; font-size: 25px; font-weight: 800; letter-spacing: -.064em; }
  .name:hover { color: inherit; }
  nav { gap: 22px; font-size: 14px; font-weight: 650; }
  nav a, nav button { gap: 9px; padding: 9px 0; }
  nav .theme { padding: 9px 2px; }
  nav span { gap: 5px; }
  nav i { height: 19px; width: 1px; background: var(--line); }
  nav button:hover { color: var(--flame); }
  .content { padding: clamp(30px,4.7vh,68px) 0 45px; }
  dialog { width: min(92vw, 480px); border: 1px solid var(--line); border-radius: 18px; padding: 26px; background: var(--surface); color: var(--ink); }
  h2 { margin: 0; letter-spacing: -.05em; }
  p { line-height: 1.55; color: var(--muted); font-size: 15px; }
  .entry { border-top: 1px solid var(--line); gap: 15px; padding-top: 20px; }
  .entry img { border-radius: 8px; background: #888; }
  .entry div { flex: 1; }
  small { color: var(--flame); font: 500 12px var(--mono); }
  strong { display: block; font-size: 20px; letter-spacing: -.04em; margin-top: 4px; }
  @media(max-width: 950px) { .wrap { width: min(91%, 720px); } }
  @media(max-width: 600px) {
    header .wrap { height: 66px; }
    .name { font-size: 21px; gap: 5px; }
    .name img { width: 31px; }
    nav { gap: 12px; font-size: 13px; }
    nav span { display: none; }
    .content { padding: 20px 0 32px; }
  }
</style>
