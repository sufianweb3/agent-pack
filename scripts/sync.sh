#!/usr/bin/env bash
# Refresh the vendored copies from the standalone repos (they stay the source of truth).
#   bash scripts/sync.sh [ref]                        # default: main
#   HACKATHON_REPO=<url|path> SECURITY_REPO=<url|path> bash scripts/sync.sh <ref>
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
REF="${1:-main}"
HACKATHON_REPO="${HACKATHON_REPO:-https://github.com/sufianweb3/Hackathon.git}"
SECURITY_REPO="${SECURITY_REPO:-https://github.com/sufianweb3/security-team.git}"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

fetch() { # name repo required-file
  git clone -q "$2" "$TMP/$1"
  git -C "$TMP/$1" checkout -q "$REF"
  [ -f "$TMP/$1/$3" ] || { echo "$1 at $REF has no $3. Nothing changed." >&2; exit 1; }
  echo "$1 $(git -C "$TMP/$1" rev-parse HEAD) ($REF)" >> "$TMP/SOURCES"
  rm -rf "$TMP/$1/.git"
}
replace() { # name
  # the pack keeps its own blank portfolio: no personal details in the combined repo
  [ -f "$ROOT/packs/$1/data/portfolio.md" ] && cp "$ROOT/packs/$1/data/portfolio.md" "$TMP/$1.portfolio"
  rm -rf "${ROOT:?}/packs/$1"
  cp -R "$TMP/$1" "$ROOT/packs/$1"
  [ -f "$TMP/$1.portfolio" ] && cp "$TMP/$1.portfolio" "$ROOT/packs/$1/data/portfolio.md"
  return 0
}

# check both before touching the pack
fetch hackathon "$HACKATHON_REPO" install.sh
fetch security "$SECURITY_REPO" scripts/install_hermes.py
mkdir -p "$ROOT/packs"
replace hackathon
replace security
cp "$TMP/SOURCES" "$ROOT/packs/SOURCES"
cat "$ROOT/packs/SOURCES"
