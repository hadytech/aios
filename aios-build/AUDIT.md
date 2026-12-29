# AIOS readiness check (29 Dec 2026)

Four uses checked: booting, live boot to try before installing, installing, and daily use.

## What was already there

Translations (19,469 strings per language in aios-l10n), the tool catalog and metapackage list (aios-tools), and the look (aios-branding: logo, boot screens, boot menu, installer branding, wallpapers). Missing was everything that turns these into a bootable system: no ISO build setup, no package lists, no locale for Khorezmian, no keyboard layout with Ö Ğ Ş Ç, no installer settings, no way to install the translations into the system, no drivers or apps chosen, no live persistence, no security or update settings. The tool metapackages also lacked debian/rules and changelog, so they could not be built.

## What I added (aios-build/)

| Use | Added |
|---|---|
| Booting | live-build config for Debian 13 (auto/config); newest stable kernel from trixie-backports (pinned in the ISO and the installed system); BIOS and UEFI both through GRUB; Secure Boot (shim-signed, signed GRUB, signed kernel); microcode (Intel, AMD); Plymouth AIOS theme in the initramfs; disk password screen |
| Live boot | Khorezmian boot menu replacing live-build's English one: try without installing, try and keep changes (persistence), install, safe graphics mode, try with encrypted saved changes, memory test, UEFI settings; scripts/make-live-usb.sh writes the ISO and adds an optional encrypted persistence partition; installer launcher in the live dock; the "install" menu entry opens the installer by itself |
| Installing | Calamares on Debian's tested setup, with AIOS branding and settings: whole-disk install with full-disk encryption ticked by default, btrfs with @, @home, @cache, @log subvolumes (snapshot-ready), EFI partition, no swap partition (compressed RAM instead), user in sudo, printer, scanner, Bluetooth and Wireshark groups, no root password, Khorezm time zone, no internet look-ups; finishing step writes full Debian sources (main, contrib, non-free, non-free-firmware, security, backports) and removes live-only parts; packaging/rebuild-calamares.sh rebuilds the installer with the Uzbek (new alphabet), Turkmen and Khorezmian translations |
| Language | Khorezmian locale uz_UZ.UTF-8@xorazm (compiled and tested here: "Ikkinji gün 29 Dekabr 2026"); Uzbek and Turkmen locales; fallback chain so untranslated programs show Uzbek or Khorezmian instead of English; AIOS keyboard variant "Özbek (AIOS)" with Ö Ğ Ş Ç Ä Ü ı Ñ ʼ ʻ on AltGr (compiled and tested here) plus Turkmen layout; packaged translations (aios-l10n) mapped to each program's translation file name, with Debian's files kept aside |
| Look | IBM Plex for interface, terminal, reading and Arabic; Khiva turquoise accent in GTK apps, GNOME teal in the shell; one design system across boot, installer and desktop (aios-branding/DESIGN.md) |
| Hardware | firmware for Intel, Realtek, Atheros, Broadcom, MediaTek and TI Wi-Fi, AMD and Intel graphics, Intel sound (SOF), Bluetooth; Mesa and video acceleration; NVIDIA through the aios-nvidia command (driver plus Secure Boot key enrolment); PipeWire sound with Bluetooth audio; printing (CUPS, driverless and all drivers) and scanning; laptop power profiles, thermald, sensors, fingerprint login; phones and cameras; firmware updates (fwupd) |
| Daily apps | Firefox ESR (Uzbek language pack, telemetry off, tracking protection, HTTPS-only), Thunderbird, LibreOffice with Uzbek spell check, Totem and Rhythmbox, Sound Recorder, codecs (GStreamer good, bad, ugly, libav, VA-API, FFmpeg), GNOME Software with Flathub, Backups (Déjà Dup) and Timeshift snapshots |
| 8 GB smoothness | zram compressed swap (half of RAM), systemd-oomd, memory tuning for zram |
| Security and privacy | AppArmor with extra profiles, firewall on (deny incoming), automatic security updates, needrestart, kernel hardening sysctl, rarely used risky kernel modules blocked, random Wi-Fi MAC while scanning and per network, no connectivity check, location off, no problem reports, notifications hidden on the lock screen, no autorun of media, screen lock after 5 minutes |
| Accessibility | Orca screen reader with espeak-ng voices (it has Uzbek and Turkmen), braille (brltty) |
| Checks | scripts/check-packages.sh checks every package name against Debian 13 + backports before the long build; a build hook stops the build if the Khorezmian locale or AIOS keyboard is missing and warns about translation files no program would load |

