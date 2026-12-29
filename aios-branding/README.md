# AIOS branding

The look is described in DESIGN.md (IBM Plex type, Khiva turquoise, lapis, gold, night blue and sand). Everything here is original AIOS artwork except the ten photo wallpapers, which come from Wikimedia Commons under open licences (see wallpapers/CREDITS.md). No artwork shows people. On-screen text is Khorezmian in the new Latin alphabet.

## What is in it

| Folder | What | Goes to |
|---|---|---|
| logo/ | AIOS mark (eight-pointed Khorezm tile star around an A, gold dot for AI) in 16 to 1024 px, white/dark versions, lockup, login-screen logo | /usr/share/icons/hicolor, /usr/share/pixmaps |
| plymouth/aios/ | Boot, shutdown, reboot and update screens, disk-password prompt | /usr/share/plymouth/themes/aios |
| grub/aios/ | Boot menu theme (run grub/make-fonts.sh first to make the .pf2 fonts) | /boot/grub/themes/aios |
| calamares/branding/aios/ | Installer branding and five Khorezmian slides | /etc/calamares/branding/aios |
| wallpapers/ | sources.tsv (10 photos with author, licence, SHA-1 and a crop that keeps people out), make_wallpapers.py, CREDITS.md, GNOME picker XML, two original pattern wallpapers | /usr/share/backgrounds/aios |
| system/ | Desktop defaults (wallpaper, teal accent, dark style), login logo, os-release, /etc/issue, GRUB settings, fastfetch logo | see install-branding.sh |
| previews/ | Pictures of the boot, shutdown, disk-password, boot menu and pattern wallpapers | not installed |
| fonts/ | IBM Plex Sans, Mono, Serif and Sans Arabic (OFL) | /usr/share/fonts/aios |
| src/ | brand.py (colours, fonts), make_artwork.py (redraws all artwork), make_pattern_wallpapers.py | not installed |

## Build steps on the build machine

1. `python3 wallpapers/make_wallpapers.py` downloads the ten originals from Wikimedia Commons, checks each file's SHA-1, crops and writes 1920x1080 (and 3840x2160 where possible) JPEGs to wallpapers/out/. If a SHA-1 does not match, the photo changed on Commons and is skipped until someone checks it again.
2. `sh grub/make-fonts.sh` (needs grub-common; uses the Plex files in fonts/).
3. `sudo sh install-branding.sh /path/to/chroot` (or no argument for the running system).
4. Add `branding: aios` to /etc/calamares/settings.conf.

Default wallpaper is the Itchan Kala wall in Khiva (light style) and the Kyzylkum night (dark style). If the photos were not built, the script falls back to the pattern wallpaper.

## Licence

AIOS artwork: CC BY-SA 4.0. Photos: each under its own licence, listed in wallpapers/CREDITS.md, which must ship with the OS.
