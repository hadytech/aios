#!/usr/bin/env python3
"""Convert Uzbek text from the current Latin alphabet (oʻ gʻ sh ch) to the
new Latin alphabet used by AIOS (Ö Ğ Ş Ç).

Usage:
  uz_new_alphabet.py text "Oʻchirish"          -> Öçiriş
  uz_new_alphabet.py po in.po out.po            -> converts every msgstr

Placeholders (%s, %d, %1$s, {name}), markup tags (<b>) and words on the
KEEP list (product names such as GNOME Shell) are left untouched.
"""
import re
import sys

# All apostrophe-like marks used after o/g in Uzbek Latin text
TURNED = "\u02bb\u2018\u0060\u02bc\u2019'"
KEEP = {"Shell", "Flash", "Bluetooth", "Chrome", "Ethernet", "Wi-Fi", "WiFi",
        "GNOME", "Shift", "Ctrl", "Shortcut", "Touch", "Search", "Switch",
        "Chromebook", "Thunderbolt", "Shotwell", "Cheese"}

PROTECT = re.compile(r"(%(\d+\$)?[-+ #0']*\d*(\.\d+)?[sdiuxXfgclp%]|\{[^}]*\}|<[^>]+>|&[a-z]+;|\$\{[^}]*\})")
WORD = re.compile(r"[A-Za-z\u00C0-\u024F" + re.escape(TURNED) + r"]+")


def _convert_word(w: str) -> str:
    if w in KEEP:
        return w
    for k in KEEP:  # product name + Uzbek suffix, e.g. Shell'ga
        for mark in TURNED:
            if w.startswith(k + mark):
                return k + "\u02bc" + _convert_word(w[len(k) + 1:])
    out = w
    for mark in TURNED:
        out = out.replace("O" + mark, "Ö").replace("o" + mark, "ö")
        out = out.replace("G" + mark, "Ğ").replace("g" + mark, "ğ")
    # s'h / c'h written with an apostrophe are two sounds: keep them apart
    out = re.sub(r"(?<=[sScC])['\u02bc\u2019](?=[hH])", "\u02bc", out)
    out = out.replace("SH", "Ş").replace("Sh", "Ş").replace("sh", "ş")
    out = out.replace("CH", "Ç").replace("Ch", "Ç").replace("ch", "ç")
    # remaining plain apostrophes are the tutuq belgisi (hamza/ayn): ʼ
    out = out.replace("'", "\u02bc").replace("\u2019", "\u02bc")
    return out


QUOTED = re.compile(r"\u02bc(%(?:\d+\$)?[a-z]+|\{[^}]*\})\u02bc")


def convert(text: str) -> str:
    return QUOTED.sub(r"'\1'", _convert(text))


def _convert(text: str) -> str:
    pieces = []
    pos = 0
    for m in PROTECT.finditer(text):
        pieces.append(WORD.sub(lambda x: _convert_word(x.group(0)), text[pos:m.start()]))
        pieces.append(m.group(0))
        pos = m.end()
    pieces.append(WORD.sub(lambda x: _convert_word(x.group(0)), text[pos:]))
    return "".join(pieces)


def convert_po(src: str, dst: str) -> None:
    import polib
    po = polib.pofile(src)
    for e in po:
        if e.msgstr:
            e.msgstr = convert(e.msgstr)
        for k, v in list(e.msgstr_plural.items()):
            e.msgstr_plural[k] = convert(v)
    po.metadata["Language"] = "uz"
    po.header = (po.header or "") + "\nConverted to the Uzbek new Latin alphabet (Ö Ğ Ş Ç) for AIOS."
    po.save(dst)


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "text":
        print(convert(" ".join(sys.argv[2:])))
    elif len(sys.argv) == 4 and sys.argv[1] == "po":
        convert_po(sys.argv[2], sys.argv[3])
    else:
        print(__doc__)
        sys.exit(1)
