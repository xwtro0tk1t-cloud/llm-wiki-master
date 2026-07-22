#!/bin/bash
set -euo pipefail

check_cmd() {
  local name="$1"
  if command -v "$name" >/dev/null 2>&1; then
    printf 'ok\t%s\t%s\n' "$name" "$(command -v "$name")"
  else
    printf 'missing\t%s\t-\n' "$name"
  fi
}

check_path() {
  local label="$1"
  local path="$2"
  if [ -e "$path" ]; then
    printf 'ok\t%s\t%s\n' "$label" "$path"
  else
    printf 'missing\t%s\t%s\n' "$label" "$path"
  fi
}

check_python_import() {
  local module="$1"
  local py
  py="$(command -v python3 || command -v python || true)"
  if [ -z "$py" ]; then
    printf 'missing\tpython:%s\tpython not found\n' "$module"
    return 0
  fi
  if "$py" -c "import ${module}" >/dev/null 2>&1; then
    printf 'ok\tpython:%s\t%s\n' "$module" "$py"
  else
    printf 'missing\tpython:%s\t%s\n' "$module" "$py"
  fi
}

mode="${1:-all}"

case "$mode" in
  all|app|llm-wiki-app)
    check_path bundled-llm-wiki-app "$(cd "$(dirname "$0")/.." && pwd)/deps/llm-wiki-app/SKILL.md"
    check_path bundled-llm-wiki-app-installer "$(cd "$(dirname "$0")/.." && pwd)/deps/llm-wiki-app/scripts/install_llm_wiki_app.sh"
    check_path bundled-llm-wiki-app-status "$(cd "$(dirname "$0")/.." && pwd)/deps/llm-wiki-app/scripts/llm_wiki_app_status.sh"
    check_cmd curl
    check_cmd python3
    ;;
esac

case "$mode" in
  all|core)
    check_cmd node
    check_cmd jq
    ;;
esac

case "$mode" in
  all|lark)
    check_path codex-lark-skill "$HOME/.codex/skills/lark-skills/SKILL.md"
    check_path bundled-lark-reader "$(cd "$(dirname "$0")/.." && pwd)/deps/lark-reader/SKILL.md"
    check_path codex-lark-reader "$HOME/.codex/skills/lark-reader/SKILL.md"
    check_path claude-lark-reader "$HOME/.claude/skills/lark-reader/SKILL.md"
    ;;
esac

case "$mode" in
  all|pdf)
    check_path bundled-pdf-skill "$(cd "$(dirname "$0")/.." && pwd)/deps/pdf/SKILL.md"
    check_cmd pdftotext
    check_python_import fitz
    check_python_import pdfplumber
    ;;
esac

case "$mode" in
  all|graphify)
    check_path bundled-graphify-skill "$(cd "$(dirname "$0")/.." && pwd)/deps/graphify/SKILL.md"
    check_path bundled-graphify-installer "$(cd "$(dirname "$0")/.." && pwd)/deps/graphify/scripts/install_graphify.sh"
    check_cmd graphify
    if [ -f "graphify-out/graph.json" ]; then
      printf 'ok\tgraphify-graph\tgraphify-out/graph.json\n'
    else
      printf 'missing\tgraphify-graph\tgraphify-out/graph.json\n'
    fi
    ;;
esac

case "$mode" in
  all|web)
    check_path baoyu-url-to-markdown "$(cd "$(dirname "$0")/.." && pwd)/deps/baoyu-url-to-markdown/SKILL.md"
    ;;
esac

case "$mode" in
  all|video)
    check_path youtube-transcript "$(cd "$(dirname "$0")/.." && pwd)/deps/youtube-transcript/SKILL.md"
    ;;
esac

case "$mode" in
  all|core|lark|pdf|graphify|web|video|app|llm-wiki-app)
    ;;
  *)
    printf 'usage: %s [all|core|lark|pdf|graphify|web|video|app|llm-wiki-app]\n' "$0" >&2
    exit 2
    ;;
esac
