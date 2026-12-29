#!/usr/bin/env python3
"""Build Turkmen (tk) and Khorezmian (uz@xorazm) .po files from a template .po
and a JSON file of translations {index: [turkmen, khorezmian]}.

Usage: build_po.py template.po translations.json outdir [package]
Obsolete entries are dropped; indices count active entries in file order.
"""
import json, sys, datetime
import polib

LANGS = {
    0: ("tk", "Turkmen", "Türkmen dili"),
    1: ("uz@xorazm", "Khorezmian (Oghuz, AIOS draft standard)", "Xorazm tili"),
}

def main(template, trfile, outdir, package="gnome-shell"):
    tr = json.load(open(trfile))
    for col, (code, name, native) in LANGS.items():
        po = polib.pofile(template)
        po.header = (f"{name} translation for {package}, made for AIOS.\n"
                     f"This file is distributed under the same license as the {package} package.\n"
                     "Draft: machine-assisted by Claude, needs review by native speakers"
                     + ("; follows the AIOS Khorezmian standard approved by Hidaayah for v1." if col else "."))
        now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M%z")
        po.metadata.update({
            "Language": code,
            "Language-Team": f"AIOS {native}",
            "Last-Translator": "AIOS translation team",
            "PO-Revision-Date": now,
            "Plural-Forms": "nplurals=1; plural=0;",
            "X-Generator": "AIOS build_po.py",
        })
        for e in [e for e in po if e.obsolete]:
            po.remove(e)
        for i, e in enumerate(po):
            text = tr.get(str(i), ["", ""])[col]
            if 'fuzzy' in e.flags:
                e.flags.remove('fuzzy')
            e.previous_msgid = None
            if e.msgid_plural:
                e.msgstr_plural = {0: text}
            else:
                e.msgstr = text
        out = f"{outdir}/{code}.po"
        po.save(out)
        po.save_as_mofile(f"{outdir}/{code}.mo")
        print(out, len(po.translated_entries()), "of", len(po))

if __name__ == "__main__":
    main(*sys.argv[1:5])
