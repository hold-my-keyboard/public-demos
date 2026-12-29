<script>
  let { icon, size = 18, color = 'currentColor' } = $props();
</script>
<svg width={size} height={size} viewBox="0 0 24 24" fill={color} aria-hidden="true">
  <path d={icon.path} />
</svg>
