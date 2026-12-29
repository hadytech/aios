#!/bin/sh
# Build .deb packages from the git packaging repos fetched by fetch_sources.sh.
# Needs: build-essential, devscripts, equivs, git-buildpackage, pristine-tar.
# Debian-origin tools are not rebuilt: AIOS installs them from Debian's archive.
set -eu
HERE="$(cd "$(dirname "$0")/.." && pwd)"
REPO="$HERE/repo"; mkdir -p "$REPO"
for d in "$HERE"/src/*/; do
  [ -d "$d/.git" ] || continue
  name="$(basename "$d")"
  echo "== $name"
  ( cd "$d"
    sudo mk-build-deps -i -r -t "apt-get -y --no-install-recommends" debian/control
    gbp buildpackage --git-ignore-branch --git-pristine-tar --git-no-sign-tags -us -uc -b \
      --git-export-dir="$HERE/build/$name" ) || { echo "$name" >> "$HERE/build-failed.txt"; continue; }
  cp "$HERE/build/$name"/*.deb "$REPO"/ 2>/dev/null || true
done
( cd "$REPO" && dpkg-scanpackages . /dev/null | gzip -9 > Packages.gz )
echo "Local AIOS tools repository: $REPO (failures in build-failed.txt)"
