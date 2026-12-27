"""Bake the Dushanbe buildings, square and boulevard material."""
import copy,json,math,uuid
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from make_tj_homes import ornament,rosette,COLORS

NAME='bne_tj_city'

def build():
    atlas=Image.new('RGB',(2048,2048))
    rng=np.random.default_rng(7281)
    for i in range(16):
        im=Image.new('RGB',(512,512),'white')
        d=ImageDraw.Draw(im)
        if i<6:
            for x in range(6,506,125):
                for y in range(6,506,125):
                    if i<4:
                        d.rectangle((x,y,x+124,y+124),'#243d52')
                        tint=[(63,157,184),(44,123,142),(82,123,168),(176,140,70)][i]
                        k=rng.uniform(.74,1.05)
                        for j in range(114):
                            col=tuple(int(v*k*(1.13-j*.003)) for v in tint)
                            d.line((x+4,y+j+3,x+121,y+j+3),col)
                        d.line((x,y,x+123,y),'#bbcace',3)
                        d.line((x+3,y,x+3,y+124),'#abc1c7',2)
                        d.line((x,y+96,x+123,y+96),'#304351',3)
                    else:
                        d.rectangle((x,y,x+124,y+124),('#fffdf3','#f3deba')[i-4],outline='#dacdbc')
                        d.rectangle((x+13,y+4,x+112,y+115),'#fffdf5')
                        d.rectangle((x+20,y+9,x+105,y+105),'#b19a75')
                        d.rectangle((x+24,y+13,x+101,y+101),rng.choice(['#354856','#526578','#889da8','#4b5963']))
                        for p in (48,76):d.line((x+p,y+13,x+p,y+101),'#ece8db',4)
                        d.line((x+23,y+38,x+101,y+38),'#e6e1d0',4)
                        d.rectangle((x+11,y+109,x+113,y+116),'#b8a997')
        if i==6:
            for s,c in [(19,'#d5aa54'),(32,'#fff4dd'),(48,'#226975'),(68,'#142f42')]:
                d.rounded_rectangle((s,5+s,512-s,806),240-s,c)
            for x in range(118,401,55):d.line((x,250,x,512),'#b89965',5)
            for y in (250,410):d.line((68,y,444,y),'#c09550',6)
            rosette(d,256,160,78,12,COLORS[1])
        if i in (7,8):
            y,x=np.indices((512,512))
            veins=np.sin(x*.041+y*.074+2*np.cos(y*.048)+np.cos(x*.033))
            marble=251-8*veins**16+rng.normal(0,1.5,x.shape)
            im=Image.fromarray(marble.clip(0,255).astype('uint8')).convert('RGB')
            d=ImageDraw.Draw(im)
            if i==8:
                for j in range(6,512,63):
                    d.line((0,j,512,j),'#c7c1b9',2)
                    for k in range(6,512,125):d.line((k,j,k,j+63),'#d3d0c9',2)
        if i==9:
            d.rectangle((0,0,512,148),'#ce1230')
            d.rectangle((0,364,512,512),'#008547')
            gold='#e9ac12'
            d.polygon([(218,246),(240,279),(256,221),(272,279),(294,246),(280,316),(232,316)],gold)
            d.line((228,327,284,327),gold,8)
            for t in np.linspace(-1.26,1.26,7):
                x,y=256+67*math.sin(t),295-116*math.cos(t)
                d.polygon([(x+math.sin(a*.628)*(4 if a%2 else 9),y-math.cos(a*.628)*(7 if a%2 else 16)) for a in range(10)],gold)
        if i in (10,11):im=ornament(i-9)
        if i in (12,13):
            im=Image.new('RGB',(1024,128),'#104957' if i==12 else '#842837')
            d=ImageDraw.Draw(im)
            d.rectangle((8,6,1016,122),outline='#edbb57',width=5)
            d.text((512,60),('МЕҲМОНХОНА','МАРКАЗИ САВДО')[i-12],font=ImageFont.truetype('segoeuib.ttf',90),anchor='mm',fill='#fff5c9')
            im=im.resize((512,512))
        if i==14:
            for x in range(6,506,50):
                for y in range(6,506,50):
                    d.rectangle((x,y,x+49,y+49),'#eedfcb' if (x+y)//50%2 else '#e5cda8',outline='#bcaa90')
            rosette(d,256,256,192,16,COLORS[1])
        if i==15:
            for x,c in enumerate(('#c41931','#ffffff','#0a8756')):d.rectangle((x*171,0,x*171+170,512),c)
        atlas.paste(im,(i%4*512,i//4*512))
    atlas.save('textures/'+NAME+'.color.png')
    path=Path('server/ps_assets/materials.json')
    data=json.loads(path.read_bytes())
    obj=copy.deepcopy(data['bne_tj_homes'])
    obj.update(name=NAME,mapTo=NAME,persistentId=str(uuid.uuid5(uuid.NAMESPACE_URL,NAME)))
    stage=obj['Stages'][0]
    stage['baseColorMap']=stage['baseColorMap'].replace('bne_tj_homes',NAME)
    data[NAME]=obj
    path.write_bytes((json.dumps(data,indent=2,ensure_ascii=False)+'\n').encode())

if __name__=='__main__':build()
