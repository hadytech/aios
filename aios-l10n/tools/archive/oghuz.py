#!/usr/bin/env python3
"""Khorezmian (uz@xorazm), OGHUZ variety, from the Turkmen catalogs.

Why: the Khorezmian written for AIOS must use Oghuz words and suffixes (dative -a/-ä, not -ga/-gä;
d-/g- initials; -yar/-ýär verbs; -lar plurals), never the Kipchak or Karluk forms. Turkmen is the
Oghuz language we have complete translations for (19,469 strings), so Khorezmian is built from it:
  1. letters: Turkmen letters -> the AIOS alphabet (ý->y, y->ı, ň->ng, ž->j, w->v, ...);
  2. function words the Khorezmian standard writes its own way (we->vä, bilen->bilän, ýa-da->yaki);
  3. fixed terms from the glossary (haş, muhaddid, operatsion dizim, days of the week);
  4. g between back vowels is written ğ.
Placeholders (%s, {x}, <b>, &amp;, URLs, $VARS, --options) and words that are in the English
source (brand names, commands) are never touched.

All lexical decisions are in the tables below: change a line, run again.
"""
import re

# --- 2/3. word-level replacements, written in TURKMEN on the left, Khorezmian (final spelling) on the right.
# Applied to whole words including their suffixes; the suffix vowels are re-harmonised to the new stem.
TERMS = [
    ("operasion ulgam", "operatsion dizim"), ("ulgam", "dizim"),
    ("heş", "haş"), ("howp salyjy", "muhaddid"),
    # fixed Khorezmian terms of the AIOS glossary (nouns and adjectives; verbs keep their Oghuz form)
    ("howpsuzlyk", "xavfsizlik"), ("howpsuz", "xavfsiz"), ("gizlinlik", "maxfiylik"), ("rugsat", "ruxsat"),
    ("hüjüm", "hujum"), ("gowşaklyk", "zaiflik"), ("zyýanly programma", "zararlı dastur"), ("programma", "ilava"),
    ("penjire", "ayna"), ("iş meýdany", "iş maydanı"), ("ýokarky panel", "yuqarı panel"), ("umumy syn", "umumiy göriniş"),
    ("giňeltme", "qoşımça"), ("bukja", "papka"), ("ulanyjy", "faydalanuvçı"), ("açar söz", "parol"), ("sessiýa", "seans"),
    ("düşündiriş", "tavsif"), ("ýalňyşlyk", "xata"), ("kömek", "yardam"), ("enjam", "qurılma"), ("daşky disk", "taşqı disk"),
    ("ýagtylyk", "yarıqlıq"), ("syçan", "sıçqança"), ("kuwwat", "quvvat"), ("senenama", "taqvim"), ("ýerleşiş", "jaylaşuv"),
    ("maglumat", "maʼlumat"),
    ("ýekşenbe", "bazar gün"), ("duşenbe", "birinji gün"), ("sişenbe", "ikkinji gün"),
    ("çarşenbe", "uçinji gün"), ("penşenbe", "dördünji gün"), ("anna", "jumʼa"), ("şenbe", "altınjı gün"),
]
# function words (exact, case-insensitive on the first letter)
WORDS = {
    "we": "vä", "bilen": "bilän", "ýa-da": "yaki", "ýa": "yä", "hem": "häm", "ýöne": "lekin",
    "diňe": "tek", "ýok": "yok", "hawa": "ha",
}

BACK = set("aouy")        # Turkmen back vowels (y = close back unrounded)
FRONT = set("äeiöü")
LOAN_NO_G = re.compile(r"^(prog|log|blog|katalog|algor|dialog|monolog)", re.I)

PROTECT = re.compile(
    r"(%(?:\d+\$)?[-+ #0']*\d*(?:\.\d+)?[a-zA-Z]|%%|%[A-Z_]+%?|\{[^}]*\}|<[^>]*>|&[a-zA-Z#0-9]+;|"
    r"https?://\S+|\b[\w.-]+@[\w.-]+\b|\$\{?\w+\}?|(?<![\w])--?[a-zA-Z][\w-]*|[~/][\w./~-]*/[\w./~-]*|\\[nt])"
)
WORD = re.compile(r"[A-Za-zÇçŞşÄäÖöÜüÝýŇňŽž]+(?:-[A-Za-zÇçŞşÄäÖöÜüÝýŇňŽž]+)*")

