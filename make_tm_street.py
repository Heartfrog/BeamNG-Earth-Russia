"""Generate the low-poly street kit's padded atlas, including all Turkmen lettering."""
from pathlib import Path
import json,math,uuid
import numpy as np
from PIL import Image,ImageDraw,ImageFont

NAME='bne_tm_street'
# Reuse the existing neutral concrete, glazing, shelves, timber and tint swatches.
atlas=Image.open('textures/bne_kz_street.color.png').convert('RGB')
base=atlas
atlas=Image.new('RGB',(2048,4096))
atlas.paste(base)
rng=np.random.default_rng(1010)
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
green='#006549'; deep='#092f2c';red='#922239'
def gol(x,y,r,bg=red):
    for f,c in ((1,deep),(.94,gold),(.88,cream),(.81,bg),(.66,deep),(.58,gold),(.49,red)):
        a=r*f
        d.polygon([(x+a*i,y+a*.84*j) for i,j in ((1,.45),(.55,1),(-.55,1),(-1,.45),(-1,-.45),(-.55,-1),(.55,-1),(1,-.45))],c)
    for side in (-1,1):
        for t in (-1,1):
            diamond(x+r*.29*side,y+r*.22*t,r*.14,cream)
            diamond(x+r*.62*side,y+r*.43*t,r*.061,gold)
    diamond(x,y,r*.20,deep);diamond(x,y,r*.11,cream)
def star(x,y,r):
    d.polygon([(x+math.sin(i*math.pi/5)*r*(.43 if i%2 else 1),y-math.cos(i*math.pi/5)*r*(.43 if i%2 else 1)) for i in range(10)],'white')
def flag():
    canvas('#008454')
    d.rectangle((69,0,250,512),red)
    for x in (76,242):d.line((x,0,x,512),gold,7)
    for i in range(5):gol(159,46+88*i,48,(green,red,ink,red,green)[i])
    for s in (-1,1):
        d.line((159,496,159+44*s,469,159+66*s,437),gold,5)
        for i in range(4):
            x=159+s*(14+12*i);y=486-10*i
            diamond(x,y,7,gold)
    d.ellipse((278,63,507,242),'white')
    d.ellipse((317,43,536,219),'#008454')
    for x,y in ((433,74),(380,120),(486,120),(432,167),(542,167)):star(x,y,24)
flag();save(44)
for i,(bg,mid) in enumerate([(red,'#641d33'),(green,deep),('#8a3927','#63251b'),('#152e55','#881c32')]):
    canvas(bg)
    for offset,col,width in ((7,gold,9),(25,cream,4),(40,mid,44),(95,gold,5)):
        d.rectangle((offset,offset,1023-offset,511-offset),outline=col,width=width)
    for y in (62,448):braid(y,23,gold,mid)
    for x in (236,512,788):gol(x,255,128,mid)
    for x in (375,650):
        for y in (151,358):diamond(x,y,38,cream);diamond(x,y,25,mid)
    save(40+i)
    save((1,2,10,11)[i],True)
canvas(green)
for x in range(0,1025,256):gol(x,255,136)
for y in (44,468):braid(y,35,gold,deep)
save(3)
signs={8:('DÜKAN',green),9:('DERMANHANA','#17679c'),12:('ÇAÝHANA',deep),
       13:('BENZIN','#175393'),14:('ÝANGYÇ',green),15:('MIWELER','#be4922'),
       16:('DURALGA',green),17:('ÇÖREK','#924623'),18:('ÝANGYÇ',red),19:('BAZAR',green),
       32:('NAHARHANA',red),33:('MYHMANHANA','#12384a'),34:('AWTOHYZMAT',ink),
       35:('HALYLAR',red),36:('GAWUN','#426924'),37:('SÖWDA',deep),38:('DÜKAN','#942131'),39:('GÖK ÖNÜMLER',green)}
for i,(s,bg) in signs.items():
    canvas(bg)
    d.rounded_rectangle((14,21,1009,490),35,outline=cream,width=13)
    for x in (65,959):diamond(x,256,36,gold)
    label(s,512,238,802,249,cream)
    save(i)
