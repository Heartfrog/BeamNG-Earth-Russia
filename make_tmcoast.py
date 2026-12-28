"""Bake original wave and hotel signage. Map names are indexed by sorted OSM ID."""
from pathlib import Path
import json,uuid,copy,math
from PIL import Image,ImageDraw,ImageFont

NAME='bne_tm_seaside'

def build():
    data=json.loads(Path('server/data/tmcoast.json').read_bytes())
    titles=[p[1].upper() for p in data['hotels']]
    titles.extend(['MYHMANHANA']*(30-len(titles)))
    titles+=['DEŇIZ MENZILI','TÜRKMENBAŞY']
    atlas=Image.new('RGB',(4096,1024))
    for i,title in enumerate(titles):
        tile=Image.new('RGB',(1024,128),('#08496b','#00656e','#1e4066','#066583')[i%4])
        d=ImageDraw.Draw(tile)
        d.rectangle((7,6,1016,121),outline='#f2cc78',width=3)
        for j in range(3):
            for side in (0,1):
                d.line([(28+side*870+x,44+j*17+6*math.sin(x*.097)) for x in range(95)],'#f8d58b' if j==0 else '#b4efef',5)
        for size in range(94,40,-2):
            font=ImageFont.truetype('segoeuib.ttf',size)
            if d.textlength(title,font=font)<750:break
        bounds=d.textbbox((0,0),title,font=font)
        d.text((512-(bounds[0]+bounds[2])/2,63-(bounds[1]+bounds[3])/2),title,font=font,fill='white')
        atlas.paste(tile,(i%4*1024,i//4*128))
    atlas.save('textures/'+NAME+'.color.png')
    path=Path('server/ps_assets/materials.json')
    book=json.loads(path.read_bytes())
    m=copy.deepcopy(book['bne_tm_homes'])
    m.update(name=NAME,mapTo=NAME,persistentId=str(uuid.uuid5(uuid.NAMESPACE_URL,NAME)))
    stage=m['Stages'][0]
    stage.update(baseColorMap=stage['baseColorMap'].replace('bne_tm_homes',NAME),roughnessFactor=.42)
    book[NAME]=m
    path.write_bytes((json.dumps(book,indent=2,ensure_ascii=False)+'\n').encode())

if __name__=='__main__':build()
