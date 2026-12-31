#!/usr/bin/env python3
"""Put AIOS's translations into desktop entries, polkit prompts and app descriptions.

Debian's .desktop files carry their own [uz] lines, in the OLD alphabet and sometimes wrong
("Power" was translated as "Install and remove"). The Settings sidebar, the app grid and the search
read those lines, not the .mo catalogs, so they showed old letters. This tool:
  * replaces Name/GenericName/Comment/Keywords [uz] by AIOS's Uzbek (new alphabet) and and [tk], looked up by the English text in AIOS's catalogs;
  * converts the remaining [uz] text of polkit .policy and AppStream .xml files to the new alphabet.
  desktop_l10n.py ROOT        (ROOT = the system tree, "/" on a running system)
"""
import glob, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import polib
from uz_new_alphabet import convert as uznew

PO = os.environ.get("AIOS_PO", "/root/aios/aios-l10n/po")
FIRST = ["gnome-control-center", "gnome-control-center-2.0", "gnome-shell", "nautilus", "gnome-software", "aios"]
ROOT = sys.argv[1] if len(sys.argv) > 1 else "/"

def load(lang):
    m = {}
    dirs = FIRST + sorted(d for d in os.listdir(PO) if d not in FIRST)
    for d in dirs:
        p = f"{PO}/{d}/{lang}.po"
        if not os.path.exists(p): continue
        for e in polib.pofile(p):
            if e.obsolete or e.msgctxt or e.msgid_plural or not e.msgstr or e.msgstr == e.msgid: continue
            m.setdefault(e.msgid, e.msgstr)
    return m
UZ, TK = load("uz"), load("tk")
KEYS = ("Name", "GenericName", "Comment", "Keywords", "X-GNOME-FullName")

def tr(table, en):
    if en in table: return table[en]
    return None

def tr_kw(table, en):
    parts = [p for p in en.split(";") if p]
    out = []
    for p in parts:
        t = table.get(p)
        if t is None: return None
        out.append(t)
    return ";".join(out) + ";"

def process_desktop(path):
    try: lines = open(path, encoding="utf8").read().split("\n")
    except Exception: return False
    en = {}; old_uz = {}; old_tk = {}
    for l in lines:
        m = re.match(r"^([A-Za-z-]+)(?:\[([^\]]+)\])?=(.*)$", l)
        if not m: continue
        k, loc, v = m.groups()
        if k not in KEYS: continue
        if loc is None: en[k] = v
        elif loc == "uz": old_uz[k] = v
        elif loc == "tk": old_tk[k] = v
    if not en: return False
    out = []; done = set()
    for l in lines:
        m = re.match(r"^([A-Za-z-]+)\[(uz|uz@xorazm)\]=", l)
        if m and m.group(1) in KEYS: continue          # dropped, rewritten below
        out.append(l)
        m = re.match(r"^([A-Za-z-]+)=(.*)$", l)
        if m and m.group(1) in en and m.group(1) not in done:
            k, v = m.group(1), m.group(2); done.add(k)
            f = tr_kw if k == "Keywords" else tr
            uz = f(UZ, v)
            if uz is None and k in old_uz: uz = uznew(old_uz[k])
            if uz: out.append(f"{k}[uz]={uz}")
    new = "\n".join(out)
    if new != "\n".join(lines):
        open(path, "w", encoding="utf8").write(new); return True
    return False

def process_xml(path):
    try: s = open(path, encoding="utf8").read()
    except Exception: return False
    def sub(m): return m.group(1) + uznew(m.group(2)) + m.group(3)
    n = re.sub(r'(xml:lang="uz[^"]*"[^>]*>)([^<]*)(<)', sub, s)
    if n != s:
        open(path, "w", encoding="utf8").write(n); return True
    return False

c = x = 0
for pat in ("usr/share/applications/**/*.desktop", "usr/share/desktop-directories/*.directory", "etc/xdg/autostart/*.desktop",
            "usr/share/gnome/autostart/*.desktop", "var/lib/flatpak/exports/share/applications/*.desktop"):
    for p in glob.glob(os.path.join(ROOT, pat), recursive=True):
        c += process_desktop(p)
for pat in ("usr/share/polkit-1/actions/*.policy", "usr/share/metainfo/*.xml", "usr/share/appdata/*.xml"):
    for p in glob.glob(os.path.join(ROOT, pat)):
        x += process_xml(p)
print("desktop files updated:", c, " policy/app description files converted:", x)
