<script lang="ts">
  import { lookupWord, detectLanguage, showMainWindow } from "$lib/api";
  import type { LookupResult, Language } from "$lib/api";

  type Props = {
    initialQuery?: string;
    compact?: boolean;
  };

  let { initialQuery = "", compact = false }: Props = $props();

  let query = $state(initialQuery);
  let detectedLang = $state<Language>("en");
  let overrideLang = $state<Language | null>(null);
  let result = $state<LookupResult | null>(null);
  let loading = $state(false);
  let aiLoading = $state(false);
  let error = $state<string | null>(null);
  let debounceTimer: ReturnType<typeof setTimeout> | null = null;

  const effectiveLang = $derived(overrideLang ?? detectedLang);
  const LANG_LABELS: Record<Language, string> = { ne: "NE", sa: "SA", en: "EN" };
  const LANG_NAMES: Record<Language, string> = { ne: "Nepali", sa: "Sanskrit", en: "English" };

  $effect(() => {
    if (!query.trim()) { result = null; error = null; return; }
    if (debounceTimer) clearTimeout(debounceTimer);
    debounceTimer = setTimeout(() => runLookup(false), 220);
  });

  $effect(() => {
    if (query.trim()) {
      detectLanguage(query)
        .then((l) => { detectedLang = l; overrideLang = null; })
        .catch(() => {});
    }
  });

  async function runLookup(wantLlm: boolean) {
    if (!query.trim()) return;
    if (wantLlm) { aiLoading = true; } else { loading = true; }
    error = null;
    try {
      result = await lookupWord(query.trim(), wantLlm);
    } catch (e: unknown) {
      error = e instanceof Error ? e.message : String(e);
    } finally {
      loading = false;
      aiLoading = false;
    }
  }

  function setLang(lang: Language) { overrideLang = lang; runLookup(false); }

  export function prefill(text: string) { query = text; overrideLang = null; }
</script>

