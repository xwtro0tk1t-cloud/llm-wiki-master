---
name: llm-wiki-app
description: Install, launch-check, and connect to the nashsu/llm_wiki desktop app for llm-wiki-master. Use when the user asks to install LLM Wiki App, view a wiki in the app, check the local API server, or use the app as a graph/wiki viewer.
---

# LLM Wiki App

This companion skill handles the optional desktop viewer from `nashsu/llm_wiki`.

The main `llm-wiki-master` skill can maintain a Markdown wiki without the desktop app. Install this app only when the user wants the local visual UI, knowledge graph viewer, or local HTTP API.

## Script Directory

| Script | Purpose |
|---|---|
| `scripts/install_llm_wiki_app.sh` | Downloads the latest matching release asset and installs or stages it for the current OS. |
| `scripts/llm_wiki_app_status.sh` | Checks whether the local app API is reachable at `127.0.0.1:19828`. |

## Supported Operating Systems

Current release assets are discovered from GitHub Releases at install time.

Known package families:

| OS | Assets |
|---|---|
| macOS Apple Silicon | `.dmg`, `.app.tar.gz` |
| macOS Intel | No dedicated latest asset detected; use source build or check GitHub Releases manually |
| Windows x64 | setup `.exe`, `.msi`, portable `.zip` |
| Linux x64 | `.AppImage`, `.deb`, `.rpm` |
| Linux arm64/aarch64 | `.AppImage`, `.deb`, `.rpm` |

## Install

Recommended:

```bash
bash {baseDir}/scripts/install_llm_wiki_app.sh
```

Download only:

```bash
bash {baseDir}/scripts/install_llm_wiki_app.sh --download-only
```

Choose a package:

```bash
bash {baseDir}/scripts/install_llm_wiki_app.sh --variant appimage
bash {baseDir}/scripts/install_llm_wiki_app.sh --variant deb
bash {baseDir}/scripts/install_llm_wiki_app.sh --variant rpm
bash {baseDir}/scripts/install_llm_wiki_app.sh --variant windows-portable
bash {baseDir}/scripts/install_llm_wiki_app.sh --variant windows-setup
bash {baseDir}/scripts/install_llm_wiki_app.sh --variant mac-app
bash {baseDir}/scripts/install_llm_wiki_app.sh --variant mac-dmg
```

## Local API Check

### Open and preview an existing Markdown wiki

- LLM Wiki 0.6.13 **Open Project** checks for root `schema.md` and a `wiki/` directory. When a skill-managed wiki uses `.wiki-schema.md`, add a small `schema.md` that points to the existing schema, and keep the existing pages. Treat `wiki/index.md` as the native index.
- If clicking a Markdown link changes the Tauri URL and shows **Select a file to preview**, link to a Wiki page with `[[work-reviews/report.md|Report]]`, using the path relative to `wiki/`. The preview handles the resulting fragment within the app.
- For a referenced original local file, use a project-relative path in YAML `sources` and open its Sources control. External local originals can use individual aliases within the project outside `raw/sources/`, where auto-ingest can watch for new files. Only alias documents already referenced for that project. Confirm actual page rendering and at least one original-file preview by clicking the UI.
- For skill-managed pages that already contain links, run `python3 scripts/desktop-links.py WIKI_ROOT` from the main skill folder. The workspace profile provides allowed roots. Set `desktop_navigation: true` for future work-review renders.

See [upstream WikiReader](https://github.com/nashsu/llm_wiki/blob/v0.6.13/src/components/editor/wiki-reader.tsx) and [page/source resolver](https://github.com/nashsu/llm_wiki/blob/v0.6.13/src/lib/wiki-page-resolver.ts).

### Check the optional API

The app exposes a local HTTP API only while the desktop app is running and the API server is enabled in settings.

```bash
bash {baseDir}/scripts/llm_wiki_app_status.sh
```

If the API is protected, set:

```bash
export LLM_WIKI_API_TOKEN="<token>"
```

Then rerun the status script.

## Rules

- Do not install the desktop app silently during normal `llm-wiki-master` setup.
- Download or install it only when the user explicitly asks for the visual app.
- Prefer release assets over building from source.
- After installation, tell the user to open the app, enable `Settings -> API Server -> Enable local HTTP API`, and configure a token if required.
- Treat the app as a viewer/API surface. The durable knowledge base remains the Markdown wiki plus source traceability.
