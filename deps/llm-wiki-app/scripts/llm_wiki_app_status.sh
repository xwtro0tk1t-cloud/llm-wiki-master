#!/bin/bash
set -euo pipefail

base_url="${LLM_WIKI_API_BASE:-http://127.0.0.1:19828}"
token="${LLM_WIKI_API_TOKEN:-}"

if ! command -v curl >/dev/null 2>&1; then
  echo "missing curl" >&2
  exit 1
fi

echo "Checking LLM Wiki App API: $base_url"

if ! health="$(curl -fsS "$base_url/api/v1/health" 2>&1)"; then
  cat <<EOF
LLM Wiki App API is not reachable.

Common fixes:
1. Launch the LLM Wiki desktop app.
2. Enable Settings -> API Server -> Enable local HTTP API.
3. Wait a few seconds for 127.0.0.1:19828 to bind.

curl output:
$health
EOF
  exit 1
fi

echo "$health"

if [ -n "$token" ]; then
  echo
  echo "Checking authenticated projects endpoint..."
  curl -fsS -H "Authorization: Bearer $token" "$base_url/api/v1/projects" >/dev/null
  echo "authenticated API check ok"
else
  cat <<'EOF'

No LLM_WIKI_API_TOKEN is set.
If the app has token auth enabled, set:
  export LLM_WIKI_API_TOKEN="<token>"
EOF
fi
