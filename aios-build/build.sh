#!/bin/sh
# Build the AIOS ISO on a Debian 13 (trixie) amd64 machine with internet.
#   sudo sh build.sh [--skip-tools] [--skip-calamares] [--skip-wallpapers] [--skip-ai] [--with-e4b]
# Expects aios-branding/, aios-l10n/, aios-tools/ and aios-assistant/ next to this folder.
set -eu
H="$(cd "$(dirname "$0")" && pwd)"; TOP="$(cd "$H/.." && pwd)"
SKIP_TOOLS=0; SKIP_CAL=0; SKIP_WP=0; SKIP_AI=0; E4B=""
for a in "$@"; do case "$a" in --skip-tools) SKIP_TOOLS=1;; --skip-calamares) SKIP_CAL=1;; --skip-wallpapers) SKIP_WP=1;; --skip-ai) SKIP_AI=1;; --with-e4b) E4B=--with-e4b;; esac; done
[ "$(id -u)" -eq 0 ] || { echo "Run as root (sudo)."; exit 1; }
. /etc/os-release; [ "${VERSION_CODENAME:-}" = "trixie" ] || echo "WARNING: build host is not Debian 13 (trixie)."
# Shared folders can drop the executable bit; restore it.
find "$H/auto" "$H/config/hooks" "$H/scripts" "$H/packaging" -type f -exec chmod +x {} + 2>/dev/null || true
chmod +x "$H"/config/includes.chroot/usr/libexec/aios/* 2>/dev/null || true

echo "== 1/7 build tools"
apt-get update
apt-get install -y live-build dpkg-dev devscripts debhelper equivs git-buildpackage pristine-tar \
  python3 python3-numpy python3-pil python3-pip python3-venv cmake build-essential cargo rustc libvulkan-dev glslc grub-common grub-pc-bin grub-efi-amd64-bin mtools xorriso squashfs-tools curl parted

echo "== 2/7 check package names against Debian 13 + backports"
sh "$H/scripts/check-packages.sh"

echo "== 3/7 photo wallpapers and boot menu fonts"
[ "$SKIP_WP" = 1 ] || python3 "$TOP/aios-branding/wallpapers/make_wallpapers.py" || echo "WARNING: some wallpapers were skipped (see above); pattern wallpaper is the fallback."
sh "$TOP/aios-branding/grub/make-fonts.sh"

echo "== 4/7 AI engines, models (checked by SHA-256) and AIOS packages"
rm -f "$H"/config/packages.chroot/*.deb
if [ "$SKIP_AI" = 0 ]; then
  export AIOS_RUNTIME="$TOP/aios-assistant/build/runtime-root" AIOS_MODELS="$TOP/aios-assistant/build/models"
  [ -x "$AIOS_RUNTIME/usr/lib/aios/runtime/bin/llama-server" ] || DESTDIR="$AIOS_RUNTIME" VULKAN=1 sh "$TOP/aios-assistant/build/build-runtime.sh"
  # the voice model export needs PyTorch once; it stays in a throwaway venv
  V=/tmp/aios-export-venv; [ -x $V/bin/python ] || { python3 -m venv $V && $V/bin/pip install -q speechbrain torch onnx onnxscript onnxruntime numpy; }
  PATH="$V/bin:$PATH" OUT="$AIOS_MODELS" sh "$TOP/aios-assistant/build/fetch-models.sh" $E4B
fi
AIOS_TOOLS_STUB="$SKIP_TOOLS" sh "$H/packaging/build-aios-debs.sh" "$H/config/packages.chroot"

echo "== 5/7 hacker tools"
if [ "$SKIP_TOOLS" = 0 ]; then
  sh "$TOP/aios-tools/scripts/fetch_sources.sh"
  sh "$TOP/aios-tools/scripts/build_debs.sh"
  ( cd "$TOP/aios-tools/meta" && dpkg-buildpackage -b -us -uc )
  # every .deb in packages.chroot gets installed, so only the default tool set goes in
  cp "$TOP"/aios-tools/aios-tools-default_*_all.deb "$H/config/packages.chroot/"
  # Kali/Parrot-built tools in the default set go into the image; the rest stay in the AIOS repository.
  awk -F'\t' 'NR>1 && $13=="default" {print $6}' "$TOP/aios-tools/catalog.tsv" | sort -u > /tmp/aios-default-src
  for deb in "$TOP"/aios-tools/repo/*.deb; do
    [ -e "$deb" ] || continue
    src=$(dpkg-deb -f "$deb" Source 2>/dev/null | awk '{print $1}'); [ -n "$src" ] || src=$(dpkg-deb -f "$deb" Package)
    grep -qx "$src" /tmp/aios-default-src && cp "$deb" "$H/config/packages.chroot/"
  done
fi

echo "== 6/7 installer translations (rebuilt Calamares)"
[ "$SKIP_CAL" = 1 ] || sh "$H/packaging/rebuild-calamares.sh" "$H/config/packages.chroot" || echo "WARNING: Calamares rebuild failed; installer will run in Debian's Uzbek (old alphabet)."

echo "== 7/7 live-build"
cd "$H"
lb clean --purge || true
lb config
lb build
ls -lh "$H"/*.iso
