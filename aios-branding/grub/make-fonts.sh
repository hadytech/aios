#!/bin/sh
# Make the GRUB fonts the AIOS theme uses (IBM Plex). Run on the build machine (needs grub-common).
# Uses the Plex files shipped in ../fonts, so no extra font package is needed.
set -eu
H="$(cd "$(dirname "$0")" && pwd)"; D="$H/aios"; F="$H/../fonts"
grub-mkfont -s 22 -o "$D/ibm-plex-sans-22.pf2"          "$F/IBMPlexSans-Regular.ttf"
grub-mkfont -s 22 -o "$D/ibm-plex-sans-semibold-22.pf2" "$F/IBMPlexSans-SemiBold.ttf"
grub-mkfont -s 16 -o "$D/ibm-plex-sans-16.pf2"          "$F/IBMPlexSans-Regular.ttf"
grub-mkfont -s 14 -o "$D/ibm-plex-sans-14.pf2"          "$F/IBMPlexSans-Regular.ttf"
grub-mkfont -s 16 -o "$D/ibm-plex-mono-16.pf2"          "$F/IBMPlexMono-Regular.ttf"
echo "GRUB fonts written to $D"
