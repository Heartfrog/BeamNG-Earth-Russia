"""Generate the low-poly street kit's padded atlas, including all Uzbek lettering."""
from pathlib import Path
import json,math,uuid
import numpy as np
from PIL import Image,ImageDraw,ImageFont

NAME='bne_uz_street'
# Reuse the existing neutral concrete, glazing, shelves, timber and tint swatches.
atlas=Image.open('textures/bne_kz_street.color.png').convert('RGB')
base=atlas
atlas=Image.new('RGB',(2048,4096))
atlas.paste(base)
rng=np.random.default_rng(890)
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
def flower(x,y,r,b):
    # Eight petals with contrasting inset leaves and a gold rosette.
    for t in np.arange(8)*math.pi/4:
        def leaf(size,col):
            d.polygon([(x+r*size*a*math.cos(t+angle),y+r*size*a*math.sin(t+angle))
                       for angle,a in [(0,.08),(-.35,.58),(0,1),(.35,.58)]],col)
        leaf(1,cream);leaf(.76,red);leaf(.50,gold)
    d.ellipse((x-r*.29,y-r*.29,x+r*.29,y+r*.29),b,outline=gold,width=max(3,int(.06*r)))
    diamond(x,y,r*.22,cream)
def fruit(x,y,r):
    d.ellipse((x-r,y-r,x+r,y+r),red,outline=gold,width=10)
    d.polygon([(x-r*.32,y-r*.86),(x-r*.5,y-r*1.35),(x,y-r*1.14),(x+r*.48,y-r*1.35),(x+r*.32,y-r*.86)],red)
    for i in range(-2,3):
        for j in range(-2,3):
            if i*i+j*j<=5:
                diamond(x+i*r*.31,y+j*r*.31,r*.115,cream if j%2 else gold)
def mountains(dy):
    for i,(x,h) in enumerate([(87,197),(293,104),(455,182),(632,76),(790,201),(978,110)]):
        h+=dy
        d.polygon([(x-244,414),(x,h),(x+269,414)],'#417790')
        d.polygon([(x,h),(x-51,318),(x+269,414)],'#1e476a')
        d.polygon([(x-110,h+int((414-h)*.45)),(x,h),(x+119,h+int((414-h)*.44)),(x+42,h+52),(x+13,h+95),(x-36,h+70)],cream)
    d.polygon([(0,297),(220,374),(415,304),(575,369),(860,286),(1024,309),(1024,512),(0,512)],'#207c77')
for j,slot in enumerate((1,2,10,11)):
    bg=['#409dc0','#135483','#137c90','#1b6496'][j]
    canvas(bg)
    if j==0:
        d.ellipse((625,48,895,318),gold)
        mountains(17)
        d.polygon([(5,445),(378,371),(66,337),(532,335),(254,356),(677,395),(461,460)],cream)
    elif j==1:
        for x in (100,924):
            for y in (103,328):flower(x,y,104,bg)
        flower(512,215,222,bg)
        for x in (270,754):diamond(x,215,97,gold);diamond(x,215,67,red)
    elif j==2:
        for x,r in [(195,106),(512,157),(829,106)]:
            for side in (-1,1):
                d.polygon([(x,420),(x+side*r,314),(x+side*r*.91,390)],'#50bb71')
            for dx,dy in ((-.51,0),(.51,0),(0,-.57)):
                a=x+dx*r;b=250+dy*r
                d.ellipse((a-r*.55,b-r*.55,a+r*.55,b+r*.55),cream,outline=gold,width=7)
            d.polygon([(x-r,271),(x,330),(x+r,271),(x,410)],'#1e5146')
            diamond(x,337,24,gold)
        braid(25,26,gold,ink)
    else:
        d.ellipse((186,83,408,305),gold)
        mountains(50)
        for x,h in [(210,204),(400,252),(590,330),(776,260)]:
            d.rectangle((x-93,423-h*.52,x+93,437),cream)
            d.pieslice((x-93,423-h*.52-89,x+93,423-h*.52+89),180,360,'#16b9c9')
            for dx in (-53,0,53):
                d.rounded_rectangle((x+dx-17,344,x+dx+17,433),14,fill=ink)
    braid(477,34,gold,red)
    save(slot,True)
canvas('#075869')
for x in range(0,1100,256):
    for y in (85,426):diamond(x+128,y,75,gold);diamond(x+128,y,48,red)
    flower(x,255,168,ink)
