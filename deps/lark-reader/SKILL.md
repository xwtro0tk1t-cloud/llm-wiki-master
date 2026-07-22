---
name: lark-reader
description: Read and snapshot Lark/Feishu wiki spaces for llm-wiki-master ingestion. Use when the user provides a Lark or Feishu wiki URL, asks to ingest a Lark space, refresh Lark diffs, or needs Lark source IDs for a durable wiki. Works with an installed Lark reader skill, project scripts, or manual Markdown export.
---

# Lark Reader

This companion skill defines the Lark/Feishu ingestion workflow for `llm-wiki-master`.

It does not vendor credentials. Use the host environment's Lark skill, MCP connector, or project scripts when available.

## Script Directory

| Script | Purpose |
|---|---|
| `scripts/lark-source-helper.sh` | Detects available Lark reader integrations and project scripts. |

## Source IDs

| Source | ID |
|---|---|
| Lark document | `lark:<node_token>` |
| Lark wiki space | `lark:<space_id>` |
| Local snapshot | `lark-cache:<relative-path>` |

## Workflow

1. Run the helper to inspect available integrations:

```bash
bash {baseDir}/scripts/lark-source-helper.sh
```

2. If a project script exists, prefer it because it usually knows the workspace schema:

```bash
node scripts/ai-wiki/ingest-lark-space.mjs --root-url "<lark-space-url>"
node scripts/ai-wiki/ingest-lark-space.mjs --root-url "<lark-space-url>" --fetch-content
```

3. If an external Lark skill exists, use it to list nodes and read content.

4. If neither exists, ask the user to export Markdown or paste the Lark document content.

5. Write durable wiki pages with source IDs, summaries, status, and traceability. Never create a source page containing only the Lark URL or `source_ref`.

## Safety Rules

- Do not write to Lark unless explicitly asked.
- Do not publish `.ai-wiki-cache/`, raw Lark snapshots, or private exports unless explicitly approved.
- Treat Lark space roots as collection sources. Render them as manifests, not empty source pages.
- If content fetch fails, record failure status and next steps.

## Output Requirements

For each Lark source page, include:

- source ID
- title
- node token or space ID
- fetch status
- last checked timestamp when available
- summary or manifest
- affected wiki pages
- gaps or unavailable content