<div class="panel" class:compact>
  <div class="search-bar">
    <span class="search-icon">
      <svg width="14" height="14" viewBox="0 0 14 14" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"><circle cx="5.5" cy="5.5" r="4"/><line x1="9" y1="9" x2="13" y2="13"/></svg>
    </span>
    <input
      type="search"
      bind:value={query}
      placeholder="Look up a word…"
      autocomplete="off"
      spellcheck="false"
      onkeydown={(e) => e.key === "Enter" && runLookup(false)}
    />
    <div class="lang-badges">
      {#each (["ne", "sa", "en"] as Language[]) as lang}
        <button
          class="badge"
          class:active={effectiveLang === lang}
          onclick={() => setLang(lang)}
          title={LANG_NAMES[lang]}
        >{LANG_LABELS[lang]}</button>
      {/each}
    </div>
  </div>

  <div class="body">
    {#if loading}
      <div class="state-row">
        <span class="spinner"></span>
        <span class="muted">Looking up…</span>
      </div>
    {:else if error}
      <div class="state-row err">{error}</div>
    {:else if result}
      <div class="word-header">
        <span class="word" class:deva={effectiveLang !== "en"}>{result.word}</span>
        <span class="lang-pill muted">{LANG_NAMES[result.source_language]}</span>
      </div>

      <!-- Dictionary section -->
      {#if result.local}
        <div class="section-header">
          <svg width="12" height="12" viewBox="0 0 12 12" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"><rect x="1" y="1" width="10" height="10" rx="1.5"/><line x1="3" y1="4" x2="9" y2="4"/><line x1="3" y1="6.5" x2="9" y2="6.5"/><line x1="3" y1="9" x2="6" y2="9"/></svg>
          Dictionary
        </div>
        <div class="results">
          {#if result.local.ne}
            <div class="result-row">
              <div class="result-lang deva">नेपाली</div>
              <p class="result-text">{result.local.ne}</p>
            </div>
          {/if}
          {#if result.local.en}
            <div class="result-row">
              <div class="result-lang">English</div>
              <p class="result-text">{result.local.en}</p>
            </div>
          {/if}
          {#if result.local.sa}
            <div class="result-row">
              <div class="result-lang deva">संस्कृतम्</div>
              <p class="result-text">{result.local.sa}</p>
            </div>
          {/if}
        </div>
      {:else}
        <div class="not-found muted">Not in dictionary</div>
      {/if}

      <!-- AI section -->
      {#if result.llm}
        {@const aiEntries = [
          { label: "नेपाली",   isDeva: true,  text: result.llm.ne },
          { label: "English",   isDeva: false, text: result.llm.en },
          { label: "संस्कृतम्", isDeva: true,  text: result.llm.sa },
        ]}
        <div class="section-header ai">
          <svg width="12" height="12" viewBox="0 0 12 12" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M6 1v2M6 9v2M1 6h2M9 6h2M2.93 2.93l1.41 1.41M7.66 7.66l1.41 1.41M2.93 9.07l1.41-1.41M7.66 4.34l1.41-1.41"/></svg>
          AI Interpretation
          <span class="ai-source muted">{result.llm_status === "cached" ? "cached" : "from AI"}</span>
        </div>
        <div class="results">
          {#each aiEntries as { label, isDeva, text }}
            {#if text}
              <div class="result-row">
                <div class="result-lang" class:deva={isDeva}>{label}</div>
                <p class="result-text">{text}</p>
              </div>
            {/if}
          {/each}
          {#if result.llm.example}
            <div class="example-row">
              <div class="result-lang">Example</div>
              <p class="result-text deva">{result.llm.example}</p>
            </div>
          {/if}
        </div>

      {:else if result.llm_status === "local_only"}
        <div class="ai-cta">
          <button
            class="ai-btn"
            onclick={() => runLookup(true)}
            disabled={aiLoading}
          >
            {#if aiLoading}
              <span class="spinner-sm"></span>
              Getting AI interpretation…
            {:else}
              <svg width="12" height="12" viewBox="0 0 12 12" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M6 1v2M6 9v2M1 6h2M9 6h2M2.93 2.93l1.41 1.41M7.66 7.66l1.41 1.41M2.93 9.07l1.41-1.41M7.66 4.34l1.41-1.41"/></svg>
              AI Interpretation
            {/if}
          </button>
          <p class="ai-hint muted">Get trilingual definitions + usage example</p>
        </div>

      {:else if result.llm_status === "no_api_key"}
        <div class="ai-cta">
          <div class="ai-locked">
            <svg width="12" height="12" viewBox="0 0 12 12" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"><rect x="2.5" y="5.5" width="7" height="5" rx="1"/><path d="M4 5.5V4a2 2 0 0 1 4 0v1.5"/></svg>
            AI Interpretation
          </div>
          <p class="ai-hint muted">
            Add a free API key in
            <button class="inline-link" onclick={() => showMainWindow().catch(()=>{})}>Settings</button>
            to enable AI lookups.
          </p>
        </div>

      {:else if result.llm_status === "unavailable"}
        <div class="ai-cta">
          <div class="ai-err">AI lookup failed — check API key in Settings</div>
          <button class="ai-btn retry" onclick={() => runLookup(true)} disabled={aiLoading}>
            {aiLoading ? "Retrying…" : "Retry"}
          </button>
        </div>
      {/if}

    {:else if !query.trim()}
      <div class="empty-state">
        <div class="empty-label deva muted">नेपाली · संस्कृतम् · English</div>
        <p class="muted">Type a word to look it up</p>
      </div>
    {/if}
  </div>
</div>

<style>
  .panel { display: flex; flex-direction: column; height: 100%; overflow: hidden; }

  /* ── Search bar ────────────────────────────────────────────────── */
  .search-bar {
    display: flex;
    align-items: center;
    gap: 8px;
    padding: 12px 16px;
    border-bottom: 1px solid var(--border);
    flex-shrink: 0;
  }
  .panel.compact .search-bar {
    padding: 10px 12px;
    background: var(--bg-elev);
  }

  .search-icon { color: var(--fg-muted); display: flex; align-items: center; flex-shrink: 0; }

  input {
    flex: 1;
    border: none;
    background: transparent;
    font-size: 15px;
    outline: none;
    color: var(--fg);
    min-width: 0;
    padding: 0;
  }
  input::placeholder { color: var(--fg-muted); }
  input[type="search"]::-webkit-search-cancel-button { -webkit-appearance: none; display: none; }

  .lang-badges { display: flex; gap: 3px; flex-shrink: 0; }
  .badge {
    font-size: 10px; font-weight: 700; padding: 3px 6px;
    border-radius: 4px; border: 1px solid var(--border);
    background: var(--bg-elev); color: var(--fg-muted); cursor: pointer;
    transition: background 0.1s, color 0.1s, border-color 0.1s;
  }
  .badge:hover { border-color: var(--accent); color: var(--fg); }
  .badge.active { background: var(--accent); color: var(--accent-fg); border-color: transparent; }

  /* ── Body ──────────────────────────────────────────────────────── */
  .body { flex: 1; overflow-y: auto; display: flex; flex-direction: column; }

  .state-row {
    display: flex; align-items: center; gap: 10px;
    padding: 20px 16px; font-size: 13px; color: var(--fg-muted);
  }
  .state-row.err { color: #c0392b; }

  .empty-state {
    flex: 1; display: flex; flex-direction: column;
    align-items: center; justify-content: center; gap: 6px;
    padding: 40px 20px;
  }
  .empty-label { font-size: 15px; }
  .empty-state p { margin: 0; font-size: 13px; }

  /* ── Word header ───────────────────────────────────────────────── */
  .word-header {
    display: flex; align-items: baseline; gap: 10px;
    padding: 14px 16px 8px;
  }
  .word {
    font-size: 22px; font-weight: 700;
    letter-spacing: -0.01em; color: var(--fg);
  }
  .lang-pill {
    font-size: 11px; font-weight: 600;
    text-transform: uppercase; letter-spacing: 0.06em;
  }

  /* ── Section headers ───────────────────────────────────────────── */
  .section-header {
    display: flex; align-items: center; gap: 5px;
    padding: 6px 16px 4px;
    font-size: 10px; font-weight: 700;
    text-transform: uppercase; letter-spacing: 0.07em;
    color: var(--fg-muted);
  }
  .section-header.ai { color: var(--accent); }
  .ai-source {
    margin-left: auto;
    font-size: 9px; font-weight: 600;
    text-transform: none; letter-spacing: 0;
  }

  /* ── Results ───────────────────────────────────────────────────── */
  .results { display: flex; flex-direction: column; padding: 0 16px; }

  .result-row {
    padding: 8px 0;
    border-bottom: 1px solid var(--border);
  }
  .result-row:last-child { border-bottom: none; }

  .not-found {
    padding: 8px 16px 4px;
    font-size: 13px; font-style: italic;
  }

  .example-row {
    margin: 4px 0;
    padding: 8px 12px;
    background: var(--bg-elev);
    border-radius: var(--radius-sm);
  }

  .result-lang {
    font-size: 10px; font-weight: 700;
    text-transform: uppercase; letter-spacing: 0.07em;
    color: var(--fg-muted); margin-bottom: 4px;
  }
  .result-text { margin: 0; font-size: 14px; line-height: 1.6; }

  /* ── AI call-to-action ─────────────────────────────────────────── */
  .ai-cta {
    padding: 10px 16px 14px;
    display: flex; flex-direction: column; gap: 6px;
    border-top: 1px solid var(--border);
    margin-top: 4px;
  }

  .ai-btn {
    display: inline-flex; align-items: center; gap: 6px;
    padding: 7px 14px;
    border: 1.5px solid var(--accent);
    background: transparent;
    color: var(--accent);
    border-radius: var(--radius-sm);
    font-size: 12px; font-weight: 600;
    cursor: pointer;
    transition: background 0.1s, color 0.1s;
    align-self: flex-start;
  }
  .ai-btn:hover:not(:disabled) { background: var(--accent); color: var(--accent-fg); }
  .ai-btn:disabled { opacity: 0.6; cursor: default; }
  .ai-btn.retry { border-color: var(--fg-muted); color: var(--fg-muted); }
  .ai-btn.retry:hover:not(:disabled) { background: var(--bg-hover); color: var(--fg); }

  .ai-hint { margin: 0; font-size: 11px; line-height: 1.5; }

  .ai-locked {
    display: inline-flex; align-items: center; gap: 5px;
    font-size: 12px; font-weight: 600; color: var(--fg-muted);
  }

  .ai-err {
    font-size: 12px; color: #c0392b;
  }

  .inline-link {
    background: none; border: none; padding: 0;
    color: var(--accent); font-size: inherit;
    cursor: pointer; text-decoration: underline;
    font-weight: 600;
  }

  /* ── Spinners ──────────────────────────────────────────────────── */
  .spinner {
    width: 14px; height: 14px; flex-shrink: 0;
    border: 2px solid var(--border); border-top-color: var(--accent);
    border-radius: 50%; animation: spin 0.6s linear infinite;
  }
  .spinner-sm {
    width: 11px; height: 11px; flex-shrink: 0;
    border: 1.5px solid currentColor; border-top-color: transparent;
    border-radius: 50%; animation: spin 0.6s linear infinite;
    display: inline-block;
  }
  @keyframes spin { to { transform: rotate(360deg); } }
</style>
