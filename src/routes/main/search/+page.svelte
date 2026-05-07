<script lang="ts">
  import LookupPanel from "$lib/components/LookupPanel.svelte";
</script>

<div class="wrap">
  <LookupPanel compact={false} />
</div>

<style>
  .wrap {
    height: 100%;
    display: flex;
    flex-direction: column;
  }
</style>
