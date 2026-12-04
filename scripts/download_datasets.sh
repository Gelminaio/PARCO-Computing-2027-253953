#!/usr/bin/env bash
# Download the graphs listed in datasets.txt into data/ and check their sha256.
# Usage: scripts/download_datasets.sh [NAME...] (no arguments: all of them)
# DATA_DIR can be set to save them somewhere else.

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
LIST="$ROOT/datasets.txt"
DATA_DIR="${DATA_DIR:-$ROOT/data}"

die() {
    echo "error: $*" >&2
    exit 1
}

# curl if available, otherwise wget
fetch() {
    if command -v curl >/dev/null; then
        curl -fL --retry 3 --progress-bar "$1"
    else
        wget -q --show-progress -O - "$1"
    fi
}

[[ -f "$LIST" ]] || die "cannot find $LIST"

# no arguments: every graph in the list
if (( $# == 0 )); then
    set -- $(awk '$1 ~ /^[A-Za-z]/ { print $1 }' "$LIST")
fi

mkdir -p "$DATA_DIR"

for name in "$@"; do
    entry="$(awk -v n="$name" '$1 == n' "$LIST")"
    [[ -n "$entry" ]] || die "$name is not in $LIST"
    read -r _ _ _ _ expected url <<< "$entry"

    txt="$DATA_DIR/$name.txt"
    if [[ -f "$txt" ]]; then
        echo "[$name] already present: $txt"
        continue
    fi

    # unpack into a .part file, renamed only if the checksum is right
    echo "[$name] downloading $url"
    if ! fetch "$url" | gzip -dc > "$txt.part"; then
        rm -f "$txt.part"
        die "[$name] download failed: $url"
    fi

    actual="$(sha256sum "$txt.part" | cut -d ' ' -f 1)"
    if [[ "$actual" != "$expected" ]]; then
        rm -f "$txt.part"
        die "[$name] wrong sha256: expected $expected, got $actual"
    fi

    mv "$txt.part" "$txt"
    lines="$(grep -cv '^#' "$txt" || true)"
    echo "[$name] checksum OK, saved $txt ($lines edge lines)"
done
