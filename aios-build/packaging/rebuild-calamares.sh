#!/bin/sh
# Rebuild Debian's Calamares with AIOS installer translations: Uzbek in the new alphabet (replaces uz),
# Turkmen (tk) and Khorezmian (uz@xorazm). Calamares compiles its language list in, so this is needed
# for the installer to offer Khorezmian. Output .debs go to $1 (default ../config/packages.chroot).
set -eu
H="$(cd "$(dirname "$0")" && pwd)"; TOP="$(cd "$H/../.." && pwd)"
OUT="${1:-$H/../config/packages.chroot}"; mkdir -p "$OUT"
W="$(mktemp -d)"; cd "$W"
apt-get source calamares
apt-get build-dep -y calamares
cd calamares-*/
cp "$TOP/aios-l10n/ts/calamares/calamares_uz.ts" lang/calamares_uz.ts
cp "$TOP/aios-l10n/ts/calamares/calamares_tk.ts" lang/calamares_tk.ts
cp "$TOP/aios-l10n/ts/calamares/calamares_uz@xorazm.ts" "lang/calamares_uz@xorazm.ts"
# Calamares also wants lang/python/<lang>/LC_MESSAGES/python.po for every language it lists.
# Start from Uzbek's if upstream has one, else an empty file; the installer's own screens use the .ts files above.
for l in tk uz@xorazm; do
  d="lang/python/$l/LC_MESSAGES"; mkdir -p "$d"
  if [ -f lang/python/uz/LC_MESSAGES/python.po ]; then cp lang/python/uz/LC_MESSAGES/python.po "$d/python.po"
  else printf 'msgid ""\nmsgstr ""\n"Content-Type: text/plain; charset=UTF-8\\n"\n"Language: %s\\n"\n' "$l" > "$d/python.po"; fi
done
# Add tk and uz@xorazm to the shipped language list (Calamares already handles names like sr@latin, ca@valencia)
python3 - <<'PY'
import re
p="CMakeLists.txt"; s=open(p).read()
m=re.search(r'set\(\s*_tx_complete\s+([^)]*)\)', s)
if not m: raise SystemExit("language list not found in CMakeLists.txt; add tk and uz@xorazm by hand")
langs=m.group(1).split()
for l in ("tk","uz@xorazm"):
    if l not in langs and l not in s: langs.append(l)
s=s[:m.start(1)]+" ".join(langs)+s[m.end(1):]
open(p,"w").write(s)
PY
dch --local +aios "AIOS installer translations: Uzbek (new alphabet), Turkmen, Khorezmian."
dpkg-buildpackage -b -us -uc
cp ../calamares_*_*.deb "$OUT/"
echo "Rebuilt Calamares in $OUT"
