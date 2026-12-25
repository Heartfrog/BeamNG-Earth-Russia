"""Generate one atlas for the lake and mountain modules."""
from pathlib import Path
import copy,json,uuid,math
from PIL import Image,ImageDraw,ImageFont
import numpy as np
NAME='bne_kg_issyk'

def build():
    root=Path('textures')
    src=Image.open(root/'bne_kg_homes.color.png').convert('RGB')
    atlas=src.copy()
    def put(i,t):atlas.paste(t.resize((512,512),Image.Resampling.LANCZOS),(512*(i%4),512*(i//4)))
    for i,j in ((4,4),(5,10),(8,8)):
        x=j%4*512;y=j//4*512
        put(i,src.crop((x,y,x+512,y+512)))
    rng=np.random.default_rng(986)
    for i in (0,1,9):
        base=Image.new('RGB',(512,512),'#6d6256' if i==1 else '#f8f3e5')
        d=ImageDraw.Draw(base)
        if i==0:
            for y in range(0,512,32):
                c=int(rng.integers(196,230))
                d.rectangle((0,y,511,y+31),(c,c-20,c-44))
                d.line((0,y,511,y),'#826149',width=3)
                d.line((0,y+3,511,y+3),'#f8ddae',width=2)
                for _ in range(17):
                    x=int(rng.integers(-40,500));v=y+int(rng.integers(6,29))
                    d.line((x,v,x+int(rng.integers(40,160)),v),(c-13,c-35,c-61))
        if i==1:
            for y in range(0,512,52):
                x=int(rng.integers(-94,0))
                while x<512:
                    w=int(rng.integers(64,139))
                    c=int(rng.integers(123,206))
                    d.rounded_rectangle((x+2,y+1,x+w-1,y+49),radius=8,fill=(c,c-9,c-21),outline='#d9cdb5',width=2)
                    x+=w
        noise=rng.normal(0,6 if i==9 else 8,(512,512,1))
        put(i,Image.fromarray(np.clip(np.asarray(base)+noise,0,255).astype('uint8')))
    for i in (2,3,6,15):
        tile=Image.new('RGB',(768,384),{2:'#175568',3:'#912f2c',6:'#526673',15:'#70422d'}[i])
        d=ImageDraw.Draw(tile)
        if i in (2,3):
            for y in (28,355):d.line((0,y,768,y),'#ffcf82',width=17)
            for x in range(0,769,256):
                for r,c in ((123,'#ffedbe'),(97,'#225565'),(62,'#eaba64'),(31,'#752622')):
                    d.polygon([(x+r,192),(x,192-r),(x-r,192),(x,192+r)],fill=c)
                for y in (96,288):
                    d.polygon([(x+61,y),(x+128,y-48),(x+195,y),(x+128,y+48)],fill='#f6da96')
        elif i==6:
            for x in range(0,769,128):
                for y in range(0,385,128):
                    d.line([(x,y-80),(x+55,y),(x,y+80),(x-55,y),(x,y-80)],fill='#faf2d9',width=19)
                    d.ellipse((x-18,y-18,x+18,y+18),fill='#d4c298')
        else:
            for x in range(-384,1153,192):
                for s in (-1,1):d.line((x,0,x+384*s,384),'#d5a466',width=15)
            for y in (18,366):d.line((0,y,768,y),'#9a5a34',width=34)
        put(i,tile)
    door=Image.new('RGB',(320,512),'#613923')
    d=ImageDraw.Draw(door)
    for x in (16,163):
        d.rectangle((x,14,x+141,494),fill='#9c3f28',outline='#e4bb71',width=10)
        for y in (55,269):door.paste(src.crop((1024,1536,1536,2048)).resize((118,174)),(x+12,y))
    put(10,door)
    for i,label in ((12,'ЫСЫК-КӨЛ'),(13,'КОНОК ҮЙ')):
        tile=Image.new('RGB',(800,166),'#145569' if i==12 else '#673e29')
        d=ImageDraw.Draw(tile)
        d.rectangle((10,8,788,156),outline='#f9d68f',width=6)
        d.text((400,80),label,font=ImageFont.truetype('segoeuib.ttf',98),fill='#fff2d4',anchor='mm')
        put(i,tile)
    atlas.save(root/(NAME+'.color.png'))
    p=Path('server/ps_assets/materials.json')
    data=json.loads(p.read_bytes())
    obj=copy.deepcopy(data['bne_kg_homes'])
    obj.update(name=NAME,mapTo=NAME,persistentId=str(uuid.uuid5(uuid.NAMESPACE_URL,NAME)))
    stage=obj['Stages'][0]
    stage['baseColorMap']=stage['baseColorMap'].replace('bne_kg_homes',NAME)
    data[NAME]=obj
    p.write_bytes((json.dumps(data,indent=2,ensure_ascii=False)+'\n').encode())
if __name__=='__main__':build()
