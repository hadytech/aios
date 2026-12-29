# Offering AIOS's translations to GNOME and the other projects

These files hold only what the upstream teams don't have yet:

- Uzbek: strings the Uzbek team hadn't translated in Debian 13's copies (strings it already has are left out, so
  nothing of theirs is replaced), turned back into the official Uzbek Latin alphabet (oʻ gʻ sh ch),
  which GNOME's and Debian's Uzbek teams use. AIOS itself keeps the new alphabet.
- Turkmen: everything AIOS translated, since upstream Turkmen is close to empty.
- Khorezmian is not included: it has no language code that GNOME or Debian accept, so it stays in
  AIOS (uz@xorazm) until one is agreed.

All of it was translated by AI for AIOS. Teams expect a native speaker to have read every
string, so read them (or have them read) before uploading, and say in the first message that
they were AI-made and reviewed.

The files were made against the versions in Debian 13 (GNOME 48). Upstream has moved on, so
first bring each file up to the module's current template: download the module's .pot (or the
team's current .po) from its page and run
    msgmerge --previous -o merged.po current-uz.po ours/uz.po    # then review fuzzy entries

## GNOME (l10n.gnome.org): folder gnome/

- Uzbek team: active, coordinator Baxrom Raxmatov; the team's guide is at xinux.uz/l10n.
  Sign in on l10n.gnome.org, join the Uzbek (uz) team, then write to the coordinator before
  uploading, because the team decides what goes in.
- Turkmen team: has no active coordinator (last activity 2010). Joining it and asking GNOME's
  translation coordinators (GNOME Discourse, "Translation" category) to become its coordinator
  is the way to get Turkmen into GNOME at all.
- Upload: on each module's page for your language, Reserve, then Upload the .po.

## Other projects: folder other/

apt goes to Debian: a bug against apt with the .po attached is the usual way.
The others use their own sites (GitHub, GitLab or Weblate); check each project's
CONTRIBUTING or README for where translations go before sending.

STATS.tsv lists how many strings each module adds.
