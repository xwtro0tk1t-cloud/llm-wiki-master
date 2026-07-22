# Graphify Dependency Contract

Graphify is an optional graph extraction and query layer. It helps answer architecture and relationship questions, but it is not the source of truth.

## Expected Capability

The external `graphify` CLI should support operations such as:

```bash
graphify query "<question>"
graphify explain "<concept>"
graphify path "<source>" "<target>"
graphify update .
```

`llm-wiki-master` wraps these through:

```bash
scripts/graphify-helper.sh status
scripts/graphify-helper.sh query "<question>"
scripts/graphify-helper.sh explain "<concept>"
scripts/graphify-helper.sh path "<source>" "<target>"
scripts/graphify-helper.sh update
```

## Source IDs

| Source | ID |
|---|---|
| Graph query result | `graphify:<run-id>` |
| Graph file | `graphify:graphify-out/graph.json` |
| Graph report | `graphify:graphify-out/GRAPH_REPORT.md` |

## Rules

- Use Graphify only when `graphify-out/graph.json` exists.
- If no graph exists, fall back to `index.md`, `knowledge-tree.md`, module pages, and source state.
- Verify important claims against raw code or documents.
- Do not promote failed scratch artifacts into durable wiki sources.
- Record graph scope, timestamp, and limitations in traceability pages when Graphify influences a conclusion.

## Backend Keys

Graph generation may require a backend key such as `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `GEMINI_API_KEY`, or another backend supported by the installed Graphify version. Querying an existing graph may not require a key.
