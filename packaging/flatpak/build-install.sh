#!/bin/sh
set -eu

SCRIPT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
REPO_ROOT=$(CDPATH= cd -- "$SCRIPT_DIR/../.." && pwd)
MANIFEST="$SCRIPT_DIR/io.github.rinkaelen62maker.OutFera.yml"
BUILD_DIR="${XDG_CACHE_HOME:-"$HOME/.cache"}/outfera/flatpak-build"

if ! command -v flatpak-builder >/dev/null 2>&1; then
    printf '%s\n' "flatpak-builder is required to build OutFera." >&2
    exit 1
fi

cd "$REPO_ROOT"
exec flatpak-builder \
    --user \
    --install \
    --force-clean \
    "$BUILD_DIR" \
    "$MANIFEST"
