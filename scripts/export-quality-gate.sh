#!/bin/bash
# export-quality-gate.sh — app/export view quality gate
# Checks exported LLM Wiki / Obsidian / flattened graph pages for empty source nodes,
# placeholder analysis pages, broken source references, and shallow source shells.

set -u
shopt -s nullglob

EXPORT_ROOT="${1:-.}"
REPORT_JSON="${2:-}"

if [ ! -d "$EXPORT_ROOT" ]; then
  echo "ERROR: export directory not found: $EXPORT_ROOT" >&2
  exit 1
fi

if [ -n "$REPORT_JSON" ] && ! command -v python3 >/dev/null 2>&1; then
  echo "WARN: python3 not found; JSON report will be skipped." >&2
  REPORT_JSON=""
fi

issue_count=0
pages=0
source_pages=0
tmp_issues="$(mktemp)"

emit_issue() {
  local type="$1"
  local path="$2"
  local detail="$3"
  issue_count=$((issue_count + 1))
  printf '%s\t%s\t%s\n' "$type" "$path" "$detail" >> "$tmp_issues"
}

strip_fences() {
  # Best-effort strip of fenced blocks so scripts embedded as source previews do not
  # trigger false positives for lint text they merely contain.
  awk '
    /^```/ || /^~~~/ { in_fence = !in_fence; next }
    !in_fence { print }
  ' "$1"
}

tmp_files="$(mktemp)"
find "$EXPORT_ROOT" -type f -name '*.md' -print > "$tmp_files"

while IFS= read -r f; do
  [ -f "$f" ] || continue
  pages=$((pages + 1))
  rel="${f#$EXPORT_ROOT/}"
  visible="$(strip_fences "$f")"

  if printf '%s\n' "$visible" | grep -q '^ *(Analysis not available) *$'; then
    emit_issue "placeholder-analysis" "$rel" "Page contains app-generated placeholder analysis."
  fi

  base="$(basename "$f")"
  if [[ "$base" == source--*.md ]] || printf '%s\n' "$visible" | grep -q '^type: source$'; then
    source_pages=$((source_pages + 1))
    has_context=0
    printf '%s\n' "$visible" | grep -Eq '## (Content Preview|Snapshot Preview|Directory Preview|Manifest Preview|Local Workspace Manifest Preview|Lark Space Manifest Preview|Web Snapshot Preview|PDF Preview|Video Transcript Preview|Graphify Evidence|Source Summary|Diff Since Previous Run|Source Map|Tree)' && has_context=1
    printf '%s\n' "$visible" | grep -Eq '^# (Local Sources|Lark|Web Sources|PDF Sources|Video Sources)' && has_context=1
    printf '%s\n' "$visible" | grep -q 'Status:' && has_context=1
    if [ "$has_context" -eq 0 ]; then
      emit_issue "source-missing-context" "$rel" "Source page has no preview, manifest, evidence, or explicit status."
    fi
    if printf '%s\n' "$visible" | grep -q 'Status: source path was not found'; then
      emit_issue "missing-local-source" "$rel" "Local source reference does not resolve."
    fi
    if printf '%s\n' "$visible" | grep -q 'Status: Lark node metadata was not found'; then
      emit_issue "missing-lark-source" "$rel" "Lark source reference does not resolve."
    fi
  fi
done < "$tmp_files"
rm -f "$tmp_files"

echo "=== llm-wiki export quality gate ==="
echo "export_root: $EXPORT_ROOT"
echo "pages: $pages"
echo "source_pages: $source_pages"
echo "issues: $issue_count"

if [ "$issue_count" -gt 0 ]; then
  echo ""
  echo "--- issues ---"
  cat "$tmp_issues" | while IFS=$'\t' read -r type path detail; do
    printf '  [%s] %s — %s\n' "$type" "$path" "$detail"
  done
fi

if [ -n "$REPORT_JSON" ]; then
  mkdir -p "$(dirname "$REPORT_JSON")"
  {
    printf '{\n'
    printf '  "export_root": %s,\n' "$(printf '%s' "$EXPORT_ROOT" | python3 -c 'import json,sys; print(json.dumps(sys.stdin.read()))')"
    printf '  "pages": %s,\n' "$pages"
    printf '  "source_pages": %s,\n' "$source_pages"
    printf '  "issues": %s,\n' "$issue_count"
    printf '  "items": [\n'
    first=1
    while IFS=$'\t' read -r type path detail; do
      [ "$first" -eq 1 ] || printf ',\n'
      first=0
      printf '    {"type": %s, "path": %s, "detail": %s}' \
        "$(printf '%s' "$type" | python3 -c 'import json,sys; print(json.dumps(sys.stdin.read()))')" \
        "$(printf '%s' "$path" | python3 -c 'import json,sys; print(json.dumps(sys.stdin.read()))')" \
        "$(printf '%s' "$detail" | python3 -c 'import json,sys; print(json.dumps(sys.stdin.read()))')"
    done < "$tmp_issues"
    printf '\n  ]\n}\n'
  } > "$REPORT_JSON"
fi

rm -f "$tmp_issues"
[ "$issue_count" -eq 0 ]