build.sh runs it all in order on a Debian 13 machine.

## What still needs work (not done in this round)

- Done Dec 29: the offline AI (aiosd), the aios command, the assistant window, top bar search and the owner-only voice assistant are written in ../aios-assistant (see its README). build.sh step 4 builds the AI engines from source, downloads and checks the models, and makes aios-assistant, aios-ai-runtime and aios-ai-models. Still to do on a real machine: the window (no GTK here), real model speed on 8 GB, voice match accuracy with real voices, Khorezmian speech (whisper has no Khorezmian, so it listens as Uzbek; espeak-ng speaks Khorezmian with its Turkmen voice until a Piper voice is trained), and a 'Hey AIOS' wake word (v1 uses Super+Alt+Space).
- The ISO grows by about 3.2 GB with the AI models, to roughly 7 to 8 GB with the default tools. It still fits a 16 GB USB stick.
- The plan described a read-only signed system image with A/B updates (mkosi). This build is classic live-build with the backports kernel and normal apt updates; the signed image is a later step.
- Apps outside the translated list (Firefox, Thunderbird, LibreOffice, Totem, Rhythmbox, Timeshift, Orca and others) have no Khorezmian or Turkmen translation; they fall back to Uzbek, and some have Uzbek only in the old alphabet. Thunderbird may have no Uzbek at all.
- Khorezmian day names are Hidaayah's (bazar gün … altınjı gün, 29 Dec 2026); Hidaayah chose gün (with g, never kün) and dördünji, applied to all Khorezmian text; jumʼa uses ʼ (her choice). The new boot menu and installer words wait for approval.
- The firmware screen for Secure Boot key enrolment (MOK) is in English; it belongs to the PC's firmware and cannot be translated.

## What can only be confirmed by building and booting a real machine

- The exact Debian package names (check-packages.sh reports any that do not exist).
- That live-build makes a GRUB BIOS boot for the ISO (grub-pc) on this live-build version.
- That the boot menu, persistence and encrypted persistence work on real USB sticks.
- Secure Boot on real firmware, and NVIDIA key enrolment.
- That Calamares with Debian's settings plus AIOS's settings installs, encrypts and boots, and that the rebuilt Calamares shows Khorezmian.
- Wi-Fi, sound, sleep, battery and touchpad on real laptops; GPU drivers.
- That GNOME shows the Khorezmian language and the AIOS keyboard with readable names, and that untranslated programs fall back to Uzbek.
- Smoothness on an 8 GB machine.

## Security gaps closed (Dec 29, Hidaayah: "Close the gaps")

- Disk: LUKS2 (Argon2id) instead of LUKS1, with a separate 1 GB /boot that is not encrypted, so
  GRUB never unlocks the disk. The installed system switches from initramfs-tools to dracut
  (packages kept in the image by hook 0600, swapped in by postinstall) so systemd-cryptsetup can
  unlock with the TPM. "Disk unlock with the security chip" (aios-security-chip) makes a recovery
  key, then binds the disk key to TPM 2.0 + PIN + Secure Boot state (PCR 7). A notice after the
  first login offers it when a TPM is present. Postinstall removes any key file Calamares might
  leave next to the kernel. To check on a real build: Calamares honours partitionLayout with
  noEncrypt for /boot; dracut + Plymouth show the PIN prompt; the TPM unlock works.
  Remaining weakness: the initramfs on /boot is not signed, so someone with the laptop twice could
  change it to capture the PIN. A signed unified kernel image (with the signed system image) closes this.
- USB: USBGuard with GNOME's lock-screen protection: devices present at start and new ones while
  unlocked work as usual; new devices plugged in while the screen is locked are blocked (a
  keyboard is still let through if none is connected). polkit lets the signed-in admin's session
  drive it. To check on hardware: GNOME's blocking with this USBGuard setup.
