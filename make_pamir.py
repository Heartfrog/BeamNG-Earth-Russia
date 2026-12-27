"""Weathered Pamir masonry, timber, mountain service signs and corrugated steel."""
from pathlib import Path
import copy,json,uuid
from PIL import Image,ImageDraw,ImageFont
import numpy as np

NAME='bne_tj_pamir'
def tile(i):
    rng=np.random.default_rng(750+i)
    im=Image.new('RGB',(512,512),'white')
    d=ImageDraw.Draw(im)
    if i==0:
        d.rectangle((0,0,512,512),'#675f54')
        for j in range(14):
            y=j*38
            x=-int(rng.integers(8,75))
            while x<512:
                w=int(rng.integers(42,127))
                k=int(rng.integers(120,209))
                r=int(rng.integers(3,13))
                p=[(x+4,y+r),(x+r+1,y+2),(x+w-9,y+2),(x+w-2,y+8),(x+w-4,y+32),(x+w-r,y+36),(x+9,y+36),(x+2,y+29)]
                d.polygon(p,(k+12,k+3,k-9));d.line(p[0:4],(k+30,k+25,k+17),2)
                x+=w
    if i in (1,2,10,11):
        base={1:(234,228,214),2:(178,148,108),10:(174,164,147),11:(152,145,132)}[i]
        d.rectangle((0,0,512,512),base)
        if i==10:
            for y in range(0,512,128):d.line((0,y,512,y),'#807466',4)
            for x in range(0,512,256):d.line((x,0,x,512),'#8f8574',4)
        for j in range(140 if i>=10 else 47):
            x,y=rng.integers(0,512,2)
            if j%3:y=512-int(rng.integers(0,76))
            r=int(rng.integers(3,24 if i>=10 else 10))
            d.polygon([(x-r,y),(x,y-r),(x+r,y+r),(x,y+r)],tuple(int(c-r*2) for c in base))
        if i==11:
            for j in range(6):
                x=int(rng.integers(0,500));y=int(rng.integers(0,410))
                for k in range(8):
                    X=x+int(rng.integers(-14,20));Y=y+int(rng.integers(4,23))
                    d.line((x,y,X,Y),'#54473c',3);x,y=X,Y
    if i in (3,4,12):
        d.rectangle((0,0,512,512),'#64452f' if i==3 else '#e7e6dc')
        for x in range(0,512,32):
            d.rectangle((x,0,x+4,512),'#3e3126' if i==3 else '#888d8b')
            d.rectangle((x+5,0,x+10,512),'#8d6745' if i==3 else '#b5bab8')
        if i==12:
            for _ in range(90):
                x=int(rng.integers(0,512));y=512-int(rng.integers(0,89))
                d.rectangle((x,y,x+4,y+int(rng.integers(7,170))),'#a26340')
    if i in (5,6,13):
        d.rectangle((0,0,512,512),'#493d33')
        for j in range(3):
            for k in range(2):
                x,y=j*149+32,k*224+32
                d.rectangle((x,y,x+145,y+217),'#202e33' if i!=6 else '#17262a',outline='#bfafa0' if i==5 else '#75726a',width=10)
                if i!=6:d.rectangle((x+12,y+14,x+134,y+190),'#698192' if k==0 else '#465b63')
                if i==6 and j==1:d.polygon([(x+12,y+12),(x+123,y+10),(x+36,y+96)],'#73807b')
        if i==6:d.line((2,429,510,116),'#846548',47)
        if i==13:d.rectangle((14,300,498,425),'#694632')
    if i in (8,9,14,15):
        im=Image.new('RGB',(1024,224),{8:'#205181',9:'#963927',14:'#25635b',15:'#7c2b20'}[i])
        d=ImageDraw.Draw(im)
        d.rectangle((12,10,1012,214),outline='#eae2c8',width=8)
        d.text((512,101),{8:'ДӮКОН',9:'СӮЗИШВОРӢ',14:'ОБ · НЕРӮ',15:'БОЗОР'}[i],anchor='mm',font=ImageFont.truetype('segoeuib.ttf',125),fill='#fff3da')
        return im.resize((512,512))
    if i==7:return im
    pat=rng.normal(0,6,(512,512))+np.asarray(Image.fromarray(rng.integers(0,25,(18,18),dtype='uint8')).resize((512,512)),float)-12
    return Image.fromarray(np.clip(np.asarray(im)+pat[:,:,None],0,255).astype('uint8'))

def build():
    im=Image.new('RGB',(2048,2048))
    for i in range(16):im.paste(tile(i),(512*(i%4),512*(i//4)))
    im.save('textures/'+NAME+'.color.png')
    p=Path('server/ps_assets/materials.json')
    data=json.loads(p.read_bytes());o=copy.deepcopy(data['bne_tj_city'])
    o.update(name=NAME,mapTo=NAME,persistentId=str(uuid.uuid5(uuid.NAMESPACE_URL,NAME)))
    s=o['Stages'][0];s['baseColorMap']=s['baseColorMap'].replace('bne_tj_city',NAME)
    data[NAME]=o
    p.write_bytes((json.dumps(data,indent=2,ensure_ascii=False)+'\n').encode())
if __name__=='__main__':build()
