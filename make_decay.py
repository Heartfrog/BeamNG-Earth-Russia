"""Generate seamless turf and a 4 x 2 rural building atlas."""
from pathlib import Path
import json,uuid,random
import numpy as np
from PIL import Image,ImageDraw
rng=np.random.default_rng(53)
rand=random.Random(77)
def field(n,h=512,w=512):
    # Periodic cubic interpolation across the tile boundary.
    a=np.pad(rng.standard_normal((n,n)).astype('f'),2,mode='wrap')
    return np.asarray(Image.fromarray(a).resize((w,h),Image.Resampling.BICUBIC,box=(2,2,n+2,n+2)))
def save(name,data):
    Image.fromarray(data.clip(0,255).astype('uint8')).save('textures/'+name+'.color.png')
for dry,name in enumerate(('bne_shadegrass','bne_thingrass')):
    broad=field(5)*.68+field(13)*.45+field(47)*.19
    grit=rng.normal(size=broad.shape)
    soil=np.clip((broad+.23*grit-(.56 if dry else 1.56))*2,0,1)[:,:,None]
    lawn=np.array([106,117,66] if dry else [65,91,49])+field(9)[:,:,None]*[9,9,5]
    turf=lawn*(1-soil)+soil*[132,111,84]
    turf+=(grit*14+field(150)*8+field(40)*5)[:,:,None]
    save(name,turf)
img=Image.new('RGB',(2048,1024))
for i in range(8):
    t=Image.new('RGB',(512,512),'#211f1b')
    d=ImageDraw.Draw(t)
    def tone(c):
        n=rand.randrange(-18,19)
        return tuple(k+n for k in c)
    if i==0:
        for y in range(0,512,39):
            d.rectangle((0,y,512,y+35),tone((104,86,68)))
            for _ in range(55):
                v=rand.randint(y,y+34);x=rand.randrange(500)
                d.line((x,v,x+rand.randrange(15,135),v),tone((84,70,57)),1)
            if rand.random()<.55:
                x=rand.randrange(60,440);d.line((x,y,x+2,y+36),'#302920',3)
    if i==1:
        d.rectangle((0,0,512,512),'#625b50')
        for y in range(0,512,48):
            x=-rand.randrange(96)
            while x<512:
                w=rand.randrange(48,116)
                d.rounded_rectangle((x,y,x+w-5,y+43),8,tone((142,128,108)))
                x+=w
        plaster=Image.new('RGB',t.size,'#b8ad94')
        a=field(5)+.33*field(20)+.18*field(85)
        t.paste(plaster,mask=Image.fromarray(((a>.02)*255).astype('uint8')))
        for x in (65,380):
            for y in range(0,235,11):
                u=x+rand.randrange(-13,15)
                d.line((x,y,u,y+11),'#50473b',rand.randrange(2,6));x=u
    if i in (2,3):
        for x in range(0,512,64):
            d.rectangle((x,0,x+61,512),tone((102,97,86) if i==2 else (127,73,51)))
            for j in range(4):
                d.line((x+16*j,0,x+16*j,512),'#544437',3)
                d.line((x+16*j+4,0,x+16*j+4,512),'#ae9880',2)
        rust=field(8)+field(23)*.6+field(83)*.35
        t.paste('#773f24',(0,0,512,512),Image.fromarray((np.clip(rust-.49,0,1)*165).astype('uint8')))
    if i in (4,5):
        d.rectangle((0,0,511,511),'#262723',outline='#736044',width=30)
        for x in (45,269):
            for y in (42,270):
                if rand.random()<.6:d.polygon([(x,y),(x+192,y),(x+192,y+137),(x+106,y+57),(x+80,y+122)],'#5a615e')
        d.rectangle((242,25,262,490),'#928368')
        d.rectangle((25,244,490,264),'#928368')
        if i==5:
            for y in (77,190,332):
                delta=rand.randint(-68,65)
                d.polygon([(0,y),(512,y+delta),(512,y+delta+72),(0,y+72)],tone((127,97,69)))
                for x in (18,494):d.ellipse((x,y+30+delta*x/512,x+8,y+38+delta*x/512),'#30251b')
    if i==6:
        for x in range(25,490,69):
            d.rectangle((x,rand.randrange(8,54),x+62,501),tone((72,62,51)))
        d.line((10,438,499,128),'#92795a',42)
        d.rectangle((0,0,511,511),outline='#42352b',width=21)
    if i==7:
        d.rectangle((0,0,512,512),'#624d39')
    img.paste(t,(512*(i%4),512*(i//4)))
noise=field(17,1024,2048)*10+field(89,1024,2048)*8+rng.normal(0,9,(1024,2048))
save('bne_decay',np.asarray(img)+noise[:,:,None])
path=Path('server/ps_assets/materials.json')
m=json.loads(path.read_bytes())
for name in ('bne_decay','bne_shadegrass','bne_thingrass'):
    base=m['bne_ru_meadow']
    stage=base['Stages'][0]
    m[name]=dict(base,name=name,mapTo=name,persistentId=str(uuid.uuid5(uuid.NAMESPACE_URL,name)),
                 Stages=[dict(stage,baseColorMap=stage['baseColorMap'].replace(base['name'],name))])
path.write_bytes((json.dumps(m,ensure_ascii=False,indent=2)+'\n').encode())
