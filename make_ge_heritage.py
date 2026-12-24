"""Generate original tileable masonry and painted architectural details for Georgia."""
from pathlib import Path
import json,uuid,random
import numpy as np
from PIL import Image,ImageDraw
rand=random.Random(707)
rng=np.random.default_rng(707)
atlas=Image.new('RGB',(2048,2048))
def tint(col,amt):
    n=rand.randint(-amt,amt)
    return tuple(max(0,min(255,c+n)) for c in col)
def masonry(i):
    t=Image.new('RGB',(512,512),['#9d9079','#544e47','#ba9a82'][i])
    d=ImageDraw.Draw(t)
    h=[64,32,23][i]
    for y in range(0,512,h):
        x=-rand.randrange(80)
        while x<512:
            w=rand.randrange(46,125) if i==1 else 58 if i==2 else rand.randrange(72,149)
            c=tint([(210,191,161),(142,133,120),(168,86,57)][i],26 if i!=1 else 44)
            d.rounded_rectangle((x,y,x+w-3,y+h-3),rand.randrange(3,10) if i==1 else 3,c)
            x+=w
    return t
for i in range(16):
    t=Image.new('RGB',(512,512),'#fdfbf5')
    if i in (0,1,2):t=masonry(i)
    if i in (10,11,12):t=masonry(int(i==12))
    d=ImageDraw.Draw(t)
    if i in (4,5,6):
        h=[48,46,37][i-4]
        for y in range(-5,512,h):
            for x in range(-56 if y//h%2 else 0,512,512 if i==6 else 112):
                w=512 if i==6 else 112
                d.rectangle((x,y,x+w,y+h),tint([(190,92,56),(84,94,101),(145,102,65)][i-4],20),outline='#463e36',width=3)
                if i==4:
                    for k in range(x,x+w,28):
                        d.line((k,y,k,y+h-2),'#7d432c',5)
                        d.line((k+5,y,k+5,y+h-2),'#db8662',4)
                if i==6:
                    for j in range(22):
                        a=rand.randrange(510);b=y+rand.randrange(h)
                        d.line((a,b,a+124,b),tint((120,81,56),20))
    if i in (8,9):
        d.rectangle((0,0,511,511),'#423228',outline='#d0b18c',width=17)
        for j in range(4):
            for k in range(6):
                x=29+j*115;y=26+k*77
                c=rand.choice(['#377b82','#934135','#ddaa53','#416775','#87aba3']) if i==9 and (k in (0,5) or j in (0,3)) else rand.choice(['#4b5757','#586564','#404947'])
                d.rectangle((x,y,x+106,y+69),c,outline='#c4a276',width=3)
                if i==9:d.polygon([(x+53,y+4),(x+97,y+34),(x+53,y+65),(x+9,y+34)],outline='#dac79c',width=5)
        d.line((256,5,256,510),'#a9896d',17)
    if i in (10,11):
        for r,c in ((220,'#635643'),(207,'#e2c8a5'),(172,'#a38a69'),(150,'#3b2a22')):
            d.pieslice((256-r,238-r,256+r,238+r),180,360,c)
            d.rectangle((256-r,238,256+r,511),c)
        if i==10:
            for x in range(117,405,37):d.rectangle((x,242,x+32,512),tint((106,66,43),18))
            for y in (278,441):d.line((120,y,390,y),'#32271f',13)
            d.line((256,240,256,512),'#2e2018',10)
        else:
            d.line((256,100,256,512),'#c4aa84',19)
            d.line((115,252,397,252),'#c4aa84',22)
    if i==12:
        d.rectangle((198,49,315,452),'#332e26',outline='#ac9980',width=10)
        d.rectangle((145,23,365,75),'#a99577')
    if i==13:
        d.rectangle((0,0,511,511),'#4b443e')
        for x in range(0,512,64):
            for y in (50,230):
                d.polygon([(x+32,y),(x+62,y+93),(x+32,y+188),(x+2,y+93)],outline='#faf2df',width=13)
        for y in (20,445,492):d.line((0,y,511,y),'#f0e6cc',32)
    if i==14:
        d.rectangle((0,0,511,511),'#ae906f')
        for y in (39,462):d.line((0,y,511,y),'#e0c69c',47)
        for x in range(0,512,128):
            d.polygon([(x+64,85),(x+126,254),(x+64,427),(x+2,254)],outline='#685139',width=22)
            d.ellipse((x+49,202,x+79,300),'#ffdfab')
    if i==15:
        for x in range(0,512,51):d.rectangle((x,0,x+50,511),tint((92,63,44),16),outline='#362417',width=4)
        d.line((23,475,478,24),'#926e48',41)
        d.rectangle((0,0,511,511),outline='#46352c',width=31)
    a=np.array(t,float)
    if i!=7:
        a+=rng.normal(0,8,(512,512,1))
        a+=np.asarray(Image.fromarray(rng.normal(0,8,(32,32)).astype('f')).resize((512,512)))[:,:,None]
    atlas.paste(Image.fromarray(a.clip(0,255).astype('uint8')),(512*(i%4),512*(i//4)))
name='bne_ge_heritage'
atlas.save('textures/'+name+'.color.png')
path=Path('server/ps_assets/materials.json')
m=json.loads(path.read_bytes())
base=m['bne_ge_homes']
stage=base['Stages'][0]
m[name]=dict(base,name=name,mapTo=name,persistentId=str(uuid.uuid5(uuid.NAMESPACE_URL,name)),
             Stages=[dict(stage,baseColorMap=stage['baseColorMap'].replace(base['name'],name))])
path.write_bytes((json.dumps(m,ensure_ascii=False,indent=2)+'\n').encode())
