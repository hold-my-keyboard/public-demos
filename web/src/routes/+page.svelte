<script>
  import { onMount } from 'svelte';
  import { goto } from '$app/navigation';
  import { studies } from '#lib/studies/catalogue.js';
  import DemoCard from '#lib/gallery/DemoCard.svelte';

  onMount(() => {
    const legacy = new URLSearchParams(location.search).get('demo');
    if (studies.some(study => study.slug === legacy)) goto('./' + legacy, { replaceState: true });
  });
</script>

<svelte:head>
  <title>Demo gallery — Second Pass</title>
  <meta name="description" content="Hold My Keyboard revisits projects shared online. Try the rebuilds and compare each one with its starting point." />
</svelte:head>

<main>
  <h1>Demo gallery<span>.</span></h1>
  <p>Projects found online, rebuilt by Hold My Keyboard. Try each one and compare the results.</p>
  <section aria-label="All demos">
    {#each studies as study (study.slug)}
      <DemoCard {study} />
    {/each}
  </section>
</main>

<style>
  main { max-width: 1260px; margin: clamp(10px, 2.7vh, 44px) auto 0; }
  h1 { font-size: clamp(48px, 5.4vw, 88px); letter-spacing: -.068em; line-height: 1.04; margin: 0; font-weight: 770; }
  span { color: var(--flame); }
  p { color: var(--muted); font-size: clamp(16px,1.28vw,21px); margin: 17px 0 clamp(30px,4.6vh,55px); line-height: 1.55; }
  section { display: grid; grid-template-columns: repeat(2,minmax(0,1fr)); gap: 28px; }
  section :global(a:only-child) { grid-column: 1/-1; }
  @media(max-width:950px) { section { grid-template-columns: 1fr; } }
  @media(max-width:600px) { p { margin: 12px 0 23px; } }
</style>
