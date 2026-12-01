#!/usr/bin/env bash
set -Eeuo pipefail

ROOT="$(cd "$(dirname "$0")" && pwd)"
FRONTEND="$ROOT/frontend"
SOURCE="$FRONTEND/dist"
TARGET="$ROOT/dist"

echo "=== CCP RELEASE DEPLOYMENT ==="

if [ -e "$TARGET" ]; then
  echo "ABORT: $TARGET sudah ada. Tidak akan menimpa."
  exit 1
fi

echo
echo "=== BUILD FRONTEND ==="
npm --prefix "$FRONTEND" run build

test -s "$SOURCE/index.html" || {
  echo "ERROR: frontend/dist/index.html tidak ditemukan."
  exit 1
}

STAGING="$(mktemp -d "$ROOT/.dist-staging.XXXXXX")"
trap 'rm -rf "$STAGING"' EXIT

cp -a "$SOURCE/." "$STAGING/"

test -s "$STAGING/index.html"
test -d "$STAGING/assets"
ASSET_COUNT="$(find "$STAGING/assets" -type f | wc -l)"

if [ "$ASSET_COUNT" -eq 0 ]; then
  echo "ERROR: aset frontend kosong."
  exit 1
fi

mv "$STAGING" "$TARGET"
trap - EXIT

echo
echo "=== DEPLOYMENT VERIFICATION ==="
echo "Frontend: $SOURCE"
echo "Production: $TARGET"
echo "Assets: $ASSET_COUNT"
sha256sum "$TARGET/index.html"
echo "DEPLOYMENT FRONTEND: PASS"
