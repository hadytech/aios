# AIOS design system

One look from the first boot screen to the desktop: the same type, the same colours, the same star.

## Type: IBM Plex

| Use | Font | Where it is set |
|---|---|---|
| Interface text | IBM Plex Sans 11 | GNOME font-name, Calamares stylesheet, Plymouth and GRUB text, installer slides |
| AIOS wordmark, terminal, code | IBM Plex Mono (SemiBold for the wordmark) | logo lockup, GNOME monospace-font-name, GRUB terminal |
| Reading (documents, long text) | IBM Plex Serif 11 | GNOME document-font-name, fontconfig serif |
| Arabic script | IBM Plex Sans Arabic, then Amiri | fontconfig rule for lang=ar |

Why Plex: it is not the default of Windows (Segoe UI), macOS (San Francisco), GNOME (Adwaita Sans, based on Inter, and Cantarell before it), Ubuntu (Ubuntu), KDE or Android (Noto, Roboto). It covers every letter AIOS needs: Ö Ğ Ş Ç Ä Ü ı Ñ ʼ ʻ for Khorezmian and Uzbek, Ň Ž Ý for Turkmen, Uzbek Cyrillic (Ў Қ Ғ Ҳ), and it has a matching Arabic. Sans, Mono, Serif and Arabic are one family, so everything feels related. Its slightly technical, engineered character suits a hacker OS. Licence: SIL Open Font License 1.1 (fonts/OFL.txt).

Programs that ask for Segoe UI, San Francisco, Helvetica Neue, Cantarell, Adwaita Sans or Ubuntu get IBM Plex Sans instead.

## Colours

| Token | Name | Hex | Use |
|---|---|---|---|
| accent | Firuza (Khiva tile turquoise) | #19B3C2 | brand accent, selections, buttons on dark |
| accent-deep | Firuza dark | #0C7480 | links and accent text on light backgrounds (4.75:1 on Qum) |
| accent-button | Firuza button | #0F808C | button background with white text (4.68:1) |
| secondary | Lojuvard (lapis) | #1B3A8C | inner ring of the star, secondary surfaces |
| highlight | Oltin (gold) | #E3B04B | the AI dot, progress bars, attention |
| danger | Anor (pomegranate) | #D2473B | errors, destructive actions |
| dark-base | Tun (night) | #08112A | dark backgrounds, boot screens |
| dark-surface | | #0D1838 / #13224A | panels and fields on dark |
| dark-text | | #F0F4FA / #96A5BE | text and secondary text on dark (16.9:1 / 7.5:1) |
| light-base | Qum (sand) | #F4EEE2 | light backgrounds |
| light-text | Siyoh (ink) | #14213D | text on light (13.8:1) |

All text pairs meet WCAG AA contrast (4.5:1) or better.

GNOME Shell accent is set to GNOME's teal (#2190A4), the closest of GNOME's built-in accents; GTK 4 and GTK 3 apps get the exact AIOS turquoise through /etc/skel/.config/gtk-4.0/gtk.css and gtk-3.0/gtk.css. Dark style is the default.

## Shapes and motif

The mark is an eight-pointed Khorezm tile star (two squares), a lapis octagon ring, a white "A" with rounded ends and a gold dot for AI. Background pattern: a faint tiling of the same star on a night-blue gradient. Corners: 6 px on small controls, 8 px on buttons, 12 px on fields and cards. No pictures of people anywhere.

## Language on screen

Khorezmian in the AIOS new Latin alphabet by default; commands, options and file names stay English.

## Where each piece lives

src/brand.py holds the colours and fonts; src/make_artwork.py redraws every logo, boot screen, boot menu image, installer image and preview from it; src/make_pattern_wallpapers.py draws the two pattern wallpapers.
