#!/usr/bin/env python3
"""Rebuild every uz@xorazm.po/.mo (Oghuz Khorezmian) from the Turkmen catalogs. Old files go to /root/aios-test/xorazm-old/."""
import glob, os, shutil, sys, polib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from oghuz import convert
PO = "/root/aios/aios-l10n/po"
BAK = "/root/aios-test/xorazm-old"
tot = chg = keep = 0
for d in sorted(glob.glob(PO + "/*/")):
    tkp, xop = d + "tk.po", d + "uz@xorazm.po"
    if not (os.path.exists(tkp) and os.path.exists(xop)):
        continue
    os.makedirs(BAK + "/" + os.path.basename(d.rstrip("/")), exist_ok=True)
    for f in ("uz@xorazm.po", "uz@xorazm.mo"):
        if os.path.exists(d + f) and not os.path.exists(BAK + "/" + os.path.basename(d.rstrip("/")) + "/" + f):
            shutil.copy2(d + f, BAK + "/" + os.path.basename(d.rstrip("/")) + "/" + f)
    tk = polib.pofile(tkp); xo = polib.pofile(xop)
    tmap = {(e.msgctxt or "", e.msgid): e for e in tk if not e.obsolete}
    for e in xo:
        if e.obsolete:
            continue
        tot += 1
        t = tmap.get((e.msgctxt or "", e.msgid))
        if not t:
            keep += 1; continue
        if e.msgid_plural:
            ok = False
            for k, v in t.msgstr_plural.items():
                if v and v != e.msgid_plural and v != e.msgid:
                    e.msgstr_plural[k] = convert(v, e.msgid + " " + e.msgid_plural); ok = True
            chg += ok; keep += (not ok)
        elif t.msgstr and t.msgstr != e.msgid:
            e.msgstr = convert(t.msgstr, e.msgid); chg += 1
        else:
            keep += 1
        if "fuzzy" in e.flags: e.flags.remove("fuzzy")
    xo.save(xop); xo.save_as_mofile(d + "uz@xorazm.mo")
print("strings", tot, "rebuilt from Turkmen", chg, "kept as they were", keep)