MAP = str.maketrans({
    "y": "ı", "Y": "I", "ý": "y", "Ý": "Y", "ň": "ng", "Ň": "Ng", "ž": "j", "Ž": "J",
    "w": "v", "W": "V", "I": "İ",
})


def _vowels(w):
    return [c for c in w.lower() if c in BACK or c in FRONT]


def _g_to_gh(word):
    vs = _vowels(word)
    if not vs or any(v in FRONT for v in vs) or LOAN_NO_G.match(word):
        return word
    out = []
    for i, c in enumerate(word):
        nxt = word[i + 1] if i + 1 < len(word) else ""
        if c == "g" and i > 0 and nxt != "ň":
            out.append("ğ")
        elif c == "G" and i > 0 and word[i - 1].islower() and nxt != "ň":
            out.append("Ğ")
        else:
            out.append(c)
    return "".join(out)


def _case(src, dst):
    if not src[:1].isupper():
        return dst
    first = {"i": "İ", "ı": "I"}.get(dst[:1], dst[:1].upper())
    return first + dst[1:]


def _harmonise(suffix, stem):
    """Make the vowels of a suffix agree with the last vowel of the (new) stem. Only a/ä, ı/i, u/ü, o/ö."""
    last = next((c for c in reversed(stem.lower()) if c in "aäeıioöuü"), "a")
    back = last in "aıou"
    pairs = {"a": "ä", "ı": "i", "u": "ü", "o": "ö"}
    out = []
    for c in suffix:
        lc = c.lower()
        if lc in pairs or lc in pairs.values():
            b, f = next((k, v) for k, v in pairs.items() if lc in (k, v))
            r = b if back else f
            out.append(r.upper() if c.isupper() else r)
        elif lc == "e":
            out.append(("a" if back else "e").upper() if c.isupper() else ("a" if back else "e"))
        else:
            out.append(c)
    return "".join(out)


def _tk_word(w):
    """One Turkmen word (may contain hyphens) -> Khorezmian letters."""
    low = w.lower()
    if low in WORDS:
        return _case(w, WORDS[low])
    parts = w.split("-")
    done = []
    for p in parts:
        if len(p) > 1 and p.isupper():
            done.append(p)                        # acronyms (AIOS, UEFI, AI) stay as they are
        else:
            done.append(_g_to_gh(p).translate(MAP))
    return "-".join(done)


def _term_rx(t):
    body = re.escape(t)
    if t.endswith("k"):
        body = body[:-1] + "[kg]"
    return re.compile(r"\b(%s)([A-Za-zÇçŞşÄäÖöÜüÝýŇňŽž]*)" % body, re.I)
_TERM_RE = [(_term_rx(t), k) for t, k in TERMS]


def convert(tk, english=""):
    """Turkmen msgstr -> Khorezmian (Oghuz). `english` is the msgid, used to leave brand names alone."""
    if not tk:
        return tk
    keep = set(WORD.findall(english)) if english else set()
    segs = PROTECT.split(tk)
    out = []
    for i, seg in enumerate(segs):
        if i % 2 == 1:            # protected placeholder
            out.append(seg)
            continue
        # glossary terms first (whole words, with their suffix): park the result behind a marker
        stash = []
        def term_sub(rx, new):
            def f(m):
                if m.group(0) in keep:
                    return m.group(0)
                if m.group(2) and new[-1] in "aäeıioöuü" and m.group(2)[:1].lower() in "aäeiouyöüı":
                    return m.group(0)         # vowel-ending stem + vowel suffix needs repair: keep the Oghuz word
                # Turkmen suffix -> re-harmonised to the new stem; the suffix itself is converted with the letter map
                suf = _harmonise(m.group(2).translate(MAP), new)
                stash.append(_case(m.group(1), new) + suf)
                return "%d" % (len(stash) - 1)
            return rx.sub(f, seg)
        for rx, new in _TERM_RE:
            seg = term_sub(rx, new)
        def word_sub(m):
            w = m.group(0)
            return w if w in keep else _tk_word(w)
        seg = WORD.sub(word_sub, seg)
        seg = re.sub("(\\d+)", lambda m: stash[int(m.group(1))], seg)
        out.append(seg)
    return "".join(out)


if __name__ == "__main__":
    import sys
    for s in sys.argv[1:]:
        print(convert(s))
