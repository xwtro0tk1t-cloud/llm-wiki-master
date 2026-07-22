#!/bin/bash
set -euo pipefail

GRAPH_PATH="${GRAPHIFY_GRAPH_PATH:-graphify-out/graph.json}"
cmd="${1:-status}"

has_graphify=0
if command -v graphify >/dev/null 2>&1; then
  has_graphify=1
fi

print_fallback() {
  cat <<EOF
Fallback:
1. Read index.md or docs/ai-wiki/index.md.
2. Read knowledge-tree.md if present.
3. Read relevant module pages and source-traceability pages.
4. Use raw sources to verify exact behavior.
EOF
}

case "$cmd" in
  status)
    if [ "$has_graphify" -eq 1 ] && [ -f "$GRAPH_PATH" ]; then
      echo "Graphify is ready."
      echo "- graphify binary: $(command -v graphify)"
      echo "- graph path: $GRAPH_PATH"
    else
      echo "Graphify is not ready."
      if [ "$has_graphify" -eq 1 ]; then
        echo "- graphify binary: $(command -v graphify)"
      else
        echo "- graphify binary: missing"
      fi
      echo "- graph path: $GRAPH_PATH"
      echo "- graph exists: $([ -f "$GRAPH_PATH" ] && echo yes || echo no)"
      echo
      print_fallback
    fi
    ;;
  query)
    shift
    [ "$#" -gt 0 ] || { echo "usage: $0 query <question>" >&2; exit 2; }
    [ "$has_graphify" -eq 1 ] || { echo "graphify binary missing" >&2; print_fallback; exit 1; }
    [ -f "$GRAPH_PATH" ] || { echo "missing $GRAPH_PATH" >&2; print_fallback; exit 1; }
    graphify query "$*"
    ;;
  explain)
    shift
    [ "$#" -gt 0 ] || { echo "usage: $0 explain <concept>" >&2; exit 2; }
    [ "$has_graphify" -eq 1 ] || { echo "graphify binary missing" >&2; print_fallback; exit 1; }
    [ -f "$GRAPH_PATH" ] || { echo "missing $GRAPH_PATH" >&2; print_fallback; exit 1; }
    graphify explain "$*"
    ;;
  path)
    shift
    [ "$#" -ge 2 ] || { echo "usage: $0 path <source> <target>" >&2; exit 2; }
    src="$1"
    dst="$2"
    [ "$has_graphify" -eq 1 ] || { echo "graphify binary missing" >&2; print_fallback; exit 1; }
    [ -f "$GRAPH_PATH" ] || { echo "missing $GRAPH_PATH" >&2; print_fallback; exit 1; }
    graphify path "$src" "$dst"
    ;;
  update)
    [ "$has_graphify" -eq 1 ] || { echo "graphify binary missing" >&2; exit 1; }
    graphify update .
    ;;
  *)
    echo "usage: $0 [status|query|explain|path|update]" >&2
    exit 2
    ;;
esac
