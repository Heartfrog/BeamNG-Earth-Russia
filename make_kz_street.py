"""Original artwork for the Kazakhstan street kit. Run with Pillow, NumPy and Segoe UI."""
from PIL import Image,ImageDraw,ImageFont
import math
import numpy as np

rng=np.random.default_rng(748)
atlas=Image.new('RGB',(2048,2048))
gold='#ffcf54';blue='#05669c';sky='#1eafc6';cream='#fff2cf'
def text(s,x,y,w,h,col,face='segoeuib.ttf'):
    f=ImageFont.truetype(face,170)
    l,t,r,b=f.getbbox(s)
    stamp=Image.new('L',(r-l,b-t))
    ImageDraw.Draw(stamp).text((-l,-t),s,font=f,fill=255)
    scale=min(w/stamp.width,h/stamp.height)
    stamp=stamp.resize((round(stamp.width*scale),round(stamp.height*scale)),Image.Resampling.LANCZOS)
    im.paste(col,(round(x-stamp.width/2),round(y-stamp.height/2)),stamp)
def sun(x,y,r):
    for i in range(24):
        a=i*math.pi/12
        d.polygon([(x+math.sin(t)*l*r,y+math.cos(t)*l*r) for t,l in [(a-.09,.78),(a,1.13),(a+.09,.78)]],gold)
    d.ellipse((x-r*.73,y-r*.73,x+r*.73,y+r*.73),gold)
def ornament(x,y,s,c):
    for h in [-1,1]:
        for v in [-1,1]:
            pts=[(x,y),(x+h*s*.55,y+v*s*.6)]
            for t in np.linspace(-2.24,3.9,36):
                r=s*(.34-(t+2.24)*.036)
                pts.append((x+h*(.67*s+math.cos(t)*r),y+v*(.43*s-math.sin(t)*r)))
            d.line(pts,c,width=max(3,int(s*.12)),joint='curve')
def hills(offset):
    for i,col in enumerate(['#daeff2','#4195ad','#185079']):
        d.polygon([(0,512)]+[(x,offset+i*66+int(rng.uniform(-74,65))) for x in range(0,1701,100)]+[(1600,512)],col)
def save(i):
    # Extrude the outer pixels for mip filtering.
    piece=im.resize((496,240),Image.Resampling.LANCZOS)
    atlas.paste(Image.fromarray(np.pad(np.array(piece),((8,8),(8,8),(0,0)),mode='edge')),(i%4*512,i//4*256))
for i in range(8):
    im=Image.new('RGB',(1600,512),'white')
    d=ImageDraw.Draw(im)
    if i==0:
        y,x=np.mgrid[:512,:1600]
        v=209+rng.normal(0,10,x.shape)-np.exp((y-512)/52)*rng.uniform(30,90,1600)
        v+=np.array(Image.fromarray(rng.normal(0,15,(14,41)).astype('f')).resize(im.size,Image.Resampling.BICUBIC))
        im=Image.fromarray(np.clip(v[...,None]*[1,.98,.92],0,255).astype('uint8'))
    if i in (1,2):
        d.rectangle((0,0,1600,512),sky if i==1 else '#134678')
        sun(560 if i==1 else 1040,161,136)
        hills(289)
        for x in range(100,1600,200):ornament(x,449,76,gold)
        for y in range(0,512,14):
            for x in range(0,1600,14):
                d.rectangle((x,y,x+13,y+13),outline='#426178')
                if rng.random()<.22:d.rectangle((x+1,y+1,x+12,y+12),tuple(int(c*.81) for c in im.getpixel((x+1,y+1))))
    if i==3:
        d.rectangle((0,0,1600,512),blue)
        for x in range(200,1600,400):ornament(x,256,177,gold)
        for y in [35,477]:d.line((0,y,1600,y),gold,16)
    if i==4:
        for y in range(512):d.line((0,y,1600,y),(126-y//6,178-y//5,196-y//5))
        for x in range(-200,1600,400):
            d.polygon([(x,0),(x+188,0),(x-50,512),(x-238,512)],'#93bfcb')
            d.rectangle((x+202,0,x+219,512),'#344854')
        d.rectangle((0,352,1600,369),'#435562')
    if i==5:
        d.rectangle((0,0,1600,512),'#293239')
        for y in [86,215,344]:
            for x in range(12,1550,73):
                h=int(rng.uniform(43,92))
                d.rectangle((x,y+96-h,x+60,y+96),rng.choice(['#cb573c','#ffe088','#6cafa2','#ccc9af','#658db0']))
            d.rectangle((0,y+96,1600,y+109),'#969687')
        for x in range(0,1600,400):d.rectangle((x,0,x+24,512),'#182729')
    if i==6:
        for x in range(0,1600,16):d.line((x,0,x,512),'#bdb4a2',6)
        for y in range(0,512,80):d.rectangle((0,y,1600,y+6),'#7a5945')
    save(i)
labels=['ДҮКЕН','ДӘРІХАНА','ҚОНАҚ ҮЙ','АСХАНА','ШАЙХАНА','КӘУАП','БАЗАР','ЖЕМІС-ЖИДЕК',
        'АЯЛДАМА','НАУБАЙХАНА','АЗЫҚ-ТҮЛІК','КӨКӨНІС']
bg=['#c9382c','#087c63','#24528a','#b23524','#097e94','#922d21','#17668d','#54792e',
    '#1966a7','#964a2b','#207167','#277a57']
for j,label in enumerate(labels):
    im=Image.new('RGB',(1600,512),bg[j]);d=ImageDraw.Draw(im)
    for x in [120,1480]:ornament(x,256,90,gold)
    for y in [35,477]:d.line((0,y,1600,y),gold,12)
    text(label,800,256,1070,245,cream)
    save(8+j)
for j,tag in enumerate(['КҮН САЙЫН','ДЕНСАУЛЫҚ','ЖАЙЛЫ ДЕМАЛЫС','ЫСТЫҚ ТАҒАМ','ХОШ КЕЛДІҢІЗ','ОТТА ПІСКЕН',
                        'ЖӘРМЕҢКЕ','БАЛҒЫН ӨНІМ','АШЫҚ АСПАН','ЫСТЫҚ НАН','ҮЙГЕ ЖЕТКІЗУ','ЖЕРГІЛІКТІ ӨНІМ']):
    im=Image.new('RGB',(1600,512),bg[j]);d=ImageDraw.Draw(im)
    d.ellipse((15,15,497,497),cream)
    if j==1:
        for w,h in [(65,171),(171,65)]:d.rectangle((256-w,256-h,256+w,256+h),bg[j])
    elif j in (7,11,0,10):
        for x,y,c in [(184,218,'#eb8441'),(332,260,'#89a347'),(210,324,'#c13222')]:
            d.ellipse((x-102,y-94,x+102,y+94),c)
            d.ellipse((x,y-134,x+94,y-86),'#216346')
            d.arc((x-80,y-74,x+80,y+74),197,253,cream,12)
    elif j in (3,4,5,9):
        d.pieslice((80,84,428,402),0,180,bg[j])
        d.rectangle((163,399,346,418),bg[j])
        for x in (168,256,344):d.line([(x+20*math.sin(t/18),t) for t in range(88,220)],bg[j],13)
    else:
        sun(256,236,150);ornament(256,405,83,bg[j])
    text(labels[j] if j!=8 else 'САЯХАТ',1040,198,990,160,cream)
    text(tag,1040,363,908,76,gold)
    save(j+20)
atlas.save('textures/bne_kz_street.color.png')
