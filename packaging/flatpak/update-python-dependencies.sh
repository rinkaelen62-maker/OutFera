#!/bin/sh
set -eu

SCRIPT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
REPO_ROOT=$(CDPATH= cd -- "$SCRIPT_DIR/../.." && pwd)
GENERATOR=${FLATPAK_PIP_GENERATOR:-flatpak-pip-generator}
REQUIREMENTS="$SCRIPT_DIR/requirements-flatpak.txt"
OUTPUT="$SCRIPT_DIR/python-dependencies.json"

if ! command -v "$GENERATOR" >/dev/null 2>&1; then
    printf '%s\n' \
        "Install flatpak-pip-generator from flatpak-builder-tools before regenerating dependencies." \
        >&2
    exit 1
fi

cd "$REPO_ROOT"
exec "$GENERATOR" \
    --runtime=org.kde.Sdk//6.11 \
    --prefer-wheels=psutil,cryptography,cffi \
    --wheel-arches=x86_64,aarch64 \
    --requirements-file="$REQUIREMENTS" \
    --output="$OUTPUT"
