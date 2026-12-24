"""Rebuild Azerbaijani street enamel and regulatory sign textures after prepare."""
import sys,json,uuid
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
sys.path.insert(0,'.runtime/server')
from azguides import CHARS
assert len(CHARS)<=64
im=Image.new('RGB',(2048,2048))
d=ImageDraw.Draw(im)
font=ImageFont.truetype('segoeuib.ttf',97)
for n,(bg,fg) in enumerate([('#174d89','white'),('#f6f2e8','#193858'),('#00645d','white'),('#233448','#ffefce')]):
    x=n%2*1024;y=n//2*1024
    d.rectangle((x,y,x+1023,y+1023),bg)
    for i,c in enumerate(CHARS):
        a=x+128*(i%8);b=y+128*(i//8)
        if c=='_':d.rectangle((a,b,a+127,b+127),fg)
        else:d.text((a+64,b+61),c,fg,font=font,anchor='mm')
im.save('textures/bne_az_addresses.color.png')
# Shared Vienna silhouettes, striped pedestrian crossings, dark mast signal.
im=Image.open('textures/bne_ge_traffic.color.png').convert('RGBA')
d=ImageDraw.Draw(im)
for cx in (256,768):
    for i in range(-2,3):
        a=cx+60*i
        d.polygon([(a-14,1948),(a+15,1948),(a+20+i*6,1970),(a-19+i*6,1970)],'#14181d')
d.rounded_rectangle((713,166,823,425),48,'#121820')
for i,color in enumerate(['#ed192c','#ffcc00','#00a864']):
    y=214+i*81
    d.ellipse((733,y-35,803,y+35),color)
im.save('textures/bne_az_traffic.color.png')
path=Path('server/ps_assets/materials.json')
m=json.loads(path.read_bytes())
for key in ['bne_ge_traffic','bne_ge_addresses']:
    name=key.replace('_ge_','_az_')
    m[name]=json.loads(json.dumps(m[key]).replace(key,name))
    m[name]['persistentId']=str(uuid.uuid5(uuid.NAMESPACE_URL,'beamng-earth/'+name))
path.write_bytes((json.dumps(m,ensure_ascii=False,indent=2)+'\n').encode())
