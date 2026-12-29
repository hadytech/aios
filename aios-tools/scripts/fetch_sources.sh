#!/bin/sh
# Fetch the source of every tool in catalog.tsv on the AIOS build machine.
# Needs: git, devscripts, and deb-src lines for Debian in /etc/apt/sources.list.
# Usage: sh fetch_sources.sh [default|optional|review|all]   (default: all except review)
set -eu
WANT="${1:-ship}"
HERE="$(cd "$(dirname "$0")/.." && pwd)"
OUT="$HERE/src"
mkdir -p "$OUT"
cd "$OUT"
tail -n +2 "$HERE/catalog.tsv" | while IFS="$(printf '\t')" read -r name category tier inkali inparrot srcpkg origin comp section home lic flag ship desc repo branch size; do
  case "$WANT" in
    all) ;;
    ship) [ "$ship" = review ] && continue ;;
    *) [ "$ship" = "$WANT" ] || continue ;;
  esac
  [ -e "$name" ] && continue
  if [ -n "$repo" ]; then
    git clone --depth 1 --branch "$branch" "$repo" "$name" || echo "FAILED git $name" >> "$OUT/failed.txt"
  else
    mkdir -p "$name" && (cd "$name" && apt-get source "$name") || echo "FAILED apt-get source $name" >> "$OUT/failed.txt"
  fi
done
echo "Sources are in $OUT; failures, if any, are listed in $OUT/failed.txt"
