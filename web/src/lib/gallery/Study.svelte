<script>
  import { Plus, ArrowUpRight, Expand, X, Minus } from '@lucide/svelte';
  import { repository } from '#lib/studies/catalogue.js';
  import { siReddit } from 'simple-icons';
  import Icon from './Icon.svelte';
  import ToolList from './ToolList.svelte';
  import StudyMeta from './StudyMeta.svelte';

  let { study } = $props();
  const viewers = import.meta.glob('../experiences/*/Viewer.svelte', { eager: true, import: 'default' });
  const panels = import.meta.glob('../experiences/*/Details.svelte', { eager: true, import: 'default' });
  let kind = $derived(study.experience?.type);
  let Viewer = $derived(viewers['../experiences/' + kind + '/Viewer.svelte']);
  let Details = $derived(panels['../experiences/' + kind + '/Details.svelte']);
  let stats = $state();
  let lightbox = $state();
  let workflow = $state(false);
  let details = $state(false);
</script>

<main class={{ wide: study.experience?.layout === 'wide' }}>
  <section aria-label="Demo viewer">
    {#if Viewer}
      <Viewer entry={study} updateStats={value => stats = value} />
    {:else if kind === 'embed'}
      <iframe title={study.title} src={study.assets + study.experience.file} sandbox="allow-scripts" allowfullscreen></iframe>
    {:else}
      <img src={study.poster} alt={study.title} />
    {/if}
  </section>
  <article>
    <header>
      <StudyMeta {study} />
      <h1>{study.title}</h1>
      <p class="intro">{study.introduction ?? study.summary}</p>
      <ToolList tools={study.tools} />
    </header>
    <div>
    {#if study.board || study.post}
    <div class="source">
      <div class="label">
        <h2>Original post</h2>
        {#if study.post}
          <a href={study.post.url} target="_blank" rel="noopener noreferrer">
            {#if study.post.url.startsWith('https://www.reddit.com/')}<Icon icon={siReddit} size={16} color={'#' + siReddit.hex} />{/if}
            {study.post.label} <ArrowUpRight size={15} />
          </a>
        {/if}
      </div>
      {#if study.board}
      <button class="board" aria-label="Enlarge original post" onclick={() => lightbox.showModal()}>
        <img src={study.board} alt={study.boardAlt} width={study.experience?.crop?.width} height={study.experience?.crop?.height} />
        <i><Expand size={15} /></i>
      </button>
      {/if}
      <div class="caption">
        <span>{study.source}</span>
        {#if study.post?.author}<span>Posted by {study.post.author}</span>{/if}
      </div>
    </div>
    {/if}
    {#if study.steps?.length}
    <details bind:open={workflow}>
      <summary>Workflow {#if workflow}<Minus />{:else}<Plus />{/if}</summary>
      <ol>
        {#each study.steps as step}
          <li><strong>{step[0]}</strong><p>{step[1]}</p></li>
        {/each}
      </ol>
      <div class="workflow-links">
        {#if study.buildNotes}
          <a href={repository + '/' + study.buildNotes} target="_blank" rel="noreferrer">Full build notes <ArrowUpRight size={16} /></a>
        {/if}
        {#if study.code}
          <a href={repository + '/' + study.code.path} target="_blank" rel="noreferrer">{study.code.label} <ArrowUpRight size={16} /></a>
        {/if}
      </div>
    </details>
    {/if}
    {#if Details}
    <details bind:open={details}>
      <summary>{study.experience.details ?? 'Details'} {#if details}<Minus />{:else}<Plus />{/if}</summary>
      <Details {study} {stats} />
    </details>
    {/if}
    </div>
  </article>
</main>
{#if study.board}
<dialog bind:this={lightbox} aria-label="Original reference board" onclick={event => { if (event.target === lightbox) lightbox.close(); }}>
  <img src={study.board} alt={study.boardAlt} />
  <button onclick={() => lightbox.close()} aria-label="Close original"><X /></button>
</dialog>
{/if}

<style>
  main { display: grid; grid-template-columns: minmax(0, 1.58fr) minmax(360px, 1fr); gap: clamp(44px,5.4vw,96px); align-items: start; }
  section { position: sticky; top: 32px; }
  article { padding-top: 15px; max-width: 540px; }
  /* A wide demo takes the full width, with its text in two columns underneath. */
  .wide { display: block; }
  .wide section { position: relative; top: 0; }
  .wide article { max-width: none; padding-top: 44px; display: grid; grid-template-columns: minmax(0, 1.1fr) minmax(0, 1fr); gap: clamp(36px, 6vw, 110px); align-items: start; }
  .wide header { max-width: 620px; }
  .wide h1 { font-size: clamp(44px, 4.4vw, 74px); }
  section > img, iframe { width: 100%; border: 0; border-radius: 16px; }
  iframe { height: min(76svh, 820px); }
  h1 { font-size: clamp(50px, 4.75vw, 82px); margin: 17px 0; line-height: 1.07; letter-spacing: -.066em; font-weight: 750; }
  p { color: var(--muted); font-size: 15px; line-height: 1.6; margin: 6px 0 12px; }
  .intro { font-size: clamp(16px,1.19vw,20px); line-height: 1.62; margin: 0; letter-spacing: -.012em; }
  .source, details { border-top: 1px solid var(--line); }
  .source { padding: 24px 0; }
  h2, summary { margin: 0; font-size: 18px; font-weight: 720; letter-spacing: -.035em; }
  .label, summary { display: flex; align-items: center; justify-content: space-between; }
  .label { margin-bottom: 14px; }
  .label a { margin: 0; gap: 6px; font-size: 13px; font-weight: 650; }
  .board { width: 100%; border-radius: 10px; overflow: hidden; display: block; position: relative; background: #101c2b; }
  .board img { width: 100%; height: auto; display: block; transition: transform .2s ease; }
  .board:hover img { transform: scale(1.02); }
  .board i, dialog button { position: absolute; display: grid; place-items: center; background: #20252dba; border: 1px solid #ffffff45; width: 32px; height: 32px; right: 11px; bottom: 10px; color: white; border-radius: 50%; }
  .caption { display: flex; flex-wrap: wrap; justify-content: space-between; gap: 4px 12px; margin-top: 10px; font-size: 13px; color: var(--muted-2); }
  details { padding: 0; }
  details:last-child { border-bottom: 1px solid var(--line); }
  summary { list-style: none; padding: 20px 0; cursor: pointer; }
  summary::-webkit-details-marker { display: none; }
  summary :global(svg) { width: 19px; }
  summary:hover { color: var(--flame); }
  ol { padding: 0 0 0 24px; margin: 0; }
  ol li { padding-left: 7px; }
  ol li::marker { font: 500 13px var(--mono); color: var(--flame); }
  .workflow-links { display: flex; gap: 0 22px; flex-wrap: wrap; }
  a { display: inline-flex; align-items: center; gap: 7px; font-weight: 700; font-size: 14px; margin: 9px 0 23px; }
  dialog { background: none; border: 0; max-width: 94vw; padding: 0; overflow: visible; }
  dialog img { width: min(94vw,1664px,164vh); height: auto; display: block; border-radius: 14px; }
  dialog button { top: -45px; right: 0; background: #202121; width: 40px; height: 40px; }
  @media (max-width: 950px) { main { display: block; } section { position: relative; top: 0; } article { max-width: none; padding-top: 32px; } .wide article { display: block; padding-top: 32px; } }
  @media (max-width: 600px) { h1 { margin: 14px 0; } }
</style>
