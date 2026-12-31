# AIOS

AIOS is a Debian 13 (trixie) based operating system for security work, with the newest stable kernel, an offline AI assistant built into the system, and an interface in Khorezmian (Oghuz), Uzbek (new Latin alphabet) and Turkmen.

## Folders

- `aios-build/` live-build ISO setup, Calamares installer, security and update settings, AIOS packages (`packaging/`). Read `aios-build/AUDIT.md` first.
- `aios-branding/` logo, boot and shutdown screens, boot menu, installer slides, wallpapers script, design rules (`DESIGN.md`).
- `aios-l10n/` translations (uz@xorazm, uz, tk), locale files, glossary, upstream package for GNOME and Debian.
- `aios-tools/` catalogue of security tools and wordlists, with build scripts.
- `aios-assistant/` aiosd, the `aios` command, assistant window, search provider, owner-only voice assistant (TinyASR).
- `aios-site/` static site for aios.orqoyin.uz and server scripts (`server/deploy.sh`, `server/publish-release.sh`).

## Building

Build on a Debian 13 machine or container with about 60 GB free disk:

    sudo ./aios-build/build.sh

Model files, the archive signing key and built images are not kept in this repository.

## License

This project is licensed under the GNU General Public License v3.0. See [LICENSE](LICENSE).
