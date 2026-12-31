#!/bin/sh
# Check every package name in config/package-lists against Debian 13 (trixie + backports, all components)
# before the long build. Names in config/package-lists-maybe that exist go to 65-confirmed.list.chroot.
set -eu
H="$(cd "$(dirname "$0")/.." && pwd)"
W="$(mktemp -d)"; trap 'rm -rf "$W"' EXIT
mkdir -p "$W/lists/partial" "$W/cache/archives/partial" "$W/etc/preferences.d" "$W/status"
: > "$W/status/status"
cat > "$W/etc/sources.list" <<SRC
deb [signed-by=/usr/share/keyrings/debian-archive-keyring.gpg] http://deb.debian.org/debian trixie main contrib non-free non-free-firmware
deb [signed-by=/usr/share/keyrings/debian-archive-keyring.gpg] http://deb.debian.org/debian trixie-updates main contrib non-free non-free-firmware
deb [signed-by=/usr/share/keyrings/debian-archive-keyring.gpg] http://deb.debian.org/debian trixie-backports main contrib non-free non-free-firmware
deb [signed-by=/usr/share/keyrings/debian-archive-keyring.gpg] http://security.debian.org/debian-security trixie-security main contrib non-free non-free-firmware
SRC
APT="-o Dir::Etc::sourcelist=$W/etc/sources.list -o Dir::Etc::sourceparts=- -o Dir::State::Lists=$W/lists -o Dir::State::status=$W/status/status -o Dir::Cache=$W/cache -o Dir::Etc::preferencesparts=$W/etc/preferences.d -o APT::Architecture=amd64"
apt-get $APT update -qq
exists() { apt-cache $APT policy "$1" 2>/dev/null | grep -q 'Candidate: [^(]'; }
missing=0
for f in "$H"/config/package-lists/*.list.chroot; do
  case "$f" in *65-confirmed*|*90-aios*) continue ;; esac
  grep -v -e '^#' -e '^\s*$' "$f" | while read -r p; do
    exists "$p" || { echo "MISSING in $(basename "$f"): $p"; echo x >> "$W/miss"; }
  done
done
[ -f "$W/miss" ] && missing=$(wc -l < "$W/miss")
out="$H/config/package-lists/65-confirmed.list.chroot"
echo "# Written by scripts/check-packages.sh from package-lists-maybe" > "$out"
grep -v -e '^#' -e '^\s*$' "$H/config/package-lists-maybe/maybe.list" | while read -r p; do
  if exists "$p"; then echo "$p" >> "$out"; else echo "not available, left out: $p"; fi
done
echo "Confirmed optional packages: $(grep -vc '^#' "$out")"
if [ "$missing" -gt 0 ]; then echo "$missing required package names are missing; fix the lists above."; exit 1; fi
echo "All required package names exist."
