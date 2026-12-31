import sys, os, xml.etree.ElementTree as ET
sys.path.insert(0,"/root/aios/aios-l10n/tools")
from oghuz import convert
T="/root/aios/aios-l10n/ts/calamares/"
tk=ET.parse(T+"calamares_tk.ts"); xo=ET.parse(T+"calamares_uz@xorazm.ts")
def key(ctx,m): return (ctx.findtext("name"), m.findtext("source"), m.findtext("comment") or "")
tmap={}
for c in tk.getroot().findall("context"):
    for m in c.findall("message"): tmap[key(c,m)]=m
n=0
for c in xo.getroot().findall("context"):
    for m in c.findall("message"):
        t=tmap.get(key(c,m))
        if t is None: continue
        src=m.findtext("source") or ""
        tt=t.find("translation"); xt=m.find("translation")
        if tt is None or xt is None: continue
        nums=tt.findall("numerusform")
        if nums and xt.findall("numerusform"):
            for a,b in zip(xt.findall("numerusform"),nums):
                if b.text and b.text!=src: a.text=convert(b.text,src); n+=1
        elif tt.text and tt.text!=src:
            xt.text=convert(tt.text,src); n+=1
            if "type" in xt.attrib: del xt.attrib["type"]
xo.write(T+"calamares_uz@xorazm.ts",encoding="utf-8",xml_declaration=True)
s=open(T+"calamares_uz@xorazm.ts",encoding="utf-8").read()
if "<!DOCTYPE TS>" not in s: s=s.replace("?>\n","?>\n<!DOCTYPE TS>\n",1)
open(T+"calamares_uz@xorazm.ts","w",encoding="utf-8").write(s)
print("installer strings rebuilt",n)