ads=[('TÜRKMENISTAN','GARAŞSYZLYK',green),('AŞGABAT','AK ŞÄHER','#18638a'),
     ('NOWRUZ','BAHAR BAÝRAMY',red),('MYHMANHANA','HOŞ GELDIŇIZ','#37355a'),
     ('ÇAÝHANA','GÖK ÇAÝ','#097254'),('NAHARHANA','MILLI TAGAMLAR','#8d2e26'),
     ('MIWELER','TÄZE HASYL','#974326'),('GAWUN','TÜRKMEN GAWUNY','#276546'),
     ('BAZAR','MIWE WE GÖK ÖNÜMLER','#086979'),('DERMANHANA','SAGLYK','#115986'),
     ('ÇÖREK','TÄZE ÇÖREK','#933f28'),('DÜKAN','HER GÜN AÇYK','#163957'),
     ('TÜRKMEN HALYSY','MILLI MIRAS',red),('HALYLAR','EL HALYLARY',deep),
     ('HALY','TÜRKMEN NAGYŞLARY','#6d2432'),('AWTOHYZMAT','ABATLAMAK',ink),
     ('SUWY TYGŞYTLAŇ','SUW — ÝAŞAÝYŞ','#175a81'),
     ('ÝOLDA SERESAP BOLUŇ','HOWPSUZLYK',deep),('BITARAPLYK','TÜRKMENISTAN',green),
     ('AWAZA','DYNÇ ALYŞ','#195677'),('MARY','GADYMY MERW','#8c4625'),
     ('DAŞOGUZ','KÖNEÜRGENÇ','#775028'),('TÜRKMENABAT','LEBAP',deep),
     ('ARKADAG','HOŞ GELDIŇIZ',green)]
for i,(head,sub,bg) in enumerate(ads):
    canvas(bg)
    if i in (1,18,22,23):
        d.ellipse((70,32,370,332),gold)
        for x,h in ((38,185),(332,219),(108,245),(250,226),(176,281)):
            d.rectangle((x,390-h,x+79,395),cream)
            for j in range(3):
                for y in range(415-h,386,32):d.rectangle((x+j*23+11,y,x+j*23+21,y+17),bg)
            d.rectangle((x-4,384-h,x+82,398-h),'white')
        d.pieslice((163,44,269,164),180,360,'#e5ae37')
        d.rectangle((20,391,421,405),cream)
    elif i in (12,13,14):
        rug=atlas.crop((8+(i-12)*512,2568,504+(i-12)*512,2808)).transpose(Image.Transpose.ROTATE_90)
        tile.paste(rug.resize((308,383)),(58,36))
        for x in range(62,366,10):d.line((x,418,x,432),cream,5)
    elif i in (0,2,3):gol(217,230,192,bg)
    elif i in (19,20,21):
        d.ellipse((102,47,339,284),gold)
        if i==19:
            for y in range(243,425,41):
                for x in range(0,397,86):d.arc((x,y-25,x+92,y+27),0,180,cream,9)
        else:
            d.rectangle((66,241,364,383),cream)
            d.pieslice((109,132,320,334),180,360,green)
            d.rounded_rectangle((163,271,269,436),51,bg)
    else:
        d.ellipse((30,52,397,420),cream)
        if i==7:
            d.ellipse((55,137,374,327),'#db9d24',outline=green,width=8)
            for r in (39,103):d.ellipse((215-r,145,215+r,318),outline='#fff2a2',width=11)
        elif i==15:
            d.ellipse((80,103,348,371),ink);d.ellipse((128,151,300,323),'#b1c8cb')
            d.ellipse((159,182,269,292),ink)
        elif i==16:
            d.polygon([(214,84),(116,232),(312,232)],bg);d.ellipse((109,191,319,369),bg)
            d.arc((134,214,269,342),90,175,'white',10)
        elif i==17:
            d.polygon([(214,84),(68,315),(360,315)],red)
            d.polygon([(214,127),(108,293),(320,293)],cream)
            label('!',214,225,84,124,ink)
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
    save(20+i if i<12 else 45+i-12)
# Pack the pylon labels into the white paint cell, with a solid margin for tinting.
canvas('white')
for i,s in enumerate(('A-92','A-95','DIZEL')):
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
