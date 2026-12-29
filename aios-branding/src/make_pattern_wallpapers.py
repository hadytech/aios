"""Original AIOS pattern wallpapers (no photos, no figures): dark and light."""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from brand import *
from PIL import Image, ImageDraw, ImageFilter
OUT = os.path.join(os.path.dirname(__file__), '..', 'wallpapers', 'pattern')
os.makedirs(OUT, exist_ok=True)
def big_star(w, h, color, alpha, scale=0.62):
    S=2; ov=Image.new('RGBA',(w*S,h*S),(0,0,0,0)); d=ImageDraw.Draw(ov)
    cx,cy=w*S*0.70,h*S*0.52; r=h*S*scale/2
    for k,(rr,a) in enumerate([(r,alpha),(r*0.78,int(alpha*0.7)),(r*0.56,int(alpha*0.5))]):
        for rot in (0,45):
            pts=star_points(cx,cy,rr,rot); d.line(pts+[pts[0]],fill=color+(a,),width=int(6*S))
    return ov.resize((w,h),Image.LANCZOS)
def glow(w,h,color,alpha):
    m=Image.new('L',(w,h),0); ImageDraw.Draw(m).ellipse([w*0.45,h*0.1,w*0.95,h*0.95],fill=alpha)
    m=m.filter(ImageFilter.GaussianBlur(h*0.12)); layer=Image.new('RGBA',(w,h),color+(255,)); layer.putalpha(m); return layer
def make(w,h,mode):
    if mode=='dark':
        im=girih_bg(w,h,base_top=(12,24,58),base_bot=(3,7,18),line=(32,70,125),alpha=26,cell=int(h/7))
        im.alpha_composite(glow(w,h,TURQ,38))
        im.alpha_composite(big_star(w,h,TURQ,70))
    else:
        im=girih_bg(w,h,base_top=(244,238,226),base_bot=(226,214,192),line=(25,150,165),alpha=22,cell=int(h/7))
        im.alpha_composite(glow(w,h,(255,251,242),150))
        im.alpha_composite(big_star(w,h,LAPIS,60))
    return im.convert('RGB')
for mode in ('dark','light'):
    for (w,h,suf) in ((3840,2160,''),):
        im=make(w,h,mode); p=os.path.join(OUT,f'aios-naqsh-{mode}{suf}.png'); im.save(p,optimize=True); print(p, os.path.getsize(p)//1024,'KB')
