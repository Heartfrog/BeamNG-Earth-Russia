"""Bake a shared Bishkek civic, square and market atlas. Run after make_kg_homes.py."""
from pathlib import Path
import copy,json,uuid,math
import numpy as np
from PIL import Image,ImageDraw,ImageFont
NAME='bne_kg_city'
SIGNS={2:'ДҮКӨН',3:'НААБАЙКАНА',4:'ДАРЫКАНА',5:'АШКАНА',
       12:'КИЙИМ',13:'БУТ КИЙИМ',14:'КЕЗДЕМЕ',15:'БАЗАР'}

def build():
    src=Image.open('textures/bne_kg_homes.color.png').convert('RGB')
    sheet=Image.new('RGB',(2048,2048))
    def add(t,img):sheet.paste(img.resize((512,512),Image.Resampling.LANCZOS),(512*(t%4),512*(t//4)))
    for i in (7,8,10):
        x=i%4*512;y=i//4*512
        add(i,src.crop((x,y,x+512,y+512)))
    for i,col in zip(SIGNS,'165c6e 963e28 207249 9e3027 344e80 90404a 30695c ac4927'.split()):
        sign=Image.new('RGB',(800,168),'#'+col)
        d=ImageDraw.Draw(sign)
        d.rectangle((15,9,784,158),outline='#ffe4b0',width=5)
        d.text((400,78),SIGNS[i],anchor='mm',font=ImageFont.truetype('segoeuib.ttf',min(108,1030//len(SIGNS[i]))),fill='#fff9de')
        add(i,sign)
    # Tesserae in a sun, snow peak and foothill mural.
    mural=Image.new('RGB',(512,512),'#176680')
    d=ImageDraw.Draw(mural)
    for i in range(24):
        t=i*math.pi/12
        d.line((310+91*math.cos(t),158+91*math.sin(t),310+143*math.cos(t),158+143*math.sin(t)),fill='#ffb33d',width=8)
    d.ellipse((227,75,393,241),fill='#f4a336')
    for x,y,r in [(390,201,193),(68,184,185),(215,133,188)]:
        d.polygon([(x-r,422),(x,y),(x+r,422)],fill='#a4c9ce')
        d.polygon([(x,y),(x+r,422),(x-18,422)],fill='#315381')
        d.polygon([(x-r*.4,y+.4*(422-y)),(x,y),(x+r*.32,y+.32*(422-y)),(x+15,y+60),(x,y+88),(x-13,y+61)],fill='#fff7dc')
    for i,col in enumerate(['#327683','#d77838','#eaba56','#963b2a']):
        y=340+i*38
        d.polygon([(0,y),(142,y+38),(328,y-23),(512,y+17),(512,512),(0,512)],fill=col)
    rng=np.random.default_rng(624)
    pix=np.asarray(mural.resize((72,72))).astype(float)+rng.normal(0,11,(72,72,1))
    mural=Image.fromarray(np.clip(pix,0,255).astype('uint8')).resize((512,512),Image.Resampling.NEAREST)
    d=ImageDraw.Draw(mural)
    for x in range(0,512,7):
        d.line((0,x,512,x),fill='#6c6358')
        d.line((x,0,x,512),fill='#6c6358')
    add(1,mural)
    for i in (0,6,9,11):
        img=Image.new('RGB',(512,512),'#e9e5d9')
        d=ImageDraw.Draw(img)
        if i==0:
            for q in range(0,513,64):
                d.line((q,0,q,512),fill='#88877b',width=3)
                d.line((0,q,512,q),fill='#88877b',width=3)
            for q in (12,26):d.rectangle((q,q,511-q,511-q),outline='#a06b58',width=6)
        if i==6:
            for x in range(0,512,128):
                for y in range(0,512,128):
                    for r,col in [(64,'#326779'),(52,'#f3ca74'),(38,'#ad442f'),(21,'#ffebbd')]:
                        d.polygon([(x+64-r,y+64),(x+64,y+64-r),(x+64+r,y+64),(x+64,y+64+r)],col)
        if i in (9,11):
            for x in range(0,512,23 if i==11 else 13):
                d.rectangle((x,0,x+6,512),fill='#a8a9ac')
                d.line((x+7,0,x+7,512),fill='white',width=3)
            if i==9:img=img.transpose(Image.Transpose.ROTATE_90)
            else:
                d.rectangle((8,8,503,503),outline='#606268',width=18)
                for x in (75,192,253,316,437):
                    d.rectangle((x,21,x+9,491),fill='#55565a')
                    d.line((x+9,21,x+9,491),fill='white',width=4)
        add(i,img)
    sheet.save('textures/'+NAME+'.color.png')
    path=Path('server/ps_assets/materials.json')
    data=json.loads(path.read_bytes())
    obj=copy.deepcopy(data['bne_kg_homes'])
    obj.update(name=NAME,mapTo=NAME,persistentId=str(uuid.uuid5(uuid.NAMESPACE_URL,NAME)))
    obj['Stages'][0]['baseColorMap']=obj['Stages'][0]['baseColorMap'].replace('bne_kg_homes',NAME)
    data[NAME]=obj
    path.write_bytes((json.dumps(data,indent=2,ensure_ascii=False)+'\n').encode())

if __name__=='__main__':build()
