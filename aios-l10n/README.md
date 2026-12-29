# AIOS localization

Languages: Khorezmian (`uz@xorazm`, default), Uzbek (`uz`, new Latin alphabet Ö Ğ Ş Ç), Turkmen (`tk`).
Khorezmian follows the doc "Khorezmian written standard for AIOS", approved by Hidaayah for v1 on 29 Dec 2026.

## Status (29 Dec 2026, updated)

| Part | Strings | Uzbek (new alphabet) | Turkmen | Khorezmian |
|---|---|---|---|---|
| GNOME Shell 48 (desktop) | 718 | 718, gaps filled | 718 | 718 |
| Calamares (installer) | 882 | converted | 882 | 882 |
| Nautilus 48 (Files) | 1,137 | 1,137, gaps filled | 1,137 | 1,137 |
| GNOME Control Center 48 (Settings) | 2,119 | 2,119, 51 fuzzy fixed | 2,119 | 2,119 |
| Console 48 (Terminal) | 104 | converted | 104 | 104 |
| Text Editor 48 | 286 | gaps filled | 286 | 286 |
| Calendar 48 | 305 | converted | 305 | 305 |
| Disks (main branch) | 754 | gaps filled | 754 | 754 |
| Software 48 | 1,135 | gaps filled | 1,135 | 1,135 |
| System Monitor 48 | 361 | gaps filled | 361 | 361 |
| Archive Manager (file-roller) | 301 | new, no upstream Uzbek | 301 | 301 |
| Document Viewer (Papers) | 417 | gaps filled | 417 | 417 |
| Image Viewer (Loupe) | 215 | converted | 215 | 215 |
| Characters | 55 | converted | 55 | 55 |
| Clocks | 150 | gaps filled | 150 | 150 |
| Weather | 48 | converted | 48 | 48 |
| Disk Usage Analyzer (baobab) | 78 | gaps filled | 78 | 78 |
| Contacts | 215 | converted | 215 | 215 |
| Maps 48 | 457 | gaps filled | 457 | 457 |
| AIOS own screens (assistant, voice match, first start, updates) | 85 | new | 85 | 85 |
| Logs | 127 | converted | 127 | 127 |
| Connections (remote desktop) | 96 | converted | 96 | 96 |
| Camera (Snapshot) | 94 | converted | 94 | 94 |
| Fonts | 207 | converted | 207 | 207 |
| Passwords and Keys (Seahorse) | 577 | 155 missing filled | 577 | 577 |
| Welcome tour | 23 | converted | 23 | 23 |
| Keyring unlock prompts (gnome-keyring) | 99 | converted | 99 | 99 |
| Admin password prompts (polkit) | 27 | new, no upstream Uzbek | 27 | 27 |
| App permission requests (xdg-desktop-portal-gnome) | 74 | gaps filled | 74 | 74 |
| App permission requests (xdg-desktop-portal) | 50 | new, no upstream Uzbek | 50 | 50 |
| OpenVPN add-on (NetworkManager-openvpn) | 305 | new, no upstream Uzbek | 305 | 305 |
| System service permission prompts (systemd) | 257 | new, no upstream Uzbek | 257 | 257 |
| Disk and USB permission prompts (udisks2) | 641 | new, no upstream Uzbek | 641 | 641 |
| Software update service (PackageKit) | 427 | new, no upstream Uzbek | 427 | 427 |
| NetworkManager (permission prompts, connection states, all setting descriptions, nmcli and nmtui help, menus and messages) | 2,500 of 2,500 | 2,500 new | 2,500 | 2,500 |
| Debian package tool (apt) | 766 | new, no upstream Uzbek | 766 | 766 |
| Firmware updates (fwupd) | 1,073 | new, no upstream Uzbek | 1,073 | 1,073 |
| Shared buttons and dialogs for all apps (libadwaita) | 141 | converted, gaps filled | 141 | 141 |
| Desktop helpers (gnome-desktop) | 31 | converted, fixed | 31 | 31 |
| Home folder names (xdg-user-dirs) | 8 | kept English by choice | 8 kept English | 8 kept English |
| Folder rename prompt (xdg-user-dirs-gtk) | 11 | new | 11 | 11 |
| GTK 4: open, save, print, color, font, places and app dialogs, keyboard key names, font feature names, accessibility labels, developer inspector and command-line tools | 1,728 of 1,764 | 1,339 gaps filled | 1,728 | 1,728 |
| First-start setup screens (gnome-initial-setup) | 135 | converted, 24 fixed | 135 | 135 |
| Bluetooth pairing and file transfer (gnome-bluetooth) | 93 | converted, 17 fixed or filled | 93 | 93 |
| Online accounts (gnome-online-accounts) | 165 | converted, 16 fixed or filled | 165 | 165 |

