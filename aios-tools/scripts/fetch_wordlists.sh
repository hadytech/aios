#!/bin/sh
# Install the wordlists AIOS ships, and fetch rockyou only when the user asks for it.
# Usage: sh fetch_wordlists.sh install      (SecLists without leaked passwords, dirb, dirbuster, wfuzz, local lists)
#        sh fetch_wordlists.sh rockyou      (downloads Kali's wordlists package and unpacks rockyou.txt.gz on request)
set -eu
HERE="$(cd "$(dirname "$0")/.." && pwd)"
DEST=/usr/share/wordlists
case "${1:-install}" in
  install)
    sudo apt-get install -y seclists dirb dirbuster wfuzz
    sudo mkdir -p "$DEST/aios-local"
    sudo cp "$HERE"/wordlists/aios-local/*.txt "$DEST/aios-local/"
    # Breach-derived lists are kept out of the default install.
    sudo mkdir -p /usr/share/seclists-leaked
    [ -d /usr/share/seclists/Passwords/Leaked-Databases ] && sudo mv /usr/share/seclists/Passwords/Leaked-Databases /usr/share/seclists-leaked/ || true
    sudo ln -sfn /usr/share/seclists "$DEST/seclists"
    sudo ln -sfn /usr/share/dirb/wordlists "$DEST/dirb"
    sudo ln -sfn /usr/share/dirbuster/wordlists "$DEST/dirbuster"
    sudo ln -sfn /usr/share/wfuzz/wordlist "$DEST/wfuzz"
    echo "Wordlists are in $DEST" ;;
  rockyou)
    tmp="$(mktemp -d)"; cd "$tmp"
    apt-get download wordlists
    dpkg-deb -x wordlists_*.deb x
    sudo install -m 0644 x/usr/share/wordlists/rockyou.txt.gz "$DEST/rockyou.txt.gz"
    echo "rockyou.txt.gz is in $DEST (breach data: use only for authorised audits)" ;;
  *) echo "usage: $0 install|rockyou" >&2; exit 1 ;;
esac
