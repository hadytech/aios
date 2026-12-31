#!/bin/sh
set -eu
export DEBIAN_FRONTEND=noninteractive LC_ALL=C
cd /debs
dpkg -i --force-confnew aios-desktop-defaults_1.0_all.deb aios-branding_1.0_all.deb aios-l10n_1.0_all.deb aios-assistant_1.0_all.deb aios-wordlists_1.0_all.deb 2>&1 | tail -6
rm -f /usr/lib/aios/runtime/bin/libggml-vulkan.so
grep -rl "\[uz@xorazm\]" /usr/share/applications /etc/xdg /usr/share/gnome /var/lib/flatpak/exports 2>/dev/null | xargs -r sed -i "/\[uz@xorazm\]/d"
glib-compile-schemas /usr/share/glib-2.0/schemas
dconf update
gtk-update-icon-cache -f /usr/share/icons/hicolor >/dev/null 2>&1 || true
chmod 755 /opt/orqoyoutube/oy.py /usr/libexec/aios/ibus-engine-aios /usr/libexec/aios/tools-helper /usr/bin/aios-tools /usr/bin/aios-about
ls -la /usr/share/polkit-1/actions/org.aios.tools.policy /usr/share/icons/desktop-base/scalable/emblems/emblem-debian.svg | cut -c1-120
python3 -c "import sys; sys.path.insert(0,\"/usr/lib/aios/python\"); import aios.tools, aios.about, aios.window; print(\"imports ok\")"
find /usr/share/locale -maxdepth 1 -name "*xorazm*"; ls /usr/share/aios/l10n/po/aios/
echo FIN5_OK
