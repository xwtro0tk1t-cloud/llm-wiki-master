#!/bin/bash
set -euo pipefail

platform=""
method="auto"
skip_integration=0

usage() {
  cat <<'EOF'
Usage:
  install_graphify.sh [--platform codex|claude|opencode|aider|claw|gemini|hermes|kimi|pi|cursor|copilot|vscode] [--method auto|uv|pipx|pip] [--skip-integration]

Installs the official Graphify package:
  package: graphifyy
  command: graphify

Examples:
  bash install_graphify.sh --platform codex
  bash install_graphify.sh --platform claude
  bash install_graphify.sh --skip-integration
EOF
}

while [ "$#" -gt 0 ]; do
  case "$1" in
    --platform)
      platform="${2:-}"
      shift 2
      ;;
    --method)
      method="${2:-auto}"
      shift 2
      ;;
    --skip-integration)
      skip_integration=1
      shift
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      echo "unknown argument: $1" >&2
      usage >&2
      exit 2
      ;;
  esac
done

install_with_uv() {
  command -v uv >/dev/null 2>&1 || return 1
  uv tool install graphifyy
}

install_with_pipx() {
  command -v pipx >/dev/null 2>&1 || return 1
  pipx install graphifyy
}

install_with_pip() {
  local py
  py="$(command -v python3 || command -v python || true)"
  [ -n "$py" ] || return 1
  "$py" -m pip install --user graphifyy
}

if command -v graphify >/dev/null 2>&1; then
  echo "graphify already installed: $(command -v graphify)"
else
  case "$method" in
    auto)
      install_with_uv || install_with_pipx || install_with_pip || {
        echo "failed to install graphifyy; install uv, pipx, or Python pip first" >&2
        exit 1
      }
      ;;
    uv)
      install_with_uv
      ;;
    pipx)
      install_with_pipx
      ;;
    pip)
      install_with_pip
      ;;
    *)
      echo "unknown method: $method" >&2
      exit 2
      ;;
  esac
fi

if ! command -v graphify >/dev/null 2>&1; then
  cat >&2 <<'EOF'
graphify was installed but is not on PATH.
If installed with pip --user, add the user scripts directory to PATH.
Common locations:
  macOS/Linux: ~/.local/bin
  Python user base: python3 -m site --user-base
EOF
  exit 1
fi

echo "graphify command: $(command -v graphify)"
graphify --version 2>/dev/null || true

if [ "$skip_integration" -eq 1 ]; then
  exit 0
fi

if [ -z "$platform" ]; then
  cat <<'EOF'
Graphify CLI is installed.
No platform integration requested.

To install agent integration, rerun with:
  --platform codex
  --platform claude
EOF
  exit 0
fi

case "$platform" in
  claude)
    graphify install
    ;;
  codex|opencode|aider|claw|droid|trae|trae-cn|gemini|hermes|kimi|pi|copilot)
    graphify install --platform "$platform"
    ;;
  vscode)
    graphify vscode install
    ;;
  cursor)
    graphify cursor install
    ;;
  kiro)
    graphify kiro install
    ;;
  antigravity)
    graphify antigravity install
    ;;
  *)
    echo "unknown platform: $platform" >&2
    exit 2
    ;;
esac