Total new strings per language: 19,469 (Turkmen and Khorezmian each). Uzbek also has 5,675 new strings for the system services and folder names above, plus 1,339 filled gaps in GTK 4.

Terminal commands stay English in every language: command names, options, argument names (FILE, DEVICE, <value>), usage syntax and config keys are never translated. Only the words around them are.

Home folder names stay English (Desktop, Downloads, Documents and so on) in all three languages, by Hidaayah's choice on 29 Dec 2026, so terminal paths match English guides and scripts. The sidebar and dialogs around them are still translated.

NetworkManager's nmcli and nmtui help keeps every command, option, argument placeholder and example line in English; only the explanations, labels like Usage and Examples, and messages are translated. New default profile names are translated (Wi-Fi ulanishi 1, Wi-Fi birikmesi 1, Wi-Fi ulanışı 1).

Still to do: Debian's debconf prompts. Neither Debian's source server (salsa.debian.org) nor its package archive (deb.debian.org) can be reached from the build machine, so debconf's files need fetching from another computer. GTK 4's 36 Windows-only messages are skipped on purpose, because they never show on Linux. Physical key names (Tab, Enter, Home, Page_Up and so on) stay English to match the keycaps; media and special keys are translated. Paper sizes in the print dialog keep their standard codes (A4, B5, US Letter); only words like envelope and photo are translated.

## Files

- `glossary/aios-glossary.tsv` — 147 core OS and security terms in Uzbek, Khorezmian and Turkmen. Use these terms first.
- `po/<package>/uz.po` — Uzbek converted to the new alphabet, with missing and fuzzy strings translated.
- `po/<package>/tk.po`, `tk.mo` — Turkmen.
- `po/<package>/uz@xorazm.po`, `uz@xorazm.mo` — Khorezmian.
- `po/<package>/translations-tk-xorazm.json` — translations by active-string number, used by the build script.
- `ts/calamares/` — installer files in Qt .ts format (uz, tk, uz@xorazm).
- `tools/uz_new_alphabet.py` — converts Uzbek text, .po files to the new alphabet. Fixed 29 Dec 2026: it no longer turns the apostrophe in number formats like %'d into ʼ (84 such strings in Nautilus, Settings and Bluetooth were repaired).
- `tools/build_po.py template.po translations.json outdir [package]` — builds tk and uz@xorazm .po/.mo (obsolete entries dropped; strings missing from the JSON stay untranslated, so a package can be built in parts).
- `tools/ts_tool.py` — converts, dumps and builds Calamares .ts files.
- `po/aios/aios.pot` — template for AIOS's own screens; the English text there is only the developer key, users never see it.
- `sources/` — upstream files used as templates (from GNOME's and Calamares' GitHub mirrors).

Note: the Extensions app's strings are part of GNOME Shell and are already covered there.

## Review

- Turkmen: machine-assisted draft, needs a native Turkmen reviewer before release.
- Khorezmian: written to the approved standard; Hidaayah approves strings.
- Every file was checked for placeholders (%s, %d, %'d, %1$s, markup), menu access keys (_), keyword lists ending in ";", Cyrillic letters and old-alphabet spellings.
- Translations of GNOME and Calamares keep the upstream program's license so they can be sent upstream.
