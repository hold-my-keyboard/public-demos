<script>
  import { Plus, ArrowUpRight, Download, Expand, X, Minus } from '@lucide/svelte';
  import { repository } from '#lib/studies/catalogue.js';
  import Icon from './Icon.svelte';
  import Viewer from '#lib/viewer/Viewer.svelte';

  let { study, number } = $props();
  let stats = $state();
  let lightbox;
  let workflow = $state(false);
  let details = $state(false);
</script>

<main>
  <section aria-label="Interactive comparison">
    <Viewer {study} updateStats={value => stats = value} />
  </section>
  <article>
    <div class="eyebrow"><span>Demo {String(number).padStart(3, '0')}</span><b>/</b>{study.category}</div>
    <h1>{study.title}</h1>
    <p class="intro">{study.introduction}</p>
    <ul class="stack" aria-label="Tools">
      {#each study.tools as tool}
        <li><Icon icon={tool} color={tool.title === 'Three.js' ? 'currentColor' : '#' + tool.hex} size={16} />{tool.title}</li>
      {/each}
    </ul>
    <div class="source">
      <div class="label">
        <h2>Original post</h2>
        {#if study.post}
          <a href={study.post.url} target="_blank" rel="noopener noreferrer">
            {#if study.post.icon}<Icon icon={study.post.icon} size={16} color={'#' + study.post.icon.hex} />{/if}
            {study.post.label} <ArrowUpRight size={15} />
          </a>
        {/if}
      </div>
      <button class="board" aria-label="Enlarge original post" onclick={() => lightbox.showModal()}>
        <img src={study.board} alt={study.boardAlt} width={study.crop.width} height={study.crop.height} />
        <i><Expand size={15} /></i>
      </button>
      <div class="caption">
        <span>{study.source}</span>
        {#if study.post?.author}<span>Posted by {study.post.author}</span>{/if}
      </div>
    </div>
    <details bind:open={workflow}>
      <summary>Workflow {#if workflow}<Minus />{:else}<Plus />{/if}</summary>
      <ol>
        {#each study.steps as step}
          <li><strong>{step[0]}</strong><p>{step[1]}</p></li>
        {/each}
      </ol>
      <a href={repository + '/tree/main/studio/' + study.slug} target="_blank" rel="noreferrer">Explore the Python source <ArrowUpRight size={16} /></a>
    </details>
    <details bind:open={details}>
      <summary>Model details {#if details}<Minus />{:else}<Plus />{/if}</summary>
      {#if stats}
        <dl>
          <dt>Triangles</dt><dd>{stats.triangles.toLocaleString('en-US')}</dd>
          <dt>Materials</dt><dd>{stats.materials}</dd>
          <dt>Height including hair and boots</dt><dd>{Math.round(stats.height)} cm</dd>
        </dl>
      {/if}
      <p>Static mesh · glTF 2.0 · Draco compression</p>
      <p>The GLB includes baked skin, hair and garment materials. The viewer adds a light rig and the camera projection. The character has no animation rig.</p>
      <div class="files">
        <a href={study.model} download><Download size={16} /> Download GLB</a>
        <a href={repository + '/blob/main/studio/' + study.slug + '/scenes/' + study.slug + '.blend'} target="_blank" rel="noreferrer">Blender scene <ArrowUpRight size={16} /></a>
      </div>
    </details>
  </article>
</main>
<dialog bind:this={lightbox} aria-label="Original reference board" onclick={event => { if (event.target === lightbox) lightbox.close(); }}>
  <img src={study.board} alt={study.boardAlt} />
  <button onclick={() => lightbox.close()} aria-label="Close original"><X /></button>
</dialog>

<style>
  main { display: grid; grid-template-columns: minmax(0, 1.58fr) minmax(360px, 1fr); gap: clamp(44px,5.4vw,96px); align-items: start; }
  section { position: sticky; top: 32px; }
  article { padding-top: 15px; max-width: 540px; }
  .eyebrow { font: 500 12px var(--mono); display: flex; align-items: center; gap: 15px; text-transform: uppercase; letter-spacing: .075em; color: var(--eyebrow); }
  .eyebrow span { color: var(--flame); display: flex; gap: 10px; align-items: center; }
  .eyebrow span::before { content: ''; width: 24px; height: 2px; background: currentColor; }
  .eyebrow b { font-weight: 400; color: var(--slash); }
  h1 { font-size: clamp(50px, 4.75vw, 82px); margin: 17px 0; line-height: 1.07; letter-spacing: -.066em; font-weight: 750; }
  p { color: var(--muted); font-size: 15px; line-height: 1.6; margin: 6px 0 12px; }
  .intro { font-size: clamp(16px,1.19vw,20px); line-height: 1.62; margin: 0; letter-spacing: -.012em; }
  .stack { display: flex; gap: 9px; padding: 0; margin: 23px 0 31px; flex-wrap: wrap; }
  .stack li { display: flex; gap: 8px; align-items: center; border-radius: 7px; font-size: 13px; font-weight: 650; background: var(--pill); padding: 7px 11px; }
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
  dl { display: grid; grid-template-columns: 1fr auto; gap: 10px; font-size: 14px; margin-top: 0; }
  dd { font: 500 14px var(--mono); text-align: right; }
  .files { display: flex; gap: 24px; flex-wrap: wrap; }
  a { display: inline-flex; align-items: center; gap: 7px; font-weight: 700; font-size: 14px; margin: 9px 0 23px; }
  dialog { background: none; border: 0; max-width: 94vw; padding: 0; overflow: visible; }
  dialog img { width: min(94vw,1664px,164vh); height: auto; display: block; border-radius: 14px; }
  dialog button { top: -45px; right: 0; background: #202121; width: 40px; height: 40px; }
  @media (max-width: 950px) { main { display: block; } section { position: relative; top: 0; } article { max-width: none; padding-top: 32px; } }
  @media (max-width: 600px) { h1 { margin: 14px 0; } .stack { gap: 7px; } .stack li { padding: 7px 9px; } }
</style>
