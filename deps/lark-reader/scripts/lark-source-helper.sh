#!/bin/bash
set -euo pipefail

print_path_status() {
  local label="$1"
  local path="$2"
  if [ -e "$path" ]; then
    printf 'ok\t%s\t%s\n' "$label" "$path"
  else
    printf 'missing\t%s\t%s\n' "$label" "$path"
  fi
}

print_cmd_status() {
  local label="$1"
  local cmd="$2"
  if command -v "$cmd" >/dev/null 2>&1; then
    printf 'ok\t%s\t%s\n' "$label" "$(command -v "$cmd")"
  else
    printf 'missing\t%s\t-\n' "$label"
  fi
}

print_path_status codex-lark-skills "$HOME/.codex/skills/lark-skills/SKILL.md"
print_path_status codex-lark-reader "$HOME/.codex/skills/lark-reader/SKILL.md"
print_path_status claude-lark-reader "$HOME/.claude/skills/lark-reader/SKILL.md"
print_path_status project-ingest-lark "scripts/ai-wiki/ingest-lark-space.mjs"
print_path_status project-lark-cache ".ai-wiki-cache/lark"
print_cmd_status node node

cat <<'EOF'

Recommended order:
1. Prefer project scripts such as:
   node scripts/ai-wiki/ingest-lark-space.mjs --root-url "<lark-space-url>"
   node scripts/ai-wiki/ingest-lark-space.mjs --root-url "<lark-space-url>" --fetch-content
2. Otherwise use the installed Lark reader skill/MCP connector.
3. Otherwise request Markdown export or pasted content.
EOF
