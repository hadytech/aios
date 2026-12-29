#!/usr/bin/env python3
"""Write debian/control for AIOS tool metapackages from catalog.tsv.
aios-tools-default: entries marked default. aios-tools-<category>: everything shippable in that category.
aios-tools-everything: every shippable entry. Entries marked review are left out until their licence is checked.
Usage: python3 make_metapackages.py OUTPUT_DIR"""
import csv, os, re, sys, collections
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, 'meta')
os.makedirs(os.path.join(OUT, 'debian'), exist_ok=True)
rows = list(csv.DictReader(open(os.path.join(HERE, 'catalog.tsv')), delimiter='\t'))
ship = [r for r in rows if r['aios_ship'] != 'review']
bycat = collections.defaultdict(list)
for r in ship:
    for c in (r['category'] or 'General').split('; '):
        bycat[c].append(r['name'])
def slug(c): return re.sub(r'[^a-z0-9]+', '-', c.lower()).strip('-')
def para(name, desc, deps):
    d = ',\n '.join(sorted(set(deps)))
    return f"Package: {name}\nArchitecture: all\nDepends: ${{misc:Depends}},\n {d}\nDescription: {desc}\n Metapackage generated from the AIOS tool catalog.\n"
parts = ["Source: aios-tools\nSection: metapackages\nPriority: optional\nMaintainer: AIOS Developers <devel@aios.invalid>\nBuild-Depends: debhelper-compat (= 13)\nStandards-Version: 4.7.0\nRules-Requires-Root: no\n"]
parts.append(para('aios-tools-default', 'AIOS default pentest and security tools', [r['name'] for r in ship if r['aios_ship'] == 'default']))
for c, names in sorted(bycat.items()):
    parts.append(para('aios-tools-' + slug(c), f'AIOS tools: {c}', names))
parts.append(para('aios-tools-everything', 'Every shippable AIOS tool', [r['name'] for r in ship]))
open(os.path.join(OUT, 'debian', 'control'), 'w').write('\n'.join(parts))
print('metapackages:', len(parts) - 1, '| default:', sum(r['aios_ship'] == 'default' for r in ship), '| shippable:', len(ship), '| held for licence review:', len(rows) - len(ship))
