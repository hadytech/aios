# Fast ISO rebuild (about 10 minutes instead of 90)

Used on 31 Dec 2026. Needs an existing full ISO built by `lb build` (or the previous release).

1. Mount the old ISO and its `live/filesystem.squashfs`, overlay a writable folder on top.
2. `packaging/build-aios-debs.sh OUT` rebuilds the AIOS packages; `fin5.sh` installs them into the overlay
   with `systemd-nspawn -D overlay` (run it that way, it is not meant for the host).
3. Calamares (installer translations compiled in): `cb3.sh`. GNOME Settings About page (AIOS text, social links,
   cards): `gccpatch.py` + `gcc2.sh` patch and rebuild `gnome-control-center`. Both run in a throwaway nspawn overlay.
4. `mkiso3.sh` squashes the overlay (zstd) and swaps it into the ISO with xorriso, and fixes the boot menu.
Paths inside the scripts are those of the build machine; adjust them first.
