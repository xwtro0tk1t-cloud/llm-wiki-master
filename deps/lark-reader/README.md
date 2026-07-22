# Lark / Feishu Reader Dependency Contract

`llm-wiki-master` does not vendor a Lark client or credentials. It integrates with an external Lark/Feishu reader skill, MCP tool, or project script.

## Expected Capability

The dependency should support at least:

| Capability | Purpose |
|---|---|
| list wiki nodes | Build a space manifest and detect moved/added/removed pages. |
| read document content | Create source summaries and update affected wiki pages. |
| expose stable node IDs | Use `lark:<node_token>` source IDs. |
| optional local snapshot | Enable content-level diff without publishing raw Lark content. |

## Preferred Source IDs

| Source | ID |
|---|---|
| Lark document | `lark:<node_token>` |
| Lark wiki space | `lark:<space_id>` |
| Local snapshot | `lark-cache:<relative-path>` |

## Safe Operating Rules

- Do not write to Lark unless explicitly asked.
- Do not publish local Lark caches by default.
- Treat Lark space roots as collection sources, not as empty source pages.
- If content cannot be fetched, write a manifest/status page instead of pretending the page was analyzed.

## Common Local Integrations

Codex installations may have a companion skill such as:

```text
~/.codex/skills/lark-skills/SKILL.md
```

Project repositories may provide scripts such as:

```bash
node scripts/ai-wiki/ingest-lark-space.mjs --root-url "<lark-space-url>"
node scripts/ai-wiki/ingest-lark-space.mjs --root-url "<lark-space-url>" --fetch-content
```

If no integration exists, export the Lark documents to Markdown or paste the content as manual sources.
