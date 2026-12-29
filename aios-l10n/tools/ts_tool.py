#!/usr/bin/env python3
"""Qt .ts helpers for AIOS.

  ts_tool.py uznew in.ts out.ts              convert Uzbek translations to the new alphabet
  ts_tool.py dump in.ts out.json             list messages as [index, context, source, numerus]
  ts_tool.py build en.ts tr.json col lang out.ts
        write a translated .ts; tr.json maps index -> [turkmen, khorezmian]; col 0 or 1
"""
import json, sys, os
import xml.etree.ElementTree as ET
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from uz_new_alphabet import convert  # noqa: E402

def messages(root):
    out = []
    for ctx in root.findall('context'):
        name = ctx.findtext('name')
        for m in ctx.findall('message'):
            out.append((name, m))
    return out

def write(tree, path):
    tree.write(path, encoding='utf-8', xml_declaration=True)
    # Qt expects the DOCTYPE line
    s = open(path, encoding='utf-8').read()
    if '<!DOCTYPE TS>' not in s:
        s = s.replace("?>\n", "?>\n<!DOCTYPE TS>\n", 1)
    open(path, 'w', encoding='utf-8').write(s)

def uznew(src, dst):
    tree = ET.parse(src)
    for _, m in messages(tree.getroot()):
        t = m.find('translation')
        if t is None:
            continue
        if t.text:
            t.text = convert(t.text)
        for nf in t.findall('numerusform'):
            if nf.text:
                nf.text = convert(nf.text)
    write(tree, dst)

def dump(src, dst):
    tree = ET.parse(src)
    rows = []
    for i, (ctx, m) in enumerate(messages(tree.getroot())):
        rows.append([i, ctx, m.findtext('source'), m.get('numerus') == 'yes'])
    json.dump(rows, open(dst, 'w'), ensure_ascii=False)
    print(len(rows))

def build(en, trfile, col, lang, dst):
    tr = json.load(open(trfile))
    tree = ET.parse(en)
    root = tree.getroot()
    root.set('language', lang)
    n = 0
    for i, (ctx, m) in enumerate(messages(root)):
        text = tr.get(str(i), [None, None])[int(col)]
        t = m.find('translation')
        if t is None:
            t = ET.SubElement(m, 'translation')
        for k in list(t):
            t.remove(k)
        t.attrib.pop('type', None)
        if text is None:
            t.set('type', 'unfinished'); t.text = None
            continue
        n += 1
        if m.get('numerus') == 'yes':
            t.text = None
            for _ in range(2):
                nf = ET.SubElement(t, 'numerusform'); nf.text = text
        else:
            t.text = text
    write(tree, dst)
    print(dst, n, 'translated')

if __name__ == '__main__':
    cmd = sys.argv[1]
    {'uznew': uznew, 'dump': dump, 'build': build}[cmd](*sys.argv[2:])
