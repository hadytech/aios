#!/usr/bin/env python3
"""Turn AIOS Uzbek (Ö Ğ Ş Ç) back into the official Uzbek Latin alphabet (Oʻ Gʻ Sh Ch), the
script GNOME's and Debian's Uzbek teams use, so AIOS's translations can be offered upstream.
  uz_official_alphabet.py text "Öçiriş"        -> Oʻchirish
  uz_official_alphabet.py po in.po out.po        -> converts every msgstr
Placeholders, markup and the tutuq belgisi ʼ are kept."""
import re, sys

PROTECT = re.compile(r"(%(\d+\$)?[-+ #0']*\d*(\.\d+)?[sdiuxXfgclp%]|\{[^}]*\}|<[^>]+>|&[a-z]+;|\$\{[^}]*\})")
OK = "\u02bb"   # oʻ gʻ: turned comma


def _word(w):
    up = w.isupper() and len(w) > 1
    out = []
    for ch in w:
        if ch == "Ö": out.append("O" + OK)
        elif ch == "ö": out.append("o" + OK)
        elif ch == "Ğ": out.append("G" + OK)
        elif ch == "ğ": out.append("g" + OK)
        elif ch == "Ş": out.append("SH" if up else "Sh")
        elif ch == "ş": out.append("sh")
        elif ch == "Ç": out.append("CH" if up else "Ch")
        elif ch == "ç": out.append("ch")
        else: out.append(ch)
    return "".join(out)


def convert(text):
    pieces, pos = [], 0
    word = re.compile(r"[A-Za-z\u00C0-\u024F\u02bb\u02bc]+")
    for m in PROTECT.finditer(text):
        pieces.append(word.sub(lambda x: _word(x.group(0)), text[pos:m.start()]))
        pieces.append(m.group(0))
        pos = m.end()
    pieces.append(word.sub(lambda x: _word(x.group(0)), text[pos:]))
    return "".join(pieces)


def convert_po(src, dst):
    import polib
    po = polib.pofile(src)
    for e in po:
        if e.msgstr:
            e.msgstr = convert(e.msgstr)
        for k, v in list(e.msgstr_plural.items()):
            e.msgstr_plural[k] = convert(v)
    po.metadata["Language"] = "uz"
    po.save(dst)


if __name__ == "__main__":
    if sys.argv[1] == "text":
        print(convert(sys.argv[2]))
    else:
        convert_po(sys.argv[2], sys.argv[3])
