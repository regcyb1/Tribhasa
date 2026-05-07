<script lang="ts">
  import { onMount } from "svelte";
  import { getSettings, updateSettings, setApiKey } from "$lib/api";
  import { applyTheme } from "$lib/stores/theme";
  import type { Settings } from "$lib/api";

  let settings = $state<Settings | null>(null);
  let apiKey = $state("");
  let saving = $state(false);
  let saved = $state(false);
  let error = $state("");
  let showKey = $state(false);

  onMount(async () => {
    settings = await getSettings().catch(() => null);
  });

  async function save() {
    if (!settings) return;
    saving = true; error = "";
    try {
      if (apiKey.trim()) {
        await setApiKey(settings.provider, apiKey.trim());
        apiKey = "";
      }
      await updateSettings(settings);
      applyTheme(settings.theme as "system" | "light" | "dark");
      // Refresh from Rust to get accurate has_api_key from keychain
      settings = await getSettings();
      saved = true;
      setTimeout(() => (saved = false), 2000);
    } catch (e: unknown) {
      error = e instanceof Error ? e.message : String(e);
    } finally {
      saving = false;
    }
  }
</script>

<div class="page">
  <div class="page-header">
    <h2>Settings</h2>
  </div>

  {#if !settings}
    <div class="loading muted">Loading…</div>
  {:else}
    <form onsubmit={(e) => { e.preventDefault(); save(); }}>

      <section class="section">
        <div class="section-label">AI Provider</div>
        <p class="hint muted" style="margin:0 0 10px;">Without a key, the built-in dictionary always works for free. Add a key to get AI-enriched definitions.</p>
        <div class="provider-grid">
          <label class="provider-card" class:selected={settings.provider === "openrouter"}>
            <input type="radio" bind:group={settings.provider} value="openrouter" />
            <div class="provider-top">
              <div class="provider-name">OpenRouter</div>
              <span class="cost-badge free">Free</span>
            </div>
            <div class="provider-model muted">Llama 3.1 8B · free tier</div>
          </label>
          <label class="provider-card" class:selected={settings.provider === "huggingface"}>
            <input type="radio" bind:group={settings.provider} value="huggingface" />
            <div class="provider-top">
              <div class="provider-name">Hugging Face</div>
              <span class="cost-badge free">Free</span>
            </div>
            <div class="provider-model muted">Zephyr 7B · free tier</div>
          </label>
          <label class="provider-card" class:selected={settings.provider === "anthropic"}>
            <input type="radio" bind:group={settings.provider} value="anthropic" />
            <div class="provider-top">
              <div class="provider-name">Anthropic</div>
              <span class="cost-badge paid">Paid</span>
            </div>
            <div class="provider-model muted">Claude Sonnet 4.6</div>
          </label>
          <label class="provider-card" class:selected={settings.provider === "openai"}>
            <input type="radio" bind:group={settings.provider} value="openai" />
            <div class="provider-top">
              <div class="provider-name">OpenAI</div>
              <span class="cost-badge paid">Paid</span>
            </div>
            <div class="provider-model muted">GPT-4o mini</div>
          </label>
        </div>
        <p class="hint muted" style="margin:8px 0 0;">
          Get free keys:
          <a href="https://openrouter.ai/keys" target="_blank" rel="noreferrer">openrouter.ai</a>
          ·
          <a href="https://huggingface.co/settings/tokens" target="_blank" rel="noreferrer">huggingface.co</a>
        </p>
      </section>

      <section class="section">
        <div class="section-label">
          API Key
          {#if settings.has_api_key}
            <span class="badge ok">Stored in Keychain</span>
          {:else}
            <span class="badge warn">Not set</span>
          {/if}
        </div>
        <div class="key-row">
          <input
            type={showKey ? "text" : "password"}
            bind:value={apiKey}
            placeholder={settings.has_api_key ? "Enter new key to replace…" : "Paste API key…"}
            autocomplete="off"
            class="key-input"
          />
          <button type="button" class="icon-btn" onclick={() => (showKey = !showKey)} title={showKey ? "Hide" : "Show key"}>
            {#if showKey}
              <svg width="14" height="14" viewBox="0 0 14 14" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"><path d="M1 7s2.5-4 6-4 6 4 6 4-2.5 4-6 4-6-4-6-4z"/><circle cx="7" cy="7" r="1.5"/><line x1="2" y1="2" x2="12" y2="12"/></svg>
            {:else}
              <svg width="14" height="14" viewBox="0 0 14 14" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"><path d="M1 7s2.5-4 6-4 6 4 6 4-2.5 4-6 4-6-4-6-4z"/><circle cx="7" cy="7" r="1.5"/></svg>
            {/if}
          </button>
        </div>
        <p class="hint muted">Stored in OS keychain — never written to disk.</p>
      </section>

      <section class="section">
        <div class="section-label">Theme</div>
        <div class="theme-grid">
          {#each [["system","System"],["light","Light"],["dark","Dark"]] as [val, label]}
            <label class="theme-card" class:selected={settings.theme === val}>
              <input type="radio" bind:group={settings.theme} value={val} />
              {label}
            </label>
          {/each}
        </div>
      </section>

      <section class="section">
        <div class="section-label">Global Hotkey</div>
        <input type="text" bind:value={settings.hotkey} class="mono" />
        <p class="hint muted">Default: CmdOrCtrl+Shift+D — restart app to apply changes.</p>
      </section>

      <section class="section">
        <div class="section-label">Startup</div>
        <label class="toggle-row">
          <input type="checkbox" bind:checked={settings.launch_on_startup} />
          <span>Launch Tribhasha on login</span>
        </label>
      </section>

      {#if error}
        <div class="error-msg">{error}</div>
      {/if}

      <div class="actions">
        <button type="submit" class="primary" disabled={saving}>
          {saving ? "Saving…" : "Save Settings"}
        </button>
        {#if saved}<span class="saved-note muted">Saved</span>{/if}
      </div>

    </form>
  {/if}
</div>

<style>
  .page {
    display: flex;
    flex-direction: column;
    height: 100%;
    overflow-y: auto;
  }

  .page-header {
    padding: 20px 24px 16px;
    border-bottom: 1px solid var(--border);
  }
  h2 {
    margin: 0;
    font-size: 16px;
    font-weight: 700;
    letter-spacing: -0.01em;
  }

  .loading { padding: 24px; }

  form { padding: 0 24px 32px; }

  .section {
    padding: 18px 0;
    border-bottom: 1px solid var(--border);
  }
  .section:last-of-type { border-bottom: none; }

  .section-label {
    font-size: 11px;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.07em;
    color: var(--fg-muted);
    margin-bottom: 10px;
    display: flex;
    align-items: center;
    gap: 8px;
  }

  .badge {
    font-size: 10px;
    font-weight: 600;
    padding: 2px 7px;
    border-radius: 99px;
    text-transform: none;
    letter-spacing: 0;
  }
  .badge.ok  { background: rgba(26,127,75,0.12); color: #1a7f4b; }
  .badge.warn { background: rgba(192,57,43,0.10); color: #c0392b; }
  :root[data-theme="dark"] .badge.ok  { background: rgba(26,127,75,0.25); color: #56c090; }
  :root[data-theme="dark"] .badge.warn { background: rgba(192,57,43,0.25); color: #e57373; }
  @media (prefers-color-scheme: dark) {
    :root:not([data-theme="light"]) .badge.ok  { background: rgba(26,127,75,0.25); color: #56c090; }
    :root:not([data-theme="light"]) .badge.warn { background: rgba(192,57,43,0.25); color: #e57373; }
  }

  .provider-grid {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 7px;
  }
  .provider-card {
    display: flex;
    flex-direction: column;
    gap: 3px;
    padding: 10px 12px;
    border-radius: var(--radius-sm);
    border: 1.5px solid var(--border);
    cursor: pointer;
    transition: border-color 0.1s, background 0.1s;
  }
  .provider-card:hover { border-color: var(--accent); }
  .provider-card.selected { border-color: var(--accent); background: var(--bg-hover); }
  .provider-card input { display: none; }

  .provider-top {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 6px;
  }
  .provider-name { font-size: 13px; font-weight: 600; }
  .provider-model { font-size: 11px; }

  .cost-badge {
    font-size: 9px;
    font-weight: 700;
    padding: 2px 6px;
    border-radius: 99px;
    letter-spacing: 0.04em;
    text-transform: uppercase;
    flex-shrink: 0;
  }
  .cost-badge.free { background: rgba(26,127,75,0.14); color: #1a7f4b; }
  .cost-badge.paid { background: rgba(107,114,128,0.12); color: var(--fg-muted); }
  :root[data-theme="dark"] .cost-badge.free { background: rgba(26,127,75,0.28); color: #56c090; }
  @media (prefers-color-scheme: dark) {
    :root:not([data-theme="light"]) .cost-badge.free { background: rgba(26,127,75,0.28); color: #56c090; }
  }

  a { color: var(--accent); text-decoration: none; }
  a:hover { text-decoration: underline; }

  .key-row { display: flex; gap: 6px; }
  .key-input { flex: 1; }
  .icon-btn {
    border: 1px solid var(--border);
    background: var(--bg-elev);
    border-radius: var(--radius-sm);
    padding: 8px 10px;
    display: flex;
    align-items: center;
    color: var(--fg-muted);
    flex-shrink: 0;
  }
  .icon-btn:hover { background: var(--bg-hover); color: var(--fg); }

  .theme-grid { display: flex; gap: 8px; }
  .theme-card {
    flex: 1;
    display: flex;
    align-items: center;
    justify-content: center;
    padding: 9px 12px;
    border-radius: var(--radius-sm);
    border: 1.5px solid var(--border);
    cursor: pointer;
    font-size: 13px;
    font-weight: 500;
    transition: border-color 0.1s, background 0.1s;
  }
  .theme-card:hover { border-color: var(--accent); }
  .theme-card.selected { border-color: var(--accent); background: var(--bg-hover); }
  .theme-card input { display: none; }

  .mono { font-family: ui-monospace, "SFMono-Regular", monospace; width: 100%; }

  .toggle-row {
    display: flex;
    align-items: center;
    gap: 10px;
    font-size: 14px;
    cursor: pointer;
  }

  .hint { font-size: 12px; margin: 7px 0 0; }

  .error-msg {
    color: #c0392b;
    font-size: 13px;
    padding: 10px 12px;
    background: rgba(192,57,43,0.07);
    border-radius: var(--radius-sm);
    margin-top: 4px;
  }

  .actions {
    display: flex;
    align-items: center;
    gap: 12px;
    margin-top: 20px;
  }
  .saved-note { font-size: 12px; animation: fadein 0.2s; }
  @keyframes fadein { from { opacity: 0; } to { opacity: 1; } }
</style>
