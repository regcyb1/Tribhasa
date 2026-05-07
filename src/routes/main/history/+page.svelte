<script lang="ts">
  import { onMount } from "svelte";
  import { getHistory, clearHistory } from "$lib/api";
  import type { HistoryEntry } from "$lib/api";

  let entries = $state<HistoryEntry[]>([]);
  let loading = $state(true);

  const LANG: Record<string, string> = { ne: "Nepali", sa: "Sanskrit", en: "English" };
  const LANG_SHORT: Record<string, string> = { ne: "NE", sa: "SA", en: "EN" };

  onMount(async () => {
    entries = await getHistory(200).catch(() => []);
    loading = false;
  });

  async function handleClear() {
    await clearHistory();
    entries = [];
  }

  function formatDate(ts: number) {
    const d = new Date(ts * 1000);
    const now = new Date();
    const isToday = d.toDateString() === now.toDateString();
    if (isToday) return d.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
    return d.toLocaleDateString([], { month: "short", day: "numeric" });
  }
</script>

<div class="page">
  <div class="page-header">
    <h2>History</h2>
    {#if entries.length > 0}
      <button class="clear-btn" onclick={handleClear}>Clear all</button>
    {/if}
  </div>

  {#if loading}
    <p class="muted pad">Loading…</p>
  {:else if entries.length === 0}
    <div class="empty">
      <svg width="32" height="32" viewBox="0 0 32 32" fill="none" stroke="currentColor" stroke-width="1.2" stroke-linecap="round" stroke-linejoin="round" class="muted"><circle cx="16" cy="16" r="12"/><polyline points="16,10 16,16 20,20"/></svg>
      <p class="muted">No lookups yet.<br>Search for a word to get started.</p>
    </div>
  {:else}
    <div class="count muted pad">{entries.length} lookup{entries.length !== 1 ? "s" : ""}</div>
    <ul>
      {#each entries as e (e.id)}
        <li>
          <span class="word" class:deva={e.source_language !== "en"}>{e.word}</span>
          <span class="lang-badge">{LANG_SHORT[e.source_language] ?? e.source_language}</span>
          <span class="date muted" title={LANG[e.source_language]}>{formatDate(e.looked_up_at)}</span>
        </li>
      {/each}
    </ul>
  {/if}
</div>

<style>
  .page {
    display: flex;
    flex-direction: column;
    height: 100%;
    overflow: hidden;
  }

  .page-header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 20px 20px 16px;
    border-bottom: 1px solid var(--border);
    flex-shrink: 0;
  }
  h2 {
    margin: 0;
    font-size: 16px;
    font-weight: 700;
    letter-spacing: -0.01em;
  }

  .clear-btn {
    font-size: 12px;
    color: #c0392b;
    border-color: transparent;
    background: transparent;
    padding: 4px 8px;
  }
  .clear-btn:hover { background: rgba(192,57,43,0.08); }

  .pad { padding: 12px 20px; }

  .count { font-size: 12px; }

  ul {
    flex: 1;
    list-style: none;
    margin: 0;
    padding: 4px 12px;
    overflow-y: auto;
    display: flex;
    flex-direction: column;
    gap: 1px;
  }

  li {
    display: flex;
    align-items: center;
    gap: 10px;
    padding: 9px 8px;
    border-radius: var(--radius-sm);
    transition: background 0.1s;
    cursor: default;
  }
  li:hover { background: var(--bg-hover); }

  .word {
    font-size: 14px;
    font-weight: 500;
    flex-shrink: 0;
    min-width: 0;
  }

  .lang-badge {
    font-size: 9px;
    font-weight: 700;
    padding: 2px 5px;
    border-radius: 3px;
    background: var(--bg-elev);
    border: 1px solid var(--border);
    color: var(--fg-muted);
    letter-spacing: 0.04em;
    flex-shrink: 0;
  }

  .date {
    font-size: 11px;
    margin-left: auto;
    flex-shrink: 0;
  }

  .empty {
    flex: 1;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    gap: 12px;
    padding: 40px 20px;
    text-align: center;
  }
  .empty p { margin: 0; font-size: 13px; line-height: 1.6; }
</style>
