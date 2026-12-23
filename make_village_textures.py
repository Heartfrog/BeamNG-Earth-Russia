"""Rebuild the cutout timber panels, drainage textures and digit strip."""
from PIL import Image,ImageDraw,ImageFont
import numpy as np
import json,uuid
from pathlib import Path
root=Path(__file__).parent
path=root/'server/ps_assets/materials.json'
mats=json.loads(path.read_bytes())
def save(im,name,cutout=False):
    im.save(root/'textures'/(name+'.color.png'))
    base=mats['bne_highway_markers']
    stage=dict(base['Stages'][0],baseColorMap=base['Stages'][0]['baseColorMap'].replace(base['name'],name))
    mats[name]=dict(base,name=name,mapTo=name,Stages=[stage],persistentId=str(uuid.uuid5(uuid.NAMESPACE_URL,name)))
    if cutout:mats[name].update(doubleSided=True,alphaTest=True,alphaRef=100)
im=Image.new('RGB',(2048,256),'#16509a')
d=ImageDraw.Draw(im)
font=ImageFont.truetype('arialbd.ttf',171)
for i in range(12):
    x=i*128
    for y in (12,235):d.rectangle((x,y,x+127,y+8),'white')
    if i<10:d.text((x+64,125),str(i),font=font,anchor='mm',fill='white')
    else:
        l=x+(35 if i==10 else 78)
        d.rectangle((l,12,l+14,243),'white')
d.rectangle((1536,0,2047,255),'#919699')
save(im,'bne_kilometres')
rng=np.random.default_rng(52)
atlas=Image.new('RGBA',(1024,1024))
for i,col in enumerate(['466b58','508794','9e493c','dfdac6','927560','6c6050','446391','6d8854',
                        '345372','343934','797544','473e2c','97958b','95734c','bdb7a4','957144']):
    a=Image.new('RGBA',(256,256),'#'+col if i>=8 else (0,0,0,0))
    d=ImageDraw.Draw(a)
    if i<8:
        for y in (84,185):d.rectangle((0,y,255,y+18),'#66513b')
        for j in range(10):
            x=2+j*25
            y=int(rng.integers(6,14))
            d.polygon([(x,y+16),(x+10,y),(x+20,y+16),(x+20,255),(x,255)],'#'+col)
            d.line((x,y+16,x,255),'#a69d89',1)
            d.line((x+20,y+16,x+20,255),'#443b31',2)
            for h in (93,194):d.ellipse((x+9,h,x+12,h+3),'#292927')
            for _ in range(19):
                xx=x+int(rng.integers(2,19));yy=int(rng.integers(26,255))
                d.line((xx,yy,xx,yy+int(rng.integers(2,24))),'#806d53')
    if i==8:
        d.rectangle((26,42,229,61),'#192128')
        d.rectangle((78,136,178,190),'#eee6d1')
        d.line([(78,136),(128,166),(178,136)],'#504638',4)
    if i==12:
        for j,c in [(8,'#686354'),(24,'#bab6a9'),(40,'#27271f'),(54,'#151610')]:d.ellipse((j,j,255-j,255-j),c)
    if i==15:
        a=Image.new('RGBA',(256,256))
        d=ImageDraw.Draw(a)
        for _ in range(100):
            x,y=map(int,rng.integers([0,42],[256,246]))
            d.line((x,y,x+6,256),'#496033',4)
            d.ellipse((x-10,y+4,x+4,y+32),['#52692f','#748b37','#3f6337'][x%3])
            if y<175:
                d.ellipse((x-8,y-8,x+8,y+8),['#db3739','#f8df89','#f5ecdc','#dc8230'][x%4])
                d.ellipse((x-3,y-3,x+3,y+3),'#eabc3e')
    pixels=np.array(a)
    rgb=pixels[:,:,:3].astype(float)
    rgb+=rng.normal(0,14 if i in (10,11) else 5,(256,256,1))
    if i<8:
        rgb+=rng.normal(0,8,(1,256,1))
        rgb-=np.maximum(0,np.arange(256)-175)[:,None,None]*.45
    pixels[:,:,:3]=rgb.clip(0,255)
    atlas.paste(Image.fromarray(pixels),(i%4*256,i//4*256))
save(atlas,'bne_village_verge',True)
path.write_bytes((json.dumps(mats,ensure_ascii=False,indent=2)+'\n').encode())
