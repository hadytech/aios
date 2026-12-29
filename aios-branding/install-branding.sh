#!/bin/sh
# Install the AIOS branding into a Debian root (default /, or the live-build chroot given as $1).
# Run as root. Safe to run again. Photo wallpapers must be built first with
#   python3 wallpapers/make_wallpapers.py     (on a machine that can reach Wikimedia Commons)
set -eu
ROOT="${1:-/}"
HERE="$(cd "$(dirname "$0")" && pwd)"
inst() { install -D -m 0644 "$1" "$ROOT/$2"; }

# Logo and icons
inst "$HERE/logo/aios-gdm-logo.png" usr/share/pixmaps/aios-gdm-logo.png
for s in 16 24 32 48 64 128 256 512; do
  inst "$HERE/logo/aios-mark-$s.png" "usr/share/icons/hicolor/${s}x${s}/apps/aios-logo.png"
done
inst "$HERE/logo/aios-mark-512.png" usr/share/pixmaps/aios-logo.png

# Type: IBM Plex (OFL). Ship our copies so the look does not depend on a distro font package.
for f in "$HERE"/fonts/*.ttf; do inst "$f" "usr/share/fonts/aios/$(basename "$f")"; done
inst "$HERE/fonts/OFL.txt" usr/share/fonts/aios/OFL.txt
inst "$HERE/system/fontconfig/50-aios-fonts.conf" usr/share/fontconfig/conf.avail/50-aios-fonts.conf
mkdir -p "$ROOT/etc/fonts/conf.d"
ln -sf ../../../usr/share/fontconfig/conf.avail/50-aios-fonts.conf "$ROOT/etc/fonts/conf.d/50-aios-fonts.conf"

# Accent colour for GTK apps, for every new user
inst "$HERE/system/skel/gtk-4.0/gtk.css" etc/skel/.config/gtk-4.0/gtk.css
inst "$HERE/system/skel/gtk-3.0/gtk.css" etc/skel/.config/gtk-3.0/gtk.css

# Boot splash (Plymouth)
for f in "$HERE"/plymouth/aios/*; do inst "$f" "usr/share/plymouth/themes/aios/$(basename "$f")"; done

# Boot menu (GRUB). Fonts are made on the build machine by grub/make-fonts.sh
for f in "$HERE"/grub/aios/*; do inst "$f" "boot/grub/themes/aios/$(basename "$f")"; done
inst "$HERE/system/grub/aios.cfg" etc/default/grub.d/aios.cfg

# Installer (Calamares)
for f in "$HERE"/calamares/branding/aios/*; do inst "$f" "etc/calamares/branding/aios/$(basename "$f")"; done

# Wallpapers
inst "$HERE/wallpapers/pattern/aios-naqsh-dark.png"  usr/share/backgrounds/aios/aios-naqsh-dark.png
inst "$HERE/wallpapers/pattern/aios-naqsh-light.png" usr/share/backgrounds/aios/aios-naqsh-light.png
photos=0
for f in "$HERE"/wallpapers/out/*.jpg; do
  [ -e "$f" ] || continue
  inst "$f" "usr/share/backgrounds/aios/$(basename "$f")"; photos=$((photos+1))
done
inst "$HERE/wallpapers/CREDITS.md" usr/share/backgrounds/aios/CREDITS.md
inst "$HERE/wallpapers/aios-wallpapers.xml" usr/share/gnome-background-properties/aios-wallpapers.xml

# Desktop defaults. If the photos are not there yet, fall back to the pattern wallpaper.
inst "$HERE/system/glib-2.0/schemas/90_aios-branding.gschema.override" usr/share/glib-2.0/schemas/90_aios-branding.gschema.override
if [ "$photos" -eq 0 ]; then
  echo "No photo wallpapers found in wallpapers/out; using the pattern wallpaper as default."
  sed -i -e "s#02-ichan-qala-devori.jpg#aios-naqsh-light.png#" -e "s#05-qizilqum-tun.jpg#aios-naqsh-dark.png#" \
    "$ROOT/usr/share/glib-2.0/schemas/90_aios-branding.gschema.override"
fi

# Login screen logo
inst "$HERE/system/dconf/profile/gdm" etc/dconf/profile/gdm
inst "$HERE/system/dconf/db/gdm.d/01-aios-logo" etc/dconf/db/gdm.d/01-aios-logo

# System name and terminal logo
inst "$HERE/system/os-release/os-release" usr/lib/os-release
inst "$HERE/system/os-release/version" usr/share/aios/version
inst "$HERE/system/libexec/make-os-release" usr/libexec/aios/make-os-release
inst "$HERE/system/os-release/issue" etc/issue
inst "$HERE/system/fastfetch/aios.txt" usr/share/fastfetch/logos/aios.txt
inst "$HERE/system/fastfetch/config.jsonc" etc/xdg/fastfetch/config.jsonc

# Activate (inside the target root). Package builds set AIOS_NO_ACTIVATE=1; the .deb postinst activates instead.
if [ "${AIOS_NO_ACTIVATE:-0}" = "1" ]; then echo "Staged AIOS branding into $ROOT ($photos photo wallpapers)."; exit 0; fi
run() { if [ "$ROOT" = "/" ]; then "$@"; else chroot "$ROOT" "$@"; fi; }
run fc-cache -f >/dev/null 2>&1 || true
run glib-compile-schemas /usr/share/glib-2.0/schemas || true
run dconf update || true
run plymouth-set-default-theme aios || true
run update-initramfs -u || true
run update-grub || true
echo "AIOS branding installed into $ROOT ($photos photo wallpapers)."