for y in (20,490):d.line((0,y,1024,y),gold,26)
save(3)
# Suzani-inspired hanging carpets and woven borders.
for i,(bg,mid) in enumerate([('#922b32','#263959'),('#114e65','#24a097'),('#713951','#c9633d'),('#204f41','#ba7b29')]):
    canvas(bg)
    for inset,color,wd in [(10,cream,7),(31,gold,9),(66,mid,32),(89,cream,4)]:
        d.rectangle((inset,inset,1023-inset,511-inset),outline=color,width=wd)
    for y in (60,451):braid(y,24,gold,mid)
    for x in (218,512,806):
        diamond(x,255,155,mid)
        flower(x,255,122,ink)
    for x in (365,658):
        for y in (150,355):flower(x,y,51,mid)
    save(40+i)
canvas('#099ac1')
for y,c in [(158,'#d73344'),(173,'white'),(338,'#d73344'),(353,'#259744')]:d.rectangle((0,y,1024,512),c)
save(44)
signs={8:('DOʻKON','#236291'),9:('DORIXONA','#007350'),12:('CHOYXONA','#075d63'),
       13:('BENZIN','#bb2832'),14:('YOQILGʻI','#13559a'),15:('MEVALAR','#bd4725'),
       16:('BEKAT','#10548e'),17:('NONVOYXONA','#98501c'),18:('METAN','#007457'),19:('BOZOR','#16537b'),
       32:('SOMSA','#992b20'),33:('PALOV','#873923'),34:('OSHXONA','#19578a'),35:('GILAMLAR','#8a2339'),
       36:('MILLIY TAOMLAR','#853636'),37:('AVTOSERVIS','#293f60'),38:('CNG','#076551'),39:('GAZ','#087966')}
for i,(s,bg) in signs.items():
    canvas(bg)
    d.rounded_rectangle((14,21,1009,490),35,outline=cream,width=12)
    for x in (78,946):diamond(x,256,38,gold)
    label(s,512,241,766,265,cream)
    save(i)
ads=[('CHIMYON','TOGʻLAR SARI','#145480'),('CHORVOQ','DAM OLISH MASKANI','#15556a'),
     ('NAVROʻZ','BAHOR BAYRAMI','#8f1834'),('MEHMONXONA','XUSH KELIBSIZ','#473671'),
     ('CHOYXONA','KOʻK CHOY','#086054'),('MILLIY TAOMLAR','PALOV VA SOMSA','#923126'),
     ('OʻRIK','FARGʻONADAN','#ac4821'),('TARVUZ','YANGI HOSIL','#236433'),
     ('BOZOR','SARHIL MEVALAR','#126970'),('DORIXONA','KECHA-YU KUNDUZ','#006454'),
     ('NONVOYXONA','ISSIQ NON','#863a26'),('DOʻKON','HAR KUNI OCHIQ','#163957')]
for i,(head,sub,bg) in enumerate(ads):
    canvas(bg)
    if i<4:
        if i<2:
            d.ellipse((96,52,297,253),gold)
            mountains(54)
            if i==1:d.rectangle((0,360,415,512),'#129abe')
            d.rectangle((416,0,1024,512),bg)
        else:flower(217,231,197,bg)
    else:
        d.ellipse((30,52,397,420),cream)
        if i==7:
            d.pieslice((58,5,367,341),0,180,'#157443')
            d.pieslice((70,15,355,319),0,180,'#dd3935')
            for x,y in [(113,198),(171,241),(211,197),(256,244),(303,198)]:diamond(x,y,10,ink)
        elif i==10:
            d.ellipse((66,90,358,382),'#c3752b',outline='#8f4022',width=13)
            d.ellipse((132,156,292,316),gold)
            flower(212,236,69,red)
        elif i==11:
            d.rectangle((127,157,301,337),bg)
            d.arc((157,92,271,222),180,360,bg,18)
            diamond(214,246,55,cream)
        elif i in (4,5):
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
    label(head,714,176,544,123,cream)
    label(sub,714,315,520,67,gold)
    d.line((466,250,961,250),cream,4)
    braid(476,34,gold,bg)
    save(20+i)
# Pack the pylon labels into the white paint cell, with a solid margin for tinting.
canvas('white')
for i,s in enumerate(('AI-92','AI-95','DIZEL')):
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
