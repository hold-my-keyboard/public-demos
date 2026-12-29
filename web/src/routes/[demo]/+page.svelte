<script>
  import Study from '#lib/gallery/Study.svelte';

  let { data } = $props();
</script>

<svelte:head>
  <title>{data.study.title} — Second Pass</title>
  <meta name="description" content={data.study.summary} />
</svelte:head>

{#key data.study.slug}
  <Study study={data.study} />
{/key}
