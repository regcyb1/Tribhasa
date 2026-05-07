<script lang="ts">
  import { onMount } from "svelte";
  import { goto } from "$app/navigation";
  import { page } from "$app/stores";
  import { listen } from "@tauri-apps/api/event";

  let { children } = $props();

  const nav = [
    { href: "/main/search", label: "Search", icon: `<svg width="15" height="15" viewBox="0 0 15 15" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"><circle cx="6" cy="6" r="4.5"/><line x1="9.5" y1="9.5" x2="13.5" y2="13.5"/></svg>` },
    { href: "/main/history", label: "History", icon: `<svg width="15" height="15" viewBox="0 0 15 15" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><circle cx="7.5" cy="7.5" r="5.5"/><polyline points="7.5,4.5 7.5,7.5 9.5,9.5"/></svg>` },
    { href: "/main/settings", label: "Settings", icon: `<svg width="15" height="15" viewBox="0 0 15 15" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><circle cx="7.5" cy="7.5" r="2"/><path d="M7.5 1v2M7.5 12v2M1 7.5h2M12 7.5h2M2.93 2.93l1.41 1.41M10.66 10.66l1.41 1.41M2.93 12.07l1.41-1.41M10.66 4.34l1.41-1.41"/></svg>` },
  ];

  onMount(() => {
    const unlistenPromise = listen<string>("navigate", (e) => {
      goto(e.payload);
    });
    return () => { unlistenPromise.then((fn) => fn()); };
  });
</script>

<div class="shell">
  <aside class="sidebar">
    <div class="brand">
      <div class="brand-name">Tribhasha</div>
      <div class="brand-deva deva muted">त्रिभाषा</div>
    </div>

    <nav>
      {#each nav as item}
        <a
          href={item.href}
          class="nav-link"
          class:active={$page.url.pathname.startsWith(item.href)}
        >
          <span class="nav-icon">{@html item.icon}</span>
          <span>{item.label}</span>
        </a>
      {/each}
    </nav>

    <div class="sidebar-footer muted">v0.1.0</div>
  </aside>

  <div class="content">
    {@render children()}
  </div>
</div>

<style>
  .shell {
    display: grid;
    grid-template-columns: 168px 1fr;
    height: 100vh;
    overflow: hidden;
    background: var(--bg);
  }

  .sidebar {
    display: flex;
    flex-direction: column;
    background: var(--bg-elev);
    border-right: 1px solid var(--border);
    padding: 0;
    overflow: hidden;
  }

  .brand {
    padding: 18px 14px 14px;
    border-bottom: 1px solid var(--border);
  }
  .brand-name {
    font-size: 15px;
    font-weight: 700;
    letter-spacing: -0.01em;
    color: var(--fg);
    line-height: 1.2;
  }
  .brand-deva {
    font-size: 12px;
    font-weight: 400;
    margin-top: 2px;
  }

  nav {
    flex: 1;
    padding: 8px;
    display: flex;
    flex-direction: column;
    gap: 2px;
  }

  .nav-link {
    display: flex;
    align-items: center;
    gap: 9px;
    padding: 7px 10px;
    border-radius: var(--radius-sm);
    color: var(--fg-muted);
    font-size: 13px;
    font-weight: 500;
    text-decoration: none;
    transition: background 0.1s, color 0.1s;
    cursor: pointer;
  }
  .nav-link:hover {
    background: var(--bg-hover);
    color: var(--fg);
  }
  .nav-link.active {
    background: var(--accent);
    color: var(--accent-fg);
  }
  .nav-icon {
    display: flex;
    align-items: center;
    flex-shrink: 0;
    opacity: 0.85;
  }
  .nav-link.active .nav-icon {
    opacity: 1;
  }

  .sidebar-footer {
    padding: 10px 14px;
    font-size: 11px;
    border-top: 1px solid var(--border);
  }

  .content {
    overflow: auto;
    display: flex;
    flex-direction: column;
    min-height: 0;
  }
</style>
