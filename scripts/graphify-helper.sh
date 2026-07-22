#!/bin/bash
# graphify-helper.sh — thin Graphify wrapper for llm-wiki workflows
# It keeps Graphify optional: query when graphify-out/graph.json exists, otherwise
# print a wiki-first fallback instead of failing the main workflow.

set -euo pipefail

CMD="${1:-status}"
shift || true

GRAPH_PATH="${GRAPHIFY_GRAPH_PATH:-graphify-out/graph.json}"

usage() {
  cat <<'EOF'
Usage:
  bash scripts/graphify-helper.sh status
  bash scripts/graphify-helper.sh query "<question>"
  bash scripts/graphify-helper.sh explain "<concept>"
  bash scripts/graphify-helper.sh path "<A>" "<B>"
  bash scripts/graphify-helper.sh update [repo]

Notes:
  - Graphify is optional. If graphify-out/graph.json is absent, use wiki index,
    knowledge tree, and source state first.
  - Graph generation/update may require an LLM backend key.
EOF
}

have_graphify() {
  command -v graphify >/dev/null 2>&1
}

fallback() {
  cat <<EOF
Graphify is not ready.
- graphify binary: $(have_graphify && echo available || echo missing)
- graph path: $GRAPH_PATH
- graph exists: $([ -f "$GRAPH_PATH" ] && echo yes || echo no)

Fallback:
1. Read index.md / docs/ai-wiki/index.md.
2. Read knowledge-tree.md if present.
3. Read relevant module pages and source-traceability pages.
4. Use raw sources only to verify exact behavior.
EOF
}

case "$CMD" in
  status)
    if have_graphify && [ -f "$GRAPH_PATH" ]; then
      echo "Graphify ready: $GRAPH_PATH"
    else
      fallback
    fi
    ;;
  query)
    [ "$#" -ge 1 ] || { usage; exit 1; }
    if have_graphify && [ -f "$GRAPH_PATH" ]; then
      graphify query "$1"
    else
      fallback
    fi
    ;;
  explain)
    [ "$#" -ge 1 ] || { usage; exit 1; }
    if have_graphify && [ -f "$GRAPH_PATH" ]; then
      graphify explain "$1"
    else
      fallback
    fi
    ;;
  path)
    [ "$#" -ge 2 ] || { usage; exit 1; }
    if have_graphify && [ -f "$GRAPH_PATH" ]; then
      graphify path "$1" "$2"
    else
      fallback
    fi
    ;;
  update)
    repo="${1:-.}"
    if have_graphify && [ -f "$GRAPH_PATH" ]; then
      graphify update "$repo"
    else
      fallback
    fi
    ;;
  -h|--help|help)
    usage
    ;;
  *)
    usage
    exit 1
    ;;
esac
