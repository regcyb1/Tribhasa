<script lang="ts">
  import { onMount } from "svelte";
  import { applyTheme } from "$lib/stores/theme";
  import "../app.css";

  let { children } = $props();

  onMount(() => { applyTheme(); });
</script>

{@render children()}
