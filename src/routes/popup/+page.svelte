<script lang="ts">
  import { onMount, onDestroy } from "svelte";
  import { listen, type UnlistenFn } from "@tauri-apps/api/event";
  import { hidePopup } from "$lib/api";
  import LookupPanel from "$lib/components/LookupPanel.svelte";

  let panel: LookupPanel | undefined = $state();
  let unlisten: UnlistenFn | null = null;

  onMount(async () => {
    unlisten = await listen<string>("popup:prefill", (e) => {
      panel?.prefill(e.payload);
    });
  });

  onDestroy(() => unlisten?.());

  function onKeyDown(e: KeyboardEvent) {
    if (e.key === "Escape") {
      e.preventDefault();
      hidePopup().catch(() => {});
    }
  }
</script>

<svelte:window onkeydown={onKeyDown} />

<div class="shell">
  <div class="titlebar">
    <span class="title">Tribhasha <span class="deva muted">त्रिभाषा</span></span>
    <button class="close-btn" onclick={() => hidePopup().catch(() => {})} title="Close (Esc)">
      <svg width="10" height="10" viewBox="0 0 10 10" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round">
        <line x1="1" y1="1" x2="9" y2="9"/>
        <line x1="9" y1="1" x2="1" y2="9"/>
      </svg>
    </button>
  </div>
  <div class="panel-wrap">
    <LookupPanel bind:this={panel} compact={true} />
  </div>
</div>

<style>
  .shell {
    height: 100vh;
    width: 100vw;
    display: flex;
    flex-direction: column;
    background: var(--bg);
    border-radius: var(--radius);
    border: 1px solid var(--border);
    box-shadow: var(--shadow);
    overflow: hidden;
  }

  .titlebar {
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 8px 10px 8px 14px;
    background: var(--bg-elev);
    border-bottom: 1px solid var(--border);
    flex-shrink: 0;
    -webkit-app-region: drag;
  }

  .title {
    font-size: 12px;
    font-weight: 600;
    color: var(--fg);
    -webkit-app-region: drag;
  }
  .title .deva {
    font-size: 11px;
    margin-left: 4px;
  }

  .close-btn {
    -webkit-app-region: no-drag;
    display: flex;
    align-items: center;
    justify-content: center;
    width: 22px;
    height: 22px;
    padding: 0;
    border: none;
    background: transparent;
    border-radius: 4px;
    color: var(--fg-muted);
    cursor: pointer;
    transition: background 0.1s, color 0.1s;
  }
  .close-btn:hover {
    background: var(--bg-hover);
    color: var(--fg);
  }

  .panel-wrap {
    flex: 1;
    overflow: hidden;
    display: flex;
    flex-direction: column;
  }
</style>
