"""Draw all AIOS artwork from brand.py: logos, boot screens, boot menu, installer, previews.
Run: python3 src/make_artwork.py   (needs python3-pil; fonts are in ../fonts)"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from brand import *
from PIL import Image, ImageDraw, ImageFilter
B = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
def P(*a):
    p = os.path.join(B, *a); os.makedirs(os.path.dirname(p), exist_ok=True); return p

def text_img(txt, size, color=WHITE, path=None, pad=4):
    S=4; f=font(path or FONT_REG, size*S); bb=f.getbbox(txt)
    asc,desc=f.getmetrics(); W=bb[2]-bb[0]+pad*2*S; H=asc+desc+pad*2*S
    im=Image.new('RGBA',(W,H),(0,0,0,0)); ImageDraw.Draw(im).text((pad*S-bb[0],pad*S),txt,font=f,fill=color)
    return im.resize((max(1,W//S),max(1,H//S)),Image.LANCZOS)

def rrect(w,h,r,fill,outline=None,width=0):
    S=4; im=Image.new('RGBA',(w*S,h*S),(0,0,0,0)); d=ImageDraw.Draw(im)
    d.rounded_rectangle([0,0,w*S-1,h*S-1],r*S,fill=fill,outline=outline,width=width*S)
    return im.resize((w,h),Image.LANCZOS)

def dot(sz,color):
    S=8; im=Image.new('RGBA',(sz*S,sz*S),(0,0,0,0)); ImageDraw.Draw(im).ellipse([S,S,sz*S-S,sz*S-S],fill=color); return im.resize((sz,sz),Image.LANCZOS)

def background(w,h): return girih_bg(w,h,base_top=(12,24,58),base_bot=(4,9,22),line=(32,66,118),alpha=34,cell=int(h/7))

# ---- logos
for s in (16,24,32,48,64,128,256,512,1024): mark(s).save(P('logo',f'aios-mark-{s}.png'))
mark(512,mono=WHITE).save(P('logo','aios-mark-white-512.png'))
mark(512,mono=NAVY).save(P('logo','aios-mark-dark-512.png'))
lockup(160,92).save(P('logo','aios-lockup-white.png'))
lockup(160,92,color=INK).save(P('logo','aios-lockup-ink.png'))
lockup(96,54).save(P('logo','aios-gdm-logo.png'))
pv=background(1200,500).convert('RGBA'); lk=lockup(180,104); pv.alpha_composite(lk,((1200-lk.width)//2,(500-lk.height)//2)); pv.convert('RGB').save(P('logo','preview-lockup.png'))

# ---- Plymouth
pd='plymouth/aios'
background(1920,1080).convert('RGB').save(P(pd,'background.png'))
mark(220).save(P(pd,'logo.png'))
mark(220,mono=(110,125,150)).save(P(pd,'logo-shutdown.png'))
wordmark('AIOS',46).save(P(pd,'wordmark.png'))
dot(16,TURQ).save(P(pd,'dot.png')); dot(16,(40,62,100)).save(P(pd,'dot-dim.png'))
rrect(420,50,12,(255,255,255,18),outline=(25,179,194,200),width=2).save(P(pd,'entry.png'))
dot(12,WHITE).save(P(pd,'bullet.png'))
MSG={'msg-boot':'Açılyar…','msg-shutdown':'Öçürilyär… Hoş galıng','msg-reboot':'Täzeden başlanyar…',
     'msg-updates':'Täzelenyär, kompyuteri öçürmäng','prompt-password':'Diski açmak üçin parolı girizing'}
for k,v in MSG.items(): text_img(v,24,DIM if k!='prompt-password' else WHITE).save(P(pd,k+'.png'))

# ---- GRUB
gd='grub/aios'
g=background(1920,1080).convert('RGBA'); lk=lockup(150,86); g.alpha_composite(lk,((1920-lk.width)//2,150)); g.convert('RGB').save(P(gd,'background.png'))
def nine(prefix,color,r=6):
    big=rrect(3*r+8,3*r+8,r,color) if color else None
    tiles={'nw':(0,0,r,r),'n':(r,0,r+8,r),'ne':(r+8,0,2*r+8,r),'w':(0,r,r,r+8),'c':(r,r,r+8,r+8),'e':(r+8,r,2*r+8,r+8),'sw':(0,r+8,r,2*r+8),'s':(r,r+8,r+8,2*r+8),'se':(r+8,r+8,2*r+8,2*r+8)}
    big=rrect(2*r+8,2*r+8,r,color)
    for k,b in tiles.items(): big.crop(b).save(P(gd,f'{prefix}_{k}.png'))
nine('select',TURQ+(255,))
Image.new('RGBA',(8,8),(32,50,92,255)).save(P(gd,'progress_bar_c.png'))
Image.new('RGBA',(8,8),GOLD+(255,)).save(P(gd,'progress_highlight_c.png'))

# ---- Calamares
cd='calamares/branding/aios'
mark(128).save(P(cd,'logo.png')); mark(64).save(P(cd,'icon.png'))
w=background(800,520).convert('RGBA'); lk=lockup(150,86); w.alpha_composite(lk,((800-lk.width)//2,150))
t=text_img('Kompyuteringiz, AI ingiz, maʼlumotlaringiz — faqat özingizniki.',20,DIM); w.alpha_composite(t,((800-t.width)//2,330))
w.convert('RGB').save(P(cd,'welcome.png'))
SLIDES=[("AIOS'ga xoş kelibsiz",['Kompyuteringiz, AI ingiz, maʼlumotlaringiz —','faqat özingizniki.']),
        ('Içki sunʼiy intellekt',['Istalgan narsani sörang. Hammasi şu kompyuterda qoladi.','Internetga hiç qanday maʼlumot yuborilmaydi.']),
        ('Xavfsizlik va maxfiylik',['Disk şifrlaş, qatʼiy ruxsatlar va izsiz işlaş','dastlabki holda yoqilgan.']),
        ('Haker qurollarining töliq töplami',['Hujum qurollarini faqat özingizga tegişli yoki sinaş üçün','yozma ruxsat olingan tizimlarga qarşi işlating.']),
        ('Yangi alifbo: Ö Ğ Ş Ç',['Alt+S → Ş    Alt+C → Ç    Alt+O → Ö    Alt+G → Ğ','Alt+\' → ʼ (tutuq belgisi). Til tugmasi yuqori panelda: UZ / TM.']),
        ('Yalp — joylar maʼlumotnomasi',['yalp.uz: Töşkent va Xorazmdagi restoran, kafe,','universitet va bozorlar. Menyuda "Yalp" ilovasi.']),
        ('orqoyoutube — terminalda YouTube',['Video, qöşiq matni va yuklab olış bir oynada.','Menyuda "orqoyoutube" ilovasi; terminalda: oy']),
        ('Ikki tilda',['Özbekça · Türkmençe','Tizim tilini yuqori paneldagi UZ / TM tugmasidan almaştiring.'])]
for i,(title,body) in enumerate(SLIDES,1):
    s=background(1000,450).convert('RGBA'); m=mark(150); s.alpha_composite(m,(60,150))
    tt=text_img(title,34,WHITE,FONT_BOLD); s.alpha_composite(tt,(250,130))
    y=200
    for line in body:
        b=text_img(line,21,DIM); s.alpha_composite(b,(250,y)); y+=34
    bar=Image.new('RGBA',(48,4),GOLD+(255,)); s.alpha_composite(bar,(254,120))
    s.convert('RGB').save(P(cd,f'slide{i}.png'))

# ---- previews (what the screens look like at 1920x1080)
def plymouth_preview(name,mode,password=False):
    im=Image.open(P(pd,'background.png')).convert('RGBA'); W,H=im.size
    lg=Image.open(P(pd,'logo-shutdown.png' if mode in ('shutdown','reboot') else 'logo.png'))
    lx,ly=W//2-lg.width//2,H//2-lg.height//2-60; im.alpha_composite(lg,(lx,ly))
    wm=Image.open(P(pd,'wordmark.png')); wy=ly+lg.height+24; im.alpha_composite(wm,(W//2-wm.width//2,wy))
    cy=wy+wm.height+60
    if password:
        pr=Image.open(P(pd,'prompt-password.png')); im.alpha_composite(pr,(W//2-pr.width//2,cy-30))
        en=Image.open(P(pd,'entry.png')); ex=W//2-en.width//2; im.alpha_composite(en,(ex,cy+10))
        bl=Image.open(P(pd,'bullet.png'))
        for i in range(9): im.alpha_composite(bl,(ex+24+i*13,cy+29))
    else:
        import math
        on=Image.open(P(pd,'dot.png')); off=Image.open(P(pd,'dot-dim.png'))
        for i in range(8):
            a=i*math.pi/4; im.alpha_composite(on if i==2 else off,(int(W/2+26*math.cos(a)-8),int(cy+26*math.sin(a)-8)))
    msg={'boot':'msg-boot','shutdown':'msg-shutdown','reboot':'msg-reboot'}[mode]
    if not password:
        mm=Image.open(P(pd,msg+'.png')); im.alpha_composite(mm,(W//2-mm.width//2,H-140))
    im.convert('RGB').save(P('previews',name))
plymouth_preview('boot.png','boot'); plymouth_preview('shutdown.png','shutdown'); plymouth_preview('boot-disk-password.png','boot',True)
# boot menu preview
im=Image.open(P(gd,'background.png')).convert('RGBA'); W,H=im.size
items=['AIOS','AİOS (goşmaça parametrler)','UEFİ sazlamaları']
x0,y0,wid=int(W*0.30),int(H*0.42),int(W*0.40)
for i,it in enumerate(items):
    y=y0+i*52
    if i==0: im.alpha_composite(rrect(wid,44,6,TURQ+(255,)),(x0,y))
    t=text_img(it,22,NAVY if i==0 else DIM,FONT_BOLD if i==0 else FONT_REG); im.alpha_composite(t,(x0+16,y+(44-t.height)//2))
bw=int(W*0.30); bx=int(W*0.35); by=int(H*0.84)
im.alpha_composite(Image.new('RGBA',(bw,6),(32,50,92,255)),(bx,by)); im.alpha_composite(Image.new('RGBA',(bw//2,6),GOLD+(255,)),(bx,by))
t=text_img('4 sekuntdan avtomatik başlanyar',16,DIM); im.alpha_composite(t,(W//2-t.width//2,int(H*0.87)))
t=text_img('↑ ↓ sayla · Enter başla · e üytget · c buyruk setiri',14,(95,112,144)); im.alpha_composite(t,(W//2-t.width//2,int(H*0.92)))
im.convert('RGB').save(P('previews','boot-menu.png'))
print('artwork done')
