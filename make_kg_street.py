"""Generate the low-poly street kit's padded atlas, including all Kyrgyz lettering."""
from pathlib import Path
import json,math,uuid
import numpy as np
from PIL import Image,ImageDraw,ImageFont

NAME='bne_kg_street'
# Reuse the existing neutral concrete, glazing, shelves, timber and tint swatches.
atlas=Image.open('textures/bne_kz_street.color.png').convert('RGB')
rng=np.random.default_rng(690)
gold='#ffc756';cream='#fff1cd';red='#ac2830';ink='#14334b'
def canvas(bg):
    global tile,d
    tile=Image.new('RGB',(1024,512),bg)
    d=ImageDraw.Draw(tile)
def save(i,mosaic=False):
    a=np.asarray(tile.resize((496,240),Image.Resampling.LANCZOS))
    if mosaic:
        y,x=np.indices(a.shape[:2]);s=6
        a=a[np.minimum(239,y//s*s+3),np.minimum(495,x//s*s+3)].astype(float)
        a*=rng.uniform(.79,1.14,(41,84))[y//s,x//s,None]
        a[(x%s==0)|(y%s==0)]*=.56
        a=np.uint8(np.clip(a,0,255))
    atlas.paste(Image.fromarray(np.pad(a,((8,8),(8,8),(0,0)),mode='edge')),(i%4*512,i//4*256))
def label(s,x,y,w,h,color):
    f=ImageFont.truetype('segoeuib.ttf',h)
    f=ImageFont.truetype('segoeuib.ttf',min(h,int(w*h/max(1,f.getlength(s)))))
    d.text((x,y),s,font=f,fill=color,anchor='mm')
def diamond(x,y,r,c):
    d.polygon([(x-r,y),(x,y-r),(x+r,y),(x,y+r)],c)
def braid(y,size,c,b):
    for x in range(0,1100,size*2):
        diamond(x,y,size,c);diamond(x,y,size*.67,b);diamond(x,y,size*.32,c)
        for side in (-1,1):
            a=x+side*size
            d.line([(a-size*.5,y-size*.66),(a,y-size*.2),(a+size*.5,y-size*.66)],c,max(2,size//8))
            d.line([(a-size*.5,y+size*.66),(a,y+size*.2),(a+size*.5,y+size*.66)],c,max(2,size//8))
def sun(x,y,r,b):
    for i in range(40):
        t=i*math.tau/40
        d.polygon([(x+math.cos(t+dt)*rr,y+math.sin(t+dt)*rr) for dt,rr in ((-.062,r*.74),(0,r),(.062,r*.74))],gold)
    d.ellipse((x-.75*r,y-.75*r,x+.75*r,y+.75*r),gold)
    d.ellipse((x-.49*r,y-.49*r,x+.49*r,y+.49*r),b,outline=b)
    for i in (-1,0,1):
        for sign in (-1,1):
            pts=[]
            for v in np.linspace(-.53,.53,36):
                h=v*v*.49-.08+i*.12
                pts.append((x+(v+h)*.707*r,y+sign*(v-h)*.707*r))
            d.line(pts,gold,max(3,int(r*.052)))
def mountains(dy):
    for i,(x,h) in enumerate([(87,197),(293,104),(455,182),(632,76),(790,201),(978,110)]):
        h+=dy
        d.polygon([(x-244,414),(x,h),(x+269,414)],'#417790')
        d.polygon([(x,h),(x-51,318),(x+269,414)],'#1e476a')
        d.polygon([(x-110,h+int((414-h)*.45)),(x,h),(x+119,h+int((414-h)*.44)),(x+42,h+52),(x+13,h+95),(x-36,h+70)],cream)
    d.polygon([(0,297),(220,374),(415,304),(575,369),(860,286),(1024,309),(1024,512),(0,512)],'#207c77')
def yurt(x,y,r):
    d.rectangle((x-r,y-r*.55,x+r,y),cream)
    d.polygon([(x-r-5,y-r*.55),(x-r*.55,y-r*.96),(x+r*.55,y-r*.96),(x+r+5,y-r*.55)],cream)
    d.rectangle((x-r,y-r*.6,x+r,y-r*.43),red)
    d.rectangle((x-.15*r,y-.44*r,x+.15*r,y),ink)
    d.rectangle((x-.26*r,y-r,x+.26*r,y-.91*r),red)
    for s in (-1,1):diamond(x+s*r*.62,y-.23*r,r*.16,red)
for j,slot in enumerate((1,2,10,11)):
    bg=['#48afcb','#ce432b','#275887','#097b86'][j]
    canvas(bg)
    if j==1:
        sun(512,241,228,bg)
        for x in (78,248,776,946):
            for y in (140,330):
                diamond(x,y,85,gold);diamond(x,y,57,ink);diamond(x,y,27,cream)
    else:
        sun((210,0,760,490)[j],145,130,bg)
        mountains(j*13)
        if j==2:
            d.rectangle((0,356,1024,512),'#1399bd')
            for x in range(0,1060,120):
                d.arc((x-64,323,x+64,397),0,180,cream,12)
            d.polygon([(363,376),(520,376),(472,133),(472,355)],cream)
            d.polygon([(481,146),(590,357),(482,357)],red)
        elif j==3:
            for x,r in [(172,94),(384,148),(758,114),(910,72)]:yurt(x,422,r)
        else:
            for x,y,s in [(557,215,1),(730,155,.6)]:
                d.polygon([(x+a*s,y+b*s) for a,b in [(-186,-48),(-88,-24),(-4,27),(81,-32),(187,-42),(121,-8),(41,57),(11,59),(-8,89),(-38,53),(-114,-7)]],ink)
    braid(477,34,gold,red)
    save(slot,True)
canvas(red)
braid(260,234,cream,'#7f1d2e')
for y in (25,487):d.line((0,y,1024,y),gold,24)
save(3)
signs={8:('ДҮКӨН','#246591'),9:('СУУСУНДУКТАР','#008576'),12:('ЧАЙКАНА','#88362d'),
       13:('МАЙ БЕКЕТИ','#c33031'),14:('МАЙ БЕКЕТИ','#166593'),15:('ЖЕМИШТЕР','#bb4826'),
       16:('АЯЛДАМА','#10548e'),17:('НАН','#a45420'),18:('МАЙ БЕКЕТИ','#008064'),19:('ЖАШЫЛЧА','#4e772d')}
for i,(s,bg) in signs.items():
    canvas(bg)
    d.rounded_rectangle((14,21,1009,490),35,outline=cream,width=12)
    for x in (78,946):diamond(x,256,38,gold)
    label(s,512,241,766,265,cream)
    save(i)
ads=[('ЫСЫК-КӨЛ','ЖАЙКЫ ЭС АЛУУ','#135282'),('АЛА-ТОО','ТООЛОРГО САЯКАТ','#205168'),
     ('КӨЧМӨНДӨР','УЛУТТУК ОЮНДАР','#95252c'),('ЖАЙЛОО','КЫМЫЗ СЕЗОНУ','#33684e'),
     ('ЧАЙКАНА','ЫСЫК ТАМАК','#832434'),('БООРСОК','ҮЙ ДААМЫ','#a04324'),
     ('ӨРҮК','БАТКЕНДЕН','#c85021'),('АЛМА','ЖАҢЫ ТҮШҮМ','#366535'),
     ('БАЗАР','АРЗАН БААЛАР','#106965'),('ДАРЫКАНА','КҮНҮ-ТҮНҮ','#006454'),
     ('БАЙЛАНЫШ','ЖЫЛДАМ ИНТЕРНЕТ','#512a78'),('ЖОЛДО','МАЙ БЕКЕТИ','#163957')]
for i,(head,sub,bg) in enumerate(ads):
    canvas(bg)
    if i<4:
        sun(220,150,111,bg)
        mountains(55)
        d.rectangle((416,0,1024,512),bg)
        if i==0:d.rectangle((0,360,415,512),'#129abe')
        if i==3:yurt(185,423,132)
        if i==2:
            d.rectangle((0,0,417,512),bg);sun(214,231,198,bg)
    else:
        d.ellipse((30,52,397,420),cream)
        if i in (4,5):
            d.pieslice((69,88,360,345),0,180,bg)
            d.rectangle((151,340,278,363),bg)
            for x in (142,211,280):d.line((x,187,x-17,145,x,104),bg,13)
        elif i in (6,7,8):
            for x,y,c in [(149,217,'#f0a824'),(275,212,'#83a039'),(220,285,'#cb3232')]:
                if i==6:c=('#ffb72c','#f49822','#ef7021')[(x//10)%3]
                d.ellipse((x-74,y-75,x+74,y+75),c)
                d.ellipse((x,y-104,x+63,y-73),'#266146')
                d.arc((x-57,y-58,x+58,y+57),183,246,cream,9)
        elif i==9:
            for w,h in ((45,128),(128,45)):d.rectangle((214-w,236-h,214+w,236+h),bg)
        elif i==10:
            for r in (65,125,183):d.arc((214-r,305-r,214+r,305+r),228,312,bg,27)
            d.ellipse((190,280,238,328),bg)
        else:
            d.polygon([(214,82),(131,241),(297,241)],bg);d.ellipse((131,159,297,330),bg)
    label(head,714,176,544,123,cream)
    label(sub,714,315,520,67,gold)
    d.line((466,250,961,250),cream,4)
    braid(476,34,gold,bg)
    save(20+i)
# Pack the pylon labels into the white paint cell, with a solid margin for tinting.
canvas('white')
for i,s in enumerate(('АИ-92','АИ-95','ДТ')):
    x=24+i*290
    d.rectangle((x,132,x+269,380),ink)
    label(s,x+134,248,243,122,cream)
save(7)
atlas.save('textures/'+NAME+'.color.png')
p=Path('server/ps_assets/materials.json')
m=json.loads(p.read_bytes())
m[NAME]=json.loads(json.dumps(m['bne_kz_street']).replace('bne_kz_street',NAME))
m[NAME]['persistentId']=str(uuid.uuid5(uuid.NAMESPACE_URL,'beamng-earth/'+NAME))
p.write_bytes((json.dumps(m,ensure_ascii=False,indent=2)+'\n').encode())
