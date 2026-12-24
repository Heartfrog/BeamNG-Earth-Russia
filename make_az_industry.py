"""Shared tile atlas for weathered steel, tanks, plant and loading yards."""
from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import json,uuid,copy,random
NAME='bne_az_industry'
def build():
    atlas=Image.new('RGB',(2048,2048))
    rng=random.Random(762)
    for i in range(16):
        im=Image.new('RGB',(512,512),'#eceae6')
        d=ImageDraw.Draw(im)
        if i in (0,1,2,3,8,13):
            for x in range(0,512,32 if i in (0,8) else 128):
                d.rectangle((x,0,x+3,511),'#827a71')
                d.rectangle((x+4,0,x+8,511),'#fffcf5')
            for y in (3,254,506):
                d.line((0,y,511,y),fill='#938c82',width=3)
                for x in range(14,512,32):d.ellipse((x,y,x+4,y+4),'#675c53')
            for j in range(95 if i in (1,3,13) else 230):
                x=rng.randrange(512);y=rng.choice((0,252,rng.randrange(512)))
                d.rectangle((x,y,x+rng.randrange(2,12),y+rng.randrange(3,136)),rng.choice(('#ac8f79','#c7b39f','#d2cbc2','#dfd7c7')))
            if i==3:d.rectangle((0,140,511,206),'#a84128')
        elif i==4:
            for x in range(0,512,64):
                for y in range(0,512,128):
                    d.rectangle((x+4,y+4,x+61,y+124),rng.choice(('#354450','#5d7482','#423e38','#88969b')))
        elif i==5:
            for y in range(0,512,18):d.line((0,y,512,y),fill='#61595a',width=4)
            d.rectangle((0,0,511,511),outline='#3b3f42',width=17)
        elif i==6:
            d.rectangle((0,0,511,511),'#e9ad23')
            for x in range(-512,512,128):d.polygon([(x,0),(x+64,0),(x+576,512),(x+512,512)],fill='#252425')
        elif i in (9,10):
            d.rectangle((0,0,511,511),'#1d4247' if i==9 else '#ab412c')
            d.rectangle((9,10,501,502),outline='white',width=10)
            d.text((256,232),'TƏMİR' if i==9 else 'NEFT',font=ImageFont.truetype('segoeuib.ttf',130),anchor='mm',fill='white')
        elif i==11:
            for j in range(22000):
                x=rng.randrange(512);y=rng.randrange(512)
                v=rng.randrange(110,247)
                d.rectangle((x,y,x+3,y+3),(v,v,v))
        atlas.paste(im,((i%4)*512,(i//4)*512))
    atlas.save('textures/'+NAME+'.color.png')
    f=Path('server/ps_assets/materials.json')
    data=json.loads(f.read_bytes());mat=copy.deepcopy(data['bne_az_baku'])
    mat.update(name=NAME,mapTo=NAME,persistentId=str(uuid.uuid5(uuid.NAMESPACE_URL,NAME)))
    mat['Stages'][0]['baseColorMap']=mat['Stages'][0]['baseColorMap'].replace('bne_az_baku',NAME)
    data[NAME]=mat
    f.write_bytes((json.dumps(data,ensure_ascii=False,indent=2)+'\n').encode())
if __name__=='__main__':build()
