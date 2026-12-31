#!/bin/sh
# Publish a new AIOS ISO and the AIOS packages. Run on the machine that holds the signing key.
#   GPG_KEY=<key id> sh publish-release.sh aios-1-amd64.iso SERVER:/var/www/aios.orqoyin.uz/public
set -eu
ISO=$1; DEST=$2; KEY=${GPG_KEY:?set GPG_KEY}
H=$(cd "$(dirname "$0")/.." && pwd)
WORK=$(mktemp -d)
cp "$ISO" "$WORK/"
( cd "$WORK" && sha256sum "$(basename "$ISO")" > SHA256SUMS && gpg --local-user "$KEY" --detach-sign --armor -o SHA256SUMS.sig SHA256SUMS )
SHA=$(cut -d' ' -f1 "$WORK/SHA256SUMS"); SIZE=$(du -h "$ISO" | cut -f1); FPR=$(gpg --with-colons --fingerprint "$KEY" | awk -F: '/^fpr/{print $10; exit}')
python3 - "$H/src/release.json" "$(basename "$ISO")" "$SIZE" "$SHA" "$FPR" <<'PY'
import json, sys, datetime
p, iso, size, sha, fpr = sys.argv[1:]
r = json.load(open(p)); r.update(iso=iso, size=size, sha256=sha, key_fingerprint=fpr, date=datetime.date.today().isoformat())
json.dump(r, open(p, "w"), ensure_ascii=False, indent=2)
PY
python3 "$H/src/build.py"
rsync -a --partial --progress "$WORK/" "$DEST/download/"
rsync -a --exclude /download/ --exclude /debian/ "$H/public/" "$DEST/"
install -m 644 "$H/public/download/index.html" "$DEST/download/index.html"
rm -rf "$WORK"
echo "Released $(basename "$ISO") ($SIZE)"
