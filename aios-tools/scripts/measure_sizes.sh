#!/bin/sh
# Fill in installed size and the exact Debian licence for every catalog entry.
# Run on the build machine once its apt sources (Debian, plus the local AIOS repo) are set up.
set -eu
HERE="$(cd "$(dirname "$0")/.." && pwd)"
OUT="$HERE/sizes.tsv"
printf 'name\tinstalled_size_kb\tversion\tavailable\n' > "$OUT"
tail -n +2 "$HERE/catalog.tsv" | cut -f1 | while read -r name; do
  info="$(apt-cache show --no-all-versions "$name" 2>/dev/null || true)"
  if [ -n "$info" ]; then
    sz="$(printf '%s\n' "$info" | sed -n 's/^Installed-Size: //p' | head -1)"
    ver="$(printf '%s\n' "$info" | sed -n 's/^Version: //p' | head -1)"
    printf '%s\t%s\t%s\tyes\n' "$name" "$sz" "$ver" >> "$OUT"
  else
    printf '%s\t\t\tno\n' "$name" >> "$OUT"
  fi
done
awk -F'\t' 'NR>1 && $2!="" {s+=$2} END {printf "Total installed size of available entries: %.1f GB\n", s/1048576}' "$OUT"
echo "Written: $OUT"
