# Tribhasha त्रिभाषा

A macOS/Windows desktop dictionary for Nepali, Sanskrit, and English — lives in your menu bar.

- **233,000+ entries** from Brihat Shabdakosh (Nepali) and Webster's OPTED (English), fully offline
- **AI Interpretation** on demand — click once to get trilingual definitions + usage example (OpenRouter free tier works)
- **Global hotkey** — select any text, press `Cmd+Shift+D`, see the definition instantly
- **macOS Services** — right-click selected text → "Look Up in Tribhasha"

---

## Development setup

### Prerequisites

| Tool | Install |
|------|---------|
| Rust | `curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs \| sh` |
| Node ≥ 18 | [nodejs.org](https://nodejs.org) |
| pnpm | `npm i -g pnpm` |
| Python 3 | bundled with macOS / [python.org](https://python.org) |
| Xcode CLI (macOS) | `xcode-select --install` |

### First-time setup

```bash
# 1. Install JS dependencies
pnpm install

# 2. Build the embedded dictionary (~63 MB, downloads ~40 MB of source data)
python3 data-pipeline/import_dictionaries.py
```

The import script fetches two open-licensed datasets:
- **Nepali** — Brihat Shabdakosh JSON (123 k entries, Devanagari)
- **English** — Webster's OPTED via EDMTDictionary (110 k entries)

Downloaded source files are cached in `/tmp/` so re-runs are instant.

### Run in dev mode

```bash
pnpm tauri dev
```

The app starts as a tray icon. Press `Cmd+Shift+D` (or click the tray icon) to open the lookup popup.

> **API key storage in dev** — macOS keychain rejects unsigned binaries in dev mode.
> Keys fall back to `~/Library/Application Support/com.tribhasha.app/api_keys.json` automatically.
> This is transparent — just paste the key in Settings and click Save.

---

## Building distributable installers

### macOS — DMG (universal binary, Intel + Apple Silicon)

```bash
pnpm tauri build --target universal-apple-darwin
```

Output:
```
src-tauri/target/universal-apple-darwin/release/bundle/dmg/Tribhasha_0.1.0_universal.dmg
```

For a **signed + notarized** build (required for Gatekeeper on other Macs):

```bash
export APPLE_SIGNING_IDENTITY="Developer ID Application: Your Name (TEAMID)"
export APPLE_ID="you@example.com"
export APPLE_PASSWORD="xxxx-xxxx-xxxx-xxxx"   # app-specific password from appleid.apple.com
export APPLE_TEAM_ID="YOURTEAMID"
pnpm tauri build --target universal-apple-darwin
```

### Windows — NSIS installer (.exe)

Run on a Windows machine (or use GitHub Actions CI below):

```powershell
pnpm install
python data-pipeline/import_dictionaries.py
pnpm tauri build
```

Output:
```
src-tauri\target\release\bundle\nsis\Tribhasha_0.1.0_x64-setup.exe
```

---

## Automated GitHub releases

Push a version tag to trigger cross-platform builds and publish a GitHub Release with both installers:

```bash
git tag v0.1.0
git push origin v0.1.0
```

The workflow at `.github/workflows/release.yml` runs on `macos-latest` (DMG) and `windows-latest` (EXE) in parallel and attaches both files to a draft release.

**Optional signing secrets** (Settings → Secrets → Actions in your GitHub repo):

| Secret | What it's for |
|--------|--------------|
| `APPLE_CERTIFICATE` | Base64-encoded `.p12` signing certificate |
| `APPLE_CERTIFICATE_PASSWORD` | Password for the `.p12` |
| `APPLE_SIGNING_IDENTITY` | `Developer ID Application: …` string |
| `APPLE_ID` | Apple ID email for notarization |
| `APPLE_PASSWORD` | App-specific password |
| `APPLE_TEAM_ID` | Team ID from developer.apple.com |

Without signing secrets the workflow still builds and uploads unsigned binaries (unsigned DMGs show a Gatekeeper warning on first open — right-click → Open to bypass).

---

## Adding an AI provider key

Main window → **Settings** → pick a provider → paste the key → **Save Settings**.

| Provider | Cost | Get a free key |
|----------|------|----------------|
| OpenRouter | Free tier | [openrouter.ai/keys](https://openrouter.ai/keys) |
| Hugging Face | Free tier | [huggingface.co/settings/tokens](https://huggingface.co/settings/tokens) |
| Anthropic | Paid | [console.anthropic.com](https://console.anthropic.com) |
| OpenAI | Paid | [platform.openai.com/api-keys](https://platform.openai.com/api-keys) |

The app works fully offline without a key. AI Interpretation is optional — click the button only when you want enriched trilingual definitions or a usage example.

---

## Refreshing the dictionary

```bash
python3 data-pipeline/import_dictionaries.py
# Then rebuild to bundle the updated database:
pnpm tauri build
```

---

## Project layout

```
tribhasha/
├── src/                            SvelteKit frontend
│   ├── lib/api.ts                  Tauri command wrappers + TypeScript types
│   ├── lib/components/
│   │   └── LookupPanel.svelte      Search UI (dict results + AI button)
│   └── routes/
│       ├── main/                   Main window — Search / History / Settings
│       └── popup/                  Global-hotkey popup overlay
├── src-tauri/
│   ├── src/
│   │   ├── lib.rs                  Tauri commands (lookup, settings, etc.)
│   │   ├── lookup/
│   │   │   ├── mod.rs              Lookup orchestration (dict → cache → LLM)
│   │   │   ├── sqlite.rs           Embedded dictionary query (merges lang rows)
│   │   │   ├── llm.rs              OpenRouter / HuggingFace / OpenAI / Anthropic clients
│   │   │   ├── cache.rs            SQLite LLM result cache + history
│   │   │   └── detect.rs           Script-based language detection
│   │   ├── settings.rs             Settings file + API key (keychain + file fallback)
│   │   ├── tray.rs                 Menu-bar icon + menu
│   │   ├── hotkey.rs               Global shortcut registration
│   │   └── windows.rs              Window creation + show/hide
│   └── resources/
│       └── dictionary.db           Embedded dictionary (built by import script, ~63 MB)
├── data-pipeline/
│   ├── import_dictionaries.py      Downloads + imports Nepali & English dictionaries
│   └── seed_dictionary.py          Legacy small hand-curated seed (183 entries)
└── .github/workflows/
    └── release.yml                 CI: build DMG + EXE on version tag push
```
