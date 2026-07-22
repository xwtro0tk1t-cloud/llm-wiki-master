#!/bin/bash
set -euo pipefail

REPO_API="https://api.github.com/repos/nashsu/llm_wiki/releases/latest"
download_dir="${LLM_WIKI_APP_DOWNLOAD_DIR:-$HOME/Downloads/llm-wiki-app}"
install_dir=""
variant="auto"
download_only=0
open_after=0
resolve_only=0

usage() {
  cat <<'EOF'
Usage:
  install_llm_wiki_app.sh [--variant auto|mac-app|mac-dmg|appimage|deb|rpm|windows-portable|windows-setup|windows-msi|extension] [--download-dir DIR] [--install-dir DIR] [--download-only] [--resolve-only] [--open]

Downloads the latest nashsu/llm_wiki desktop app release asset for this OS.

Defaults:
  macOS Apple Silicon: install .app.tar.gz into ~/Applications
  Linux: install AppImage into ~/.local/bin
  Windows Git Bash/MSYS: download portable zip into ~/Downloads/llm-wiki-app

Examples:
  bash install_llm_wiki_app.sh
  bash install_llm_wiki_app.sh --download-only
  bash install_llm_wiki_app.sh --resolve-only
  bash install_llm_wiki_app.sh --variant mac-dmg --open
  bash install_llm_wiki_app.sh --variant deb --download-only
EOF
}

while [ "$#" -gt 0 ]; do
  case "$1" in
    --variant)
      variant="${2:-auto}"
      shift 2
      ;;
    --download-dir)
      download_dir="${2:-}"
      shift 2
      ;;
    --install-dir)
      install_dir="${2:-}"
      shift 2
      ;;
    --download-only)
      download_only=1
      shift
      ;;
    --resolve-only)
      resolve_only=1
      shift
      ;;
    --open)
      open_after=1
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

require_cmd() {
  command -v "$1" >/dev/null 2>&1 || {
    echo "missing required command: $1" >&2
    exit 1
  }
}

os_name="$(uname -s)"
arch_name="$(uname -m)"

asset_pattern_for_variant() {
  case "$1" in
    mac-app)
      case "$arch_name" in
        arm64|aarch64) printf '^LLM\\.Wiki_aarch64\\.app\\.tar\\.gz$' ;;
        *) printf '^$' ;;
      esac
      ;;
    mac-dmg)
      case "$arch_name" in
        arm64|aarch64) printf '^LLM\\.Wiki_.*_aarch64\\.dmg$' ;;
        *) printf '^$' ;;
      esac
      ;;
    appimage)
      case "$arch_name" in
        x86_64|amd64) printf '^LLM\\.Wiki_.*_amd64\\.AppImage$' ;;
        arm64|aarch64) printf '^LLM\\.Wiki_.*_aarch64\\.AppImage$' ;;
        *) printf '^$' ;;
      esac
      ;;
    deb)
      case "$arch_name" in
        x86_64|amd64) printf '^LLM\\.Wiki_.*_amd64\\.deb$' ;;
        arm64|aarch64) printf '^LLM\\.Wiki_.*_arm64\\.deb$' ;;
        *) printf '^$' ;;
      esac
      ;;
    rpm)
      case "$arch_name" in
        x86_64|amd64) printf '^LLM\\.Wiki-.*-1\\.x86_64\\.rpm$' ;;
        arm64|aarch64) printf '^LLM\\.Wiki-.*-1\\.aarch64\\.rpm$' ;;
        *) printf '^$' ;;
      esac
      ;;
    windows-portable)
      printf '^LLM-Wiki-.*-windows-x64-portable\\.zip$'
      ;;
    windows-setup)
      printf '^LLM\\.Wiki_.*_x64-setup\\.exe$'
      ;;
    windows-msi)
      printf '^LLM\\.Wiki_.*_x64_en-US\\.msi$'
      ;;
    extension)
      printf '^llm-wiki-extension-.*\\.zip$'
      ;;
    auto)
      case "$os_name" in
        Darwin) asset_pattern_for_variant mac-app ;;
        Linux) asset_pattern_for_variant appimage ;;
        MINGW*|MSYS*|CYGWIN*) asset_pattern_for_variant windows-portable ;;
        *) printf '^$' ;;
      esac
      ;;
    *)
      echo "unknown variant: $1" >&2
      exit 2
      ;;
  esac
}

pattern="$(asset_pattern_for_variant "$variant")"
if [ "$pattern" = "^$" ]; then
  cat >&2 <<EOF
No matching LLM Wiki App release asset is known for:
  os: $os_name
  arch: $arch_name
  variant: $variant

Check GitHub Releases manually:
  https://github.com/nashsu/llm_wiki/releases/latest
EOF
  exit 1
fi

require_cmd curl
require_cmd python3

