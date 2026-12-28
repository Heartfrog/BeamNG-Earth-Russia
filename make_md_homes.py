"""Moldovan plaster, limestone, roof, painted gates and Romanian shop bands."""
from pathlib import Path
import math,copy,json,uuid
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from make_tj_homes import masonry

MAT='bne_md_homes'
SIGNS=('ALIMENTARĂ','BRUTĂRIE','FARMACIE','MAGAZIN','FLORĂRIE','PLĂCINTE')
ROOT=Path('textures')

def gate(i):
    base=('#286274','#763d3d','#276254','#30456d')[i]
    high=('#e8debd','#dba95b','#d4d7bf','#c4dbed')[i]
    ink='#192e36'
    im=Image.new('RGB',(512,512),base)
    d=ImageDraw.Draw(im)
    for x in range(0,512,32):
        d.line((x,0,x,512),ink,4)
        d.line((x+4,0,x+4,512),'#7e918a',2)
    for k in (17,35,57):
        d.rectangle((k,k,511-k,511-k),outline=ink,width=10)
        d.rectangle((k+2,k+2,509-k,509-k),outline=high,width=3)
    for y in (92,420):
        for x in range(93,429,54):d.polygon([(x-19,y),(x,y+20),(x+19,y),(x,y-20)],ink,high,3)
    for color,w in ((ink,15),(high,5)):
        for j in range(4+i*2):
            t=math.tau*j/(4+i*2)
            def pt(x,y):
                return (256+x*math.cos(t)-y*math.sin(t),256+x*math.sin(t)+y*math.cos(t))
            d.line([pt(20,0),pt(74,-33),pt(135,0),pt(74,33),pt(20,0)],color,w)
            for side in (-1,1):
                d.line([pt(101+r*math.cos(r*.25),side*(51+r*math.sin(r*.25))) for r in range(1,33)],color,w)
        d.ellipse((225,225,287,287),fill=base,outline=color,width=w)
    return im

def roof(clay):
    y,x=np.mgrid[:512,:512]
    value=209+np.random.default_rng(106).normal(0,4,x.shape)+26*np.cos(x*math.pi/8)
    if clay:
        value+=10-29*(y%32<4)-12*(y%32<8)
        value+=np.random.default_rng(7).normal(0,10,(16,32))[y//32,x//16]
    return Image.fromarray(np.clip(value,0,255).astype('uint8')).convert('RGB')

def build():
    atlas=Image.open(ROOT/'bne_tj_homes.color.png').convert('RGB')
    def tile(t,img):
        atlas.paste(img.resize((512,512),Image.Resampling.LANCZOS),((4*(t//16)+t%4)*512,t%16//4*512))
    for i in range(4):tile(23+i,gate(i))
    tile(11,roof(False))
    tile(27,roof(True))
    tile(28,masonry(913,69,140))
    tile(29,masonry(915,28,69))
    for t in (14,20,21,22,30,31):
        im=Image.new('RGB',(768,108),'#fff8e6')
        d=ImageDraw.Draw(im)
        c=('#315b77','#953d37','#196555')[t%3]
        for y in (5,100):d.line((0,y,768,y),c,6)
        for x in range(48,768,96):
            for r,color in [(41,c),(28,'#fff8e6'),(15,'#ae5137')]:
                d.polygon([(x-r,54),(x,54+r),(x+r,54),(x,54-r)],color)
            d.rectangle((x+43,48,x+53,60),c)
        tile(t,im)
    for i,(t,text) in enumerate(zip((12,13,16,17,18,19),SIGNS)):
        sign=Image.new('RGB',(856,194),('#246780','#993f24','#146441','#24416a','#7c3552','#a32f2e')[i])
        d=ImageDraw.Draw(sign)
        d.rounded_rectangle((8,8,847,185),12,outline='#fff3d3',width=6)
        f=ImageFont.truetype('segoeuib.ttf',103)
        assert d.textlength(text,font=f)<796 and all(bytes(f.getmask(c))!=bytes(f.getmask(chr(0x10ffff))) for c in text)
        d.text((428,88),text,anchor='mm',font=f,fill='white')
        tile(t,sign)
    atlas.save(ROOT/(MAT+'.color.png'))
    base=Path('server/ps_assets')
    path=base/'materials.json'
    data=json.loads(path.read_bytes())
    obj=copy.deepcopy(data['bne_uz_homes'])
    obj.update(name=MAT,mapTo=MAT,persistentId=str(uuid.uuid5(uuid.NAMESPACE_URL,MAT)))
    st=obj['Stages'][0]
    st['baseColorMap']=st['baseColorMap'].replace('bne_uz_homes',MAT)
    data[MAT]=obj
    path.write_bytes((json.dumps(data,indent=2,ensure_ascii=False)+'\n').encode())
    path=base/'night.json'
    data=json.loads(path.read_bytes())
    data[MAT]=data['bne_uz_homes']
    path.write_bytes((json.dumps(data,indent=2)+'\n').encode())

if __name__=='__main__':build()
