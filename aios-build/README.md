# AIOS build

Builds the AIOS ISO (live system and installer) with Debian live-build. See AUDIT.md for what is covered.

On a Debian 13 (trixie) amd64 machine with internet and about 60 GB free, with aios-branding/, aios-l10n/, aios-tools/ and aios-build/ side by side:

    sudo sh aios-build/build.sh

Options: --skip-tools (no hacker tools, much faster), --skip-calamares (installer stays in Debian's Uzbek), --skip-wallpapers.

To try it: `sudo sh aios-build/scripts/make-live-usb.sh aios-1-amd64.hybrid.iso /dev/sdX` (add --encrypt for an encrypted persistence partition), or start the ISO in a virtual machine.

| Path | What |
|---|---|
| auto/config | live-build settings: Debian 13, backports kernel, BIOS and UEFI GRUB, Secure Boot, firmware, zstd squashfs, boot options (Khorezmian locale, AIOS keyboard, Khorezm time zone) |
| config/package-lists/ | what goes into the image, by area |
| config/package-lists-maybe/ | names to confirm; check-packages.sh keeps those that exist |
| config/archives/ | apt pin for the backports kernel |
| config/hooks/ | locale and keyboard checks, Calamares setup, live dock, AIOS boot menu |
| config/includes.chroot/ | installer settings, AIOS finishing step, installer launcher |
| packaging/ | aios-desktop-defaults, aios-branding and aios-l10n packages; Calamares rebuild with AIOS translations |
| scripts/ | package name check, live USB with persistence |
