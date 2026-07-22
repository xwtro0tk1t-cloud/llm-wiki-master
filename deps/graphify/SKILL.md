---
name: graphify
description: Query and maintain Graphify code/document graphs for llm-wiki-master. Use when a project has graphify-out/graph.json, when the user asks architecture or relationship questions that benefit from Graphify, or when updating an existing graph after source changes.
---

# Graphify

This companion skill wraps the external `graphify` CLI for `llm-wiki-master`.

Graphify is an auxiliary source. It helps scope architecture questions, but important claims must still be verified against raw code or documents.

## Script Directory

| Script | Purpose |
|---|---|
| `scripts/install_graphify.sh` | Installs the `graphify` CLI from the official `graphifyy` Python package and optionally installs platform integration. |
| `scripts/graphify-helper.sh` | Safe wrapper for status, query, explain, path, and update. |

## Install

Graphify's official Python package is named `graphifyy`; the installed command is `graphify`.

Recommended install commands:

```bash
uv tool install graphifyy
graphify install --platform codex
```

Alternatives:

```bash
pipx install graphifyy
graphify install --platform codex
```

```bash
python3 -m pip install --user graphifyy
graphify install --platform codex
```

Use the bundled installer script for a portable flow:

```bash
bash {baseDir}/scripts/install_graphify.sh --platform codex
```

For Claude Code on Linux/Mac:

```bash
bash {baseDir}/scripts/install_graphify.sh --platform claude
```

The installer prefers `uv`, then `pipx`, then `python3 -m pip --user`. It prints a PATH warning if the `graphify` command is still not visible after installation.

## Usage

```bash
bash {baseDir}/scripts/graphify-helper.sh status
bash {baseDir}/scripts/graphify-helper.sh query "How does deposit flow through this system?"
bash {baseDir}/scripts/graphify-helper.sh explain "Risk Center"
bash {baseDir}/scripts/graphify-helper.sh path "Bridge" "Indexer"
bash {baseDir}/scripts/graphify-helper.sh update
```

## Source IDs

| Source | ID |
|---|---|
| Graph query result | `graphify:<run-id>` |
| Graph file | `graphify:graphify-out/graph.json` |
| Graph report | `graphify:graphify-out/GRAPH_REPORT.md` |

## Rules

- Use Graphify only when `graphify-out/graph.json` exists.
- If no graph exists, fall back to wiki `index.md`, `knowledge-tree.md`, module pages, and source state.
- Do not promote failed scratch artifacts into durable wiki sources.
- Record graph scope, timestamp, and limitations when Graphify informs a wiki claim.
- After code changes, update the graph only if a graph already exists or the user explicitly requests graph generation.

## Common Build Commands

```bash
graphify .
graphify . --wiki
graphify ./docs --update
graphify query "what connects auth to the database?"
graphify path "UserService" "DatabasePool"
graphify explain "RateLimiter"
```
