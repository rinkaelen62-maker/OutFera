#!/bin/sh
set -eu

SCRIPT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
REPO_ROOT=$(CDPATH= cd -- "$SCRIPT_DIR/../.." && pwd)
MANIFEST="$SCRIPT_DIR/io.github.rinkaelen62maker.OutFera.yml"
APP_ID=io.github.rinkaelen62maker.OutFera
BRANCH=stable
OUTPUT_DIR="${OUTFERA_FLATPAK_OUTPUT_DIR:-"$REPO_ROOT/dist/flatpak"}"
BUILD_DIR="${XDG_CACHE_HOME:-"$HOME/.cache"}/outfera/flatpak-bundle-build"
REPO_DIR="$OUTPUT_DIR/repo"
BUNDLE="$OUTPUT_DIR/OutFera.flatpak"

if ! command -v flatpak-builder >/dev/null 2>&1 || ! command -v flatpak >/dev/null 2>&1; then
    printf '%s\n' "flatpak-builder and flatpak are required to create the bundle." >&2
    exit 1
fi

mkdir -p "$OUTPUT_DIR"
cd "$REPO_ROOT"
flatpak-builder --force-clean --default-branch="$BRANCH" --repo="$REPO_DIR" "$BUILD_DIR" "$MANIFEST"
flatpak build-bundle "$REPO_DIR" "$BUNDLE" "$APP_ID" "$BRANCH"
printf 'Created %s\n' "$BUNDLE"
