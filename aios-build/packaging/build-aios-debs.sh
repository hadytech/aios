#!/bin/sh
# Build the AIOS packages (aios-desktop-defaults, aios-branding, aios-l10n, aios-assistant, and with
# AIOS_RUNTIME / AIOS_MODELS set, aios-ai-runtime and aios-ai-models) into $1 (default ../config/packages.chroot).
# Needs: dpkg-dev, python3. Run from anywhere; paths are relative to this file.
set -eu
H="$(cd "$(dirname "$0")" && pwd)"; TOP="$(cd "$H/../.." && pwd)"
OUT="${1:-$H/../config/packages.chroot}"; mkdir -p "$OUT"
VER="1.0"
TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT

# 1. aios-desktop-defaults
D="$TMP/aios-desktop-defaults"; mkdir -p "$D"
cp -a "$H/aios-desktop-defaults/root/." "$D/"; cp -a "$H/aios-desktop-defaults/DEBIAN" "$D/"
find "$D" -path "$D/DEBIAN" -prune -o -type d -exec chmod 755 {} +
find "$D" -type f -exec chmod 644 {} +
chmod 755 "$D"/DEBIAN/postinst "$D"/DEBIAN/postrm "$D"/usr/sbin/* "$D"/usr/libexec/aios/* "$D"/etc/grub.d/* "$D"/opt/orqoyoutube/oy.py
# AIOS update server: only switched on when AIOS's public signing key is present.
if [ -f "$H/keys/aios-archive-keyring.gpg" ]; then
  install -D -m 644 "$H/keys/aios-archive-keyring.gpg" "$D/usr/share/keyrings/aios-archive-keyring.gpg"
  sed -i 's/^Enabled: no$/Enabled: yes/' "$D/etc/apt/sources.list.d/aios.sources"
else
  echo "NOTE: packaging/keys/aios-archive-keyring.gpg missing: AIOS updates from aios.orqoyin.uz stay off in this build" >&2
fi
dpkg-deb --root-owner-group --build "$D" "$OUT/aios-desktop-defaults_${VER}_all.deb"

# 2. aios-branding (artwork staged by install-branding.sh without activation)
D="$TMP/aios-branding"; mkdir -p "$D/DEBIAN"
AIOS_NO_ACTIVATE=1 sh "$TOP/aios-branding/install-branding.sh" "$D" >/dev/null
cat > "$D/DEBIAN/control" <<CTL
Package: aios-branding
Version: $VER
Architecture: all
Maintainer: AIOS Developers <devel@aios.invalid>
Section: misc
Priority: optional
Depends: plymouth, plymouth-themes, fontconfig, dconf-cli, libglib2.0-bin
Recommends: gdm3, grub-common
Description: AIOS look: logo, boot screens, boot menu, installer, wallpapers, IBM Plex fonts
 One design system for AIOS: the Khorezm star mark, IBM Plex type,
 Khiva turquoise accent, boot and shutdown screens, boot menu theme,
 installer branding, photo and pattern wallpapers with credits.
CTL
for s in preinst postinst postrm; do install -m 755 "$H/aios-branding-deb/$s" "$D/DEBIAN/$s"; done
chmod 755 "$D/usr/libexec/aios/make-os-release"
printf 'interest-noawait /usr/lib/os-release\ninterest-noawait /usr/lib/os-release.debian\n' > "$D/DEBIAN/triggers"
# conffiles: everything under /etc except /etc/issue and /etc/issue.net, which Debian's base-files owns
# and this package diverts; as plain files dpkg installs them without a conffile question.
( cd "$D" && find etc -type f 2>/dev/null | grep -v -x -e etc/issue -e etc/issue.net | sed 's#^#/#' ) > "$D/DEBIAN/conffiles"
[ -s "$D/DEBIAN/conffiles" ] || rm -f "$D/DEBIAN/conffiles"
dpkg-deb --root-owner-group --build "$D" "$OUT/aios-branding_${VER}_all.deb"

# 3. aios-l10n (Turkmen and new-alphabet Uzbek translations)
D="$TMP/aios-l10n"; mkdir -p "$D/DEBIAN"
LIST="$TMP/l10n-files"; : > "$LIST"
grep -v '^#' "$H/aios-l10n/domains.tsv" | while IFS="$(printf '\t')" read -r dir dom; do
  [ -n "$dir" ] || continue
  for lang in tk uz; do
    src="$TOP/aios-l10n/po/$dir/$lang.mo"; [ -f "$src" ] || continue
    dst="usr/share/locale/$lang/LC_MESSAGES/$dom.mo"
    install -D -m 644 "$src" "$D/$dst"; echo "/$dst" >> "$LIST"
  done
done
{
  echo '#!/bin/sh'; echo 'set -e'
  echo '# Divert Debian'"'"'s translation files that AIOS replaces (uz in the new alphabet; tk and uz@xorazm where they exist).'
  echo 'while read -r f; do dpkg-divert --package aios-l10n --add --rename --divert "$f.debian" "$f" >/dev/null; done <<LIST'
  cat "$LIST"; echo 'LIST'; echo 'exit 0'
} > "$D/DEBIAN/preinst"
{
  echo '#!/bin/sh'; echo 'set -e'
  echo 'if [ "$1" = remove ] || [ "$1" = purge ]; then'
  echo 'while read -r f; do dpkg-divert --package aios-l10n --remove --rename --divert "$f.debian" "$f" >/dev/null || true; done <<LIST'
  cat "$LIST"; echo 'LIST'; echo 'fi'; echo 'exit 0'
} > "$D/DEBIAN/postrm"
# Our .po sources, the alphabet converter and the refresh tool: after any Debian update that
# brings translations, a trigger rebuilds uz@aios and tk@aios (AIOS first, Debian's newer strings after).
grep -v '^#' "$H/aios-l10n/domains.tsv" | while IFS="$(printf '\t')" read -r dir dom; do
  [ -n "$dir" ] || continue
  for lang in tk uz; do
    src="$TOP/aios-l10n/po/$dir/$lang.po"; [ -f "$src" ] && install -D -m 644 "$src" "$D/usr/share/aios/l10n/po/$dom/$lang.po"
  done
done
install -D -m 644 "$TOP/aios-l10n/tools/uz_new_alphabet.py" "$D/usr/lib/aios/l10n/uz_new_alphabet.py"
install -D -m 755 "$TOP/aios-l10n/tools/desktop_l10n.py" "$D/usr/lib/aios/l10n/desktop_l10n.py"
install -D -m 755 "$H/aios-l10n/root/usr/libexec/aios/l10n-refresh" "$D/usr/libexec/aios/l10n-refresh"
install -D -m 755 "$H/aios-l10n/root/usr/libexec/aios/l10n-status" "$D/usr/bin/aios-l10n-status"
printf 'interest-noawait /usr/share/locale\ninterest-noawait /usr/share/applications\ninterest-noawait /usr/share/polkit-1/actions\ninterest-noawait /usr/share/metainfo\n' > "$D/DEBIAN/triggers"
cat > "$D/DEBIAN/postinst" <<'PI'
#!/bin/sh
set -e
case "$1" in configure|triggered)
  /usr/libexec/aios/l10n-refresh || echo "aios-l10n: refresh failed" >&2
  # desktop entries (Settings sidebar, app grid, search) carry their own translations: use AIOS's, in the new alphabet
  AIOS_PO=/usr/share/aios/l10n/po python3 /usr/lib/aios/l10n/desktop_l10n.py / || echo "aios-l10n: desktop entries failed" >&2 ;; esac
exit 0
PI
chmod 755 "$D/DEBIAN/postinst"
# postrm also removes the generated catalogs
sed -i 's#^exit 0$#[ "$1" = purge ] \&\& rm -rf /usr/share/locale/uz@aios /usr/share/locale/tk@aios /var/lib/aios/l10n-missing.tsv\nexit 0#' "$D/DEBIAN/postrm"
chmod 755 "$D/DEBIAN/preinst" "$D/DEBIAN/postrm"
cat > "$D/DEBIAN/control" <<CTL
Package: aios-l10n
Version: $VER
Architecture: all
Maintainer: AIOS Developers <devel@aios.invalid>
Section: localization
Priority: optional
Depends: aios-desktop-defaults, python3, python3-polib
Description: AIOS translations: Uzbek (new alphabet) and Turkmen
 Translations of the GNOME desktop, system prompts, network, update and
 installer tools for uz (default, Ö Ğ Ş Ç alphabet) and tk.
CTL
dpkg-deb --root-owner-group --build "$D" "$OUT/aios-l10n_${VER}_all.deb"
# 4. aios-assistant (aiosd, the aios command, the assistant window, top bar search, voice assistant)
A="$TOP/aios-assistant"
if [ -d "$A/aios" ]; then
D="$TMP/aios-assistant"; mkdir -p "$D/DEBIAN" "$D/usr/lib/aios/python" "$D/usr/share/doc/aios-assistant"
cp -a "$A/root/." "$D/"; cp -a "$A/aios" "$D/usr/lib/aios/python/"
find "$D" -name __pycache__ -prune -exec rm -rf {} +
cp "$A/README.md" "$D/usr/share/doc/aios-assistant/" 2>/dev/null || true
for lang in tk uz; do
  [ -f "$TOP/aios-l10n/po/aios/$lang.mo" ] && install -D -m 644 "$TOP/aios-l10n/po/aios/$lang.mo" "$D/usr/share/locale/$lang/LC_MESSAGES/aios.mo"
done
find "$D" -path "$D/DEBIAN" -prune -o -type d -exec chmod 755 {} +
find "$D" -path "$D/DEBIAN" -prune -o -type f -exec chmod 644 {} +
chmod 755 "$D"/usr/bin/* "$D"/usr/libexec/aios/*
for s in postinst prerm postrm; do install -m 755 "$H/aios-assistant/$s" "$D/DEBIAN/$s"; done
( cd "$D" && find etc -type f | sed 's#^#/#' ) > "$D/DEBIAN/conffiles"
cat > "$D/DEBIAN/control" <<CTL
Package: aios-assistant
Version: $VER
Architecture: all
Maintainer: AIOS Developers <devel@aios.invalid>
Section: utils
Priority: optional
Depends: python3, python3-gi, python3-gi-cairo, python3-cairo, python3-psutil, gir1.2-gtk-4.0, gir1.2-adw-1, python3-numpy, python3-cryptography, libsecret-tools,
 pipewire-bin, wireplumber, espeak-ng, systemd, dbus, dconf-cli
Recommends: aios-ai-runtime, aios-ai-models, gnome-console
Description: AIOS built-in AI: offline assistant and owner-only voice assistant
 aiosd runs the language model with no network access and a memory ceiling.
 The assistant window, the aios terminal command and top bar search talk to it.
 aios-voice obeys only the owner's voice and never runs commands by itself.
CTL
dpkg-deb --root-owner-group --build "$D" "$OUT/aios-assistant_${VER}_all.deb"
fi

# 5. aios-ai-runtime (llama.cpp + TinyASR built by aios-assistant/build/build-runtime.sh into $AIOS_RUNTIME)
if [ -d "${AIOS_RUNTIME:-/nonexistent}/usr/lib/aios/runtime/bin" ]; then
D="$TMP/aios-ai-runtime"; mkdir -p "$D/DEBIAN"; cp -a "$AIOS_RUNTIME/." "$D/"
RV=$(tr '\n' ' ' < "$D/usr/lib/aios/runtime/VERSIONS")
cat > "$D/DEBIAN/control" <<CTL
Package: aios-ai-runtime
Version: $VER
Architecture: amd64
Maintainer: AIOS Developers <devel@aios.invalid>
Section: utils
Priority: optional
Depends: libc6, libstdc++6, libgomp1, python3-numpy
Recommends: libvulkan1
Description: AI engines for AIOS ($RV)
 llama-server and aios-asr (TinyASR), built for every x86-64 processor level,
 and the ONNX Runtime Python module used for voice match.
CTL
dpkg-deb --root-owner-group --build "$D" "$OUT/aios-ai-runtime_${VER}_amd64.deb"
fi

# 6. aios-ai-models (from aios-assistant/build/fetch-models.sh, checked against manifest.json)
if [ -f "${AIOS_MODELS:-/nonexistent}/manifest.json" ]; then
D="$TMP/aios-ai-models"; mkdir -p "$D/DEBIAN" "$D/usr/share/aios/models"
python3 - "$AIOS_MODELS" "$D/usr/share/aios/models" <<'PY'
import hashlib, json, os, shutil, sys
src, dst = sys.argv[1:]
man = json.load(open(os.path.join(src, "manifest.json")))
for m in man["llm"] + man.get("asr", []) + [man[k] for k in ("vad", "stt", "speaker") if k in man]:
    p = os.path.join(src, m["file"]); h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(8 << 20), b""): h.update(b)
    if h.hexdigest() != m["sha256"]: sys.exit("checksum mismatch: " + m["file"])
    os.link(p, os.path.join(dst, m["file"])) if os.stat(src).st_dev == os.stat(dst).st_dev else shutil.copy(p, dst)
shutil.copy(os.path.join(src, "manifest.json"), dst)
PY
cat > "$D/DEBIAN/control" <<CTL
Package: aios-ai-models
Version: $VER
Architecture: all
Maintainer: AIOS Developers <devel@aios.invalid>
Section: misc
Priority: optional
Description: AI models for AIOS (Gemma 4, TinyASR, ECAPA voice match)
 Open models with their SHA-256 checksums: Gemma 4 E2B (Apache 2.0),
 TinyASR Uzbek and Turkmen (GPL-3.0), Silero VAD (MIT), SpeechBrain ECAPA (Apache 2.0).
CTL
dpkg-deb -Zzstd --root-owner-group --build "$D" "$OUT/aios-ai-models_${VER}_all.deb"
fi

# aios-wordlists: AIOS's own Uzbek and Turkmen starter wordlists (always in the ISO).
D="$TMP/aios-wordlists"; mkdir -p "$D/DEBIAN" "$D/usr/share/wordlists/aios"
for f in "$TOP"/aios-tools/wordlists/aios-local/*.txt; do install -m 644 "$f" "$D/usr/share/wordlists/aios/"; done
cat > "$D/DEBIAN/control" <<CTL
Package: aios-wordlists
Version: $VER
Architecture: all
Maintainer: AIOS Developers <devel@aios.invalid>
Section: misc
Priority: optional
Description: AIOS local wordlists (Uzbek, Turkmen)
 Starter lists for password and path testing, built only from public names,
 places, common words, keyboard patterns and spelling variants. No breach data.
 Installed in /usr/share/wordlists/aios.
CTL
dpkg-deb -Zzstd --root-owner-group --build "$D" "$OUT/aios-wordlists_${VER}_all.deb"

# Light aios-tools-default for builds with --skip-tools. Version 0.1 is lower than the full
# metapackage (1.0 and later, from the AIOS repository), so apt upgrade brings in the whole tool set.
if [ "${AIOS_TOOLS_STUB:-0}" = 1 ]; then
  D="$TMP/aios-tools-default"; mkdir -p "$D/DEBIAN"
  cat > "$D/DEBIAN/control" <<CTL
Package: aios-tools-default
Version: 0.1
Architecture: all
Maintainer: AIOS Developers <devel@aios.invalid>
Section: metapackages
Priority: optional
Depends: aios-wordlists, nmap, hydra, john, sqlmap, aircrack-ng, hashcat, tcpdump, masscan, gobuster, ffuf, netcat-openbsd, whois, dnsutils
Description: AIOS default security tools (starter set)
 The tools Debian ships. The full AIOS tool set arrives with a newer version of
 this package from the AIOS repository (apt update, then apt full-upgrade).
CTL
  dpkg-deb -Zzstd --root-owner-group --build "$D" "$OUT/aios-tools-default_0.1_all.deb"
fi
echo "Built AIOS packages in $OUT"
