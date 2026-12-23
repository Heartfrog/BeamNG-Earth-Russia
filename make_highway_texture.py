"""Offline build of the shared highway atlas. No game launch dependency."""
from pathlib import Path
import json,uuid
import numpy as np
from PIL import Image,ImageDraw
root=Path(__file__).resolve().parent
im=Image.new('RGB',(1024,1024),'#e6e6df')
d=ImageDraw.Draw(im)
for j in range(4):
    x=128*j
    by=j>=2
    slope=0 if by else (54 if j==0 else -54)
    y=86-slope/2
    d.polygon([(x,y),(x+127,y+slope),(x+127,y+slope+142),(x,y+142)],'#191d21')
    # The approaching face is red, the reverse face is white or amber.
    col=('#de2328','#f7f8f3','#db1925','#ffc13e')[j]
    if by:
        for a in (135,185):
            d.ellipse((x+39,a-23,x+88,a+23),'#737574')
            d.ellipse((x+42,a-20,x+85,a+20),col)
    else:
        d.rounded_rectangle((x+30,110,x+98,204),6,'#616769')
        d.rounded_rectangle((x+34,114,x+94,200),4,col)
    d.line((x+7,0,x+7,511),'#b8b9b4',4)
    d.line((x+119,0,x+119,511),'#b8b9b4',4)
for i in range(6):
    d.rectangle((512,85*i,639,85*i+84),('#fa5417','#fffbe9')[i%2])
for i,col in enumerate(('#90999e','#dadad4','#373b40')):
    d.rectangle((640+128*i,0,767+128*i,511),col)
for j in range(2):
    a=512*j
    d.rectangle((a,512,a+511,1023),'#e8e9e5')
    d.rounded_rectangle((a+14,526,a+497,1009),19,'#c81e27')
    d.polygon([(a+(512-x if j else x),512+y) for x,y in
               ((74,42),(224,42),(438,256),(224,470),(74,470),(288,256))],'#fffdf6')
rng=np.random.default_rng(97)
pixels=np.array(im,dtype=float)
pixels+=rng.normal(0,3,(1024,1024,1))
pixels[:512,:512]-=np.clip(np.arange(512)[:,None,None]-350,0,None)*rng.uniform(.1,.34,(512,512,1))
name='bne_highway_markers'
Image.fromarray(np.clip(pixels,0,255).astype('uint8')).save(root/'textures'/(name+'.color.png'))
path=root/'server/ps_assets/materials.json'
mats=json.loads(path.read_bytes())
mats[name]=dict(name=name,mapTo=name,version=1.5,persistentId=str(uuid.uuid5(uuid.NAMESPACE_URL,name)),
    Stages=[dict(baseColorMap='/levels/beamng_earth/art/shapes/beamngEarth/'+name+'.color.png',
                 baseColorFactor=[1,1,1,1],roughnessFactor=.56,metallicFactor=.08)],**{'class':'Material'})
path.write_text(json.dumps(mats,ensure_ascii=False,indent=2)+'\n','utf8')
