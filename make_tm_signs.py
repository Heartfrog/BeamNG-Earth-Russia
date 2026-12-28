"""Four Turkmen enamel plaque layouts."""
import sys,json,uuid
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
sys.path.insert(0,'server')
from tmrefs import CHARS
assert len(CHARS)<=64
im=Image.new('RGB',(2048,2048))
d=ImageDraw.Draw(im)
font=ImageFont.truetype('segoeuib.ttf',94)
for n,(bg,fg) in enumerate([('#006547','white'),('#f6f2e8','#193858'),('#15539d','white'),('#014538','#ffdc81')]):
    x=n%2*1024;y=n//2*1024
    d.rectangle((x,y,x+1023,y+1023),bg)
    for i,c in enumerate(CHARS):
        a=x+128*(i%8);b=y+128*(i//8)
        if c=='_':d.rectangle((a,b,a+127,b+127),fg)
        else:d.text((a+64,b+61),c,fg,font=font,anchor='mm')
im.save('textures/bne_tm_addresses.color.png')

import copy
name='bne_tm_addresses'
p=Path('server/ps_assets/materials.json')
m=json.loads(p.read_bytes())
a=m[name]=copy.deepcopy(m['bne_kz_addresses'])
a.update(name=name,mapTo=name,persistentId=str(uuid.uuid5(uuid.NAMESPACE_URL,name)))
stage=a['Stages'][0]
stage['baseColorMap']=stage['baseColorMap'].replace('bne_kz_addresses',name)
p.write_bytes((json.dumps(m,indent=2,ensure_ascii=False)+'\n').encode())