- Apps: Firefox, Thunderbird and LibreOffice come from Flathub, sandboxed, installed into the
  image by hook 0700 and updated daily (aios-flatpak-update.timer and GNOME Software).
  LibreOffice sees only Documents, Downloads and Desktop; Thunderbird only Downloads; other files
  go through the file chooser. Camera, microphone, location and notifications are asked and shown
  in Settings > Apps. Firefox privacy policies go to its Flatpak system config. GNOME's own apps
  stay Debian packages, because the AIOS translations are for them; they get AppArmor and the
  portals they use, but no per-app prompts. The ISO grows by about 1.5 GB.
- Not done: the signed read-only system image with A/B updates (mkosi), still the biggest gap.

## Updates keep AIOS AIOS (Dec 29)

- Name: os-release is rebuilt from Debian's own file after every base-files update
  (make-os-release, dpkg trigger), so it says AIOS and carries Debian's real code name;
  unattended-upgrades and apt tools need that code name (it was missing before).
- Look: theme, fonts, boot screen, boot menu theme, wallpapers and defaults are in AIOS packages
  and AIOS paths (90_/91_/93_ schema overrides, /etc/default/grub.d/aios.cfg, plymouthd.conf),
  which Debian updates don't touch. apt keeps AIOS's config files on conflicts (--force-confold).
- Languages: the uz@xorazm locale source is AIOS's own file and locale.gen keeps its line; the
  keyboard variant is re-added by a trigger whenever xkb-data changes. Translations: after any
  package brings new translations, a trigger rebuilds uz@aios and tk@aios: AIOS's strings first,
  then Debian's newer strings (Uzbek ones turned into the new alphabet). LANGUAGE puts them before
  Debian's, in profile.d and /etc/default/locale (so GDM, the console and ssh get it too).
  New untranslated strings are listed by aios-l10n-status for the next translation round.
- Security fixes: apt checks every hour and installs Debian security fixes and the backports
  kernel (with firmware and the NVIDIA driver pinned beside it) by itself; AIOS then asks for a
  restart. Flatpak apps (browser, mail, office) update every hour.
- Everything else (point releases, AIOS's own packages) waits in Software as a system update.
- Rollback: Timeshift snapshot before packages change (at most hourly, 5 kept) plus 3 daily.
- New Debian release: aios-release-upgrade NEW_CODENAME (only once Debian calls it stable;
  checks, snapshot, new code name in sources and kernel pin, upgrade keeping AIOS files, AIOS steps
  again, final check).
- Still needed: an AIOS package server. Without it, AIOS's own packages (translations, look,
  assistant) can't be updated on installed computers. scripts/make-aios-repo.sh makes the signed
  repository; it needs a place to host it and a signing key.
- Kernel and CVEs: the newest stable kernel comes from Debian backports, which follows the newest
  kernel within days to a couple of weeks; Debian's own stable kernel gets security fixes faster but is older.
- To check on a real machine: APT::Periodic "always", u-u origins for backports, Timeshift config
  keys, the release upgrade on a test install.

## USB rules, as Hidaayah set them (Dec 29)

- Boot menu and disk unlock: USB blocking isn't running yet, so any keyboard or mouse works there.
- Devices plugged in the first time the system starts, and every device the owner allows later,
  are remembered and work everywhere, the lock screen included.
- A new device plugged in while unlocked is blocked until the owner presses Allow; a device that is
  a keyboard and also something else gets a warning (the usual BadUSB and Rubber Ducky shape).
  While locked, new devices are blocked without asking and offered after unlocking.
- Broken built-in keyboard with no approved spare: the boot menu entry "allow new USB keyboard
  and mouse once" starts AIOS once with blocking off; the disk still needs its PIN or passphrase.
- To check on hardware: USBGuard's D-Bus signals and permanent rules with aios-usb-agent; the GRUB
  entry's command line on a btrfs + LUKS2 install.

## Website and update server: ../aios-site (Dec 29)

- Static site for aios.orqoyin.uz in Khorezmian (/), Uzbek (/uz/) and Turkmen (/tk/): home,
  download (checksums, signature check, USB and boot steps), updates, help. No JavaScript, cookies,
  analytics or outside requests; fonts and images are served by the site.
- server/: nginx config (HTTPS, strict security headers, no access logs), deploy.sh, and
  publish-release.sh (signs SHA256SUMS, updates the download page). The apt repository lives at
  /debian; installed AIOS turns it on when the public key is in packaging/keys/.