release_json="$(curl -fsSL "$REPO_API")"
asset_line="$(
  RELEASE_JSON="$release_json" python3 - "$pattern" <<'PY'
import json
import os
import re
import sys

pattern = re.compile(sys.argv[1])
data = json.loads(os.environ["RELEASE_JSON"])
for asset in data.get("assets", []):
    name = asset.get("name", "")
    if pattern.search(name):
        print("\t".join([
            data.get("tag_name", ""),
            name,
            asset.get("browser_download_url", ""),
            asset.get("digest", ""),
        ]))
        break
else:
    print("")
PY
)"

if [ -z "$asset_line" ]; then
  echo "No release asset matched pattern: $pattern" >&2
  echo "Release page: https://github.com/nashsu/llm_wiki/releases/latest" >&2
  exit 1
fi

IFS=$'\t' read -r tag_name asset_name asset_url digest <<EOF
$asset_line
EOF

mkdir -p "$download_dir"
dest="$download_dir/$asset_name"

echo "Release: $tag_name"
echo "Asset: $asset_name"
echo "URL: $asset_url"
echo "Download: $dest"

if [ "$resolve_only" -eq 1 ]; then
  if [ -n "$digest" ]; then
    echo "Digest: $digest"
  fi
  exit 0
fi

curl -fL "$asset_url" -o "$dest"

if [ -n "$digest" ] && [[ "$digest" == sha256:* ]]; then
  expected="${digest#sha256:}"
  if command -v shasum >/dev/null 2>&1; then
    actual="$(shasum -a 256 "$dest" | awk '{print $1}')"
  elif command -v sha256sum >/dev/null 2>&1; then
    actual="$(sha256sum "$dest" | awk '{print $1}')"
  else
    actual=""
  fi
  if [ -n "$actual" ]; then
    if [ "$actual" != "$expected" ]; then
      echo "sha256 mismatch for $dest" >&2
      echo "expected: $expected" >&2
      echo "actual:   $actual" >&2
      exit 1
    fi
    echo "sha256 verified"
  else
    echo "warning: no sha256 tool found; skipped digest verification" >&2
  fi
fi

if [ "$download_only" -eq 1 ]; then
  echo "Downloaded only. File: $dest"
  exit 0
fi

case "$dest" in
  *.app.tar.gz)
    require_cmd tar
    if [ -z "$install_dir" ]; then
      install_dir="$HOME/Applications"
    fi
    mkdir -p "$install_dir"
    tmp_dir="$(mktemp -d)"
    tar -xzf "$dest" -C "$tmp_dir"
    app_path="$(find "$tmp_dir" -maxdepth 2 -name '*.app' -type d | head -n 1)"
    if [ -z "$app_path" ]; then
      echo "no .app found in $dest" >&2
      exit 1
    fi
    app_target="$install_dir/$(basename "$app_path")"
    rm -rf "$app_target"
    cp -R "$app_path" "$app_target"
    rm -rf "$tmp_dir"
    echo "Installed: $app_target"
    if [ "$open_after" -eq 1 ] && command -v open >/dev/null 2>&1; then
      open "$app_target"
    fi
    ;;
  *.AppImage)
    if [ -z "$install_dir" ]; then
      install_dir="$HOME/.local/bin"
    fi
    mkdir -p "$install_dir"
    app_target="$install_dir/LLM-Wiki.AppImage"
    cp "$dest" "$app_target"
    chmod +x "$app_target"
    echo "Installed: $app_target"
    echo "Run: $app_target"
    ;;
  *.zip)
    if [ -z "$install_dir" ]; then
      install_dir="$download_dir/unpacked"
    fi
    if command -v unzip >/dev/null 2>&1; then
      mkdir -p "$install_dir"
      unzip -o "$dest" -d "$install_dir"
      echo "Unpacked: $install_dir"
    else
      echo "Downloaded zip. Install manually: $dest"
    fi
    ;;
  *.dmg)
    echo "Downloaded dmg. Open and drag LLM Wiki to Applications: $dest"
    if [ "$open_after" -eq 1 ] && command -v open >/dev/null 2>&1; then
      open "$dest"
    fi
    ;;
  *.deb)
    echo "Downloaded deb: $dest"
    echo "Install manually with: sudo apt install \"$dest\""
    ;;
  *.rpm)
    echo "Downloaded rpm: $dest"
    echo "Install manually with: sudo dnf install \"$dest\""
    ;;
  *.exe|*.msi)
    echo "Downloaded Windows installer: $dest"
    echo "Run it manually, or open from Explorer."
    ;;
  *)
    echo "Downloaded: $dest"
    ;;
esac

cat <<'EOF'

After launch:
1. Open LLM Wiki desktop app.
2. Enable Settings -> API Server -> Enable local HTTP API.
3. If token auth is enabled, set LLM_WIKI_API_TOKEN in your shell.
4. Run llm_wiki_app_status.sh to verify 127.0.0.1:19828.
EOF
