#!/bin/sh
# Publish AIOS's own packages as a signed apt repository, so installed AIOS computers get AIOS
# updates (translations, look, assistant, tools) the same way they get Debian's.
#   GPG_KEY=<key id> OUT=/srv/aios-repo sh make-aios-repo.sh trixie <debs...>
# Then serve OUT over https and put AIOS's public key and the address into
# packaging/aios-desktop-defaults (aios.sources, keyring) before building the ISO.
# The signing key never goes on the ISO or the website, only its public half.
set -eu
CODENAME=$1; shift
OUT=${OUT:?set OUT}; KEY=${GPG_KEY:?set GPG_KEY}
mkdir -p "$OUT/conf"
cat > "$OUT/conf/distributions" <<D
Origin: AIOS
Label: AIOS
Codename: $CODENAME
Architectures: amd64 all
Components: main
SignWith: $KEY
Description: AIOS packages for Debian $CODENAME

Origin: AIOS
Label: AIOS-Security
Codename: $CODENAME-security
Architectures: amd64 all
Components: main
SignWith: $KEY
Description: AIOS security fixes for Debian $CODENAME
D
for deb in "$@"; do reprepro -b "$OUT" includedeb "$CODENAME" "$deb"; done
gpg --export "$KEY" > "$OUT/aios-archive-keyring.gpg"
echo "Repository ready in $OUT"
