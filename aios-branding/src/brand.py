"""AIOS brand drawing helpers (PIL, drawn at 4x and scaled down for smooth edges)."""
import math
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import os
_FD=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','fonts')
def _f(name):
    for d in (_FD,'/usr/share/fonts/opentype/ibm-plex','/usr/share/fonts/truetype/ibm-plex'):
        for ext in ('.ttf','.otf'):
            p=os.path.join(d,name+ext)
            if os.path.exists(p): return p
    raise FileNotFoundError(name)
# AIOS palette (see DESIGN.md). Khiva tile turquoise, lapis, gold, night and sand.
TURQ=(25,179,194)      # Firuza  #19B3C2  brand accent
TURQ_DEEP=(12,116,128) # Firuza dark #0C7480  accent on light backgrounds
LAPIS=(27,58,140)      # Lojuvard #1B3A8C
GOLD=(227,176,75)      # Oltin   #E3B04B  the AI dot, progress, highlights
NAVY=(8,17,42)         # Tun     #08112A  dark base
WHITE=(240,244,250)    # text on dark #F0F4FA
DIM=(150,165,190)      # secondary text on dark #96A5BE
SAND=(244,238,226)     # Qum #F4EEE2  light base
INK=(20,33,61)         # text on light #14213D
ANOR=(210,71,59)       # Anor (pomegranate) #D2473B  errors, destructive
# Type: IBM Plex. Sans for interface text, Mono for the AIOS wordmark and terminal, Serif for reading.
FONT_BOLD=_f('IBMPlexSans-SemiBold')
FONT_MED=_f('IBMPlexSans-Medium')
FONT_REG=_f('IBMPlexSans-Regular')
FONT_WORD=_f('IBMPlexMono-SemiBold')
FONT_MONO=_f('IBMPlexMono-Regular')
def font(path,size): return ImageFont.truetype(path,size)
def star_points(cx,cy,r,rot):
    return [(cx+r*math.cos(math.radians(rot+90*i)), cy+r*math.sin(math.radians(rot+90*i))) for i in range(4)]
def mark(size, fg_star=TURQ, fg_a=WHITE, dot=GOLD, bg=None, mono=None):
    S=size*4; im=Image.new('RGBA',(S,S),bg+(255,) if bg else (0,0,0,0)); d=ImageDraw.Draw(im)
    cx=cy=S/2; r=S*0.46; w=max(2,int(S*0.035))
    cs=mono or fg_star
    def ring(n,rad,rot,width,color):
        k=1/math.cos(math.pi/n)
        mk=Image.new('L',(S,S),0); md=ImageDraw.Draw(mk)
        poly=lambda R:[(cx+R*math.cos(math.radians(rot+360/n*i)),cy+R*math.sin(math.radians(rot+360/n*i))) for i in range(n)]
        md.polygon(poly(rad+width/2*k),fill=255); md.polygon(poly(rad-width/2*k),fill=0)
        im.paste(Image.new('RGBA',(S,S),color+(255,)),(0,0),mk)
    for rot in (45,0):   # two squares make the eight-pointed girih star
        ring(4,r,rot,w,cs)
    ring(8,S*0.30,22.5,max(1,int(w*0.6)),mono or LAPIS)
    # the A: two strokes meeting at the apex
    ca=mono or fg_a; aw=int(S*0.06)
    top=(cx,cy-S*0.20); bl=(cx-S*0.15,cy+S*0.19); br=(cx+S*0.15,cy+S*0.19)
    d.line([bl,top,br],fill=ca,width=aw,joint='curve')
    for p in (bl,br,top): d.ellipse([p[0]-aw/2,p[1]-aw/2,p[0]+aw/2,p[1]+aw/2],fill=ca)
    # the dot in place of the crossbar: a node, for AI
    dr=S*0.045; dy=cy+S*0.05; d.ellipse([cx-dr,dy-dr,cx+dr,dy+dr],fill=mono or dot)
    return im.resize((size,size),Image.LANCZOS)
def wordmark(text,height,color=WHITE,path=None,tracking=0.04):
    path=path or FONT_WORD
    S=4; f=font(path,int(height*S)); 
    widths=[f.getbbox(ch)[2]-f.getbbox(ch)[0] for ch in text]; sp=int(height*S*tracking)
    W=sum(widths)+sp*(len(text)-1)+8*S; H=int(height*S*1.3)
    im=Image.new('RGBA',(W,H),(0,0,0,0)); d=ImageDraw.Draw(im); x=4*S
    for ch,wd in zip(text,widths):
        bb=f.getbbox(ch); d.text((x-bb[0],(H-(f.getbbox('A')[3]-f.getbbox('A')[1]))/2-f.getbbox('A')[1]),ch,font=f,fill=color); x+=wd+sp
    return im.resize((W//S,H//S),Image.LANCZOS)
def lockup(mark_size,text_h,gap=None,color=WHITE):
    m=mark(mark_size); w=wordmark('AIOS',text_h,color); gap=gap or int(mark_size*0.18)
    W=m.width+gap+w.width; H=max(m.height,w.height)
    im=Image.new('RGBA',(W,H),(0,0,0,0)); im.alpha_composite(m,(0,(H-m.height)//2)); im.alpha_composite(w,(m.width+gap,(H-w.height)//2)); return im
def vgrad(w,h,top,bottom):
    im=Image.new('RGB',(w,h)); d=ImageDraw.Draw(im)
    for y in range(h):
        t=y/(h-1); d.line([(0,y),(w,y)],fill=tuple(int(a+(b-a)*t) for a,b in zip(top,bottom)))
    return im
def girih_bg(w,h,base_top=(10,20,48),base_bot=(4,9,22),line=(30,60,110),alpha=40,cell=160):
    """Dark gradient with a faint tiling of eight-pointed stars (Khorezm tile motif)."""
    im=vgrad(w,h,base_top,base_bot).convert('RGBA'); ov=Image.new('RGBA',(w*2,h*2),(0,0,0,0)); d=ImageDraw.Draw(ov)
    c=cell*2
    for gy in range(-1,h*2//c+2):
        for gx in range(-1,w*2//c+2):
            cx=gx*c+(c/2 if gy%2 else 0); cy=gy*c*0.866
            for rot in (0,45):
                pts=star_points(cx,cy,c*0.42,rot); d.line(pts+[pts[0]],fill=line+(alpha,),width=3)
    ov=ov.resize((w,h),Image.LANCZOS); im.alpha_composite(ov); return im
