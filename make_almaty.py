"""Generate greyscale relief, ceramic tile and Kazakh shop signs."""
import json,uuid,copy,math
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont

NAME='bne_kz_south'
def build():
    atlas=Image.open('textures/bne_kz_homes.color.png').convert('RGB')
    def save(i,tile):atlas.paste(tile.resize((512,512),Image.Resampling.LANCZOS),((i%4)*512,i//4*512))
    for i,label,bg in [(0,'БАЗАР','#115364'),(1,'ЖЕМІС','#376537'),(2,'НАН','#97462f'),
                       (3,'ДҮКЕН','#224579'),(12,'АСХАНА','#994c2a'),(13,'ДӘРІХАНА','#0c6754')]:
        im=Image.new('RGB',(768,168),bg)
        d=ImageDraw.Draw(im)
        d.rounded_rectangle((10,9,757,158),14,outline='#ffe196',width=5)
        d.text((384,77),label,font=ImageFont.truetype('segoeuib.ttf',106),anchor='mm',fill='#fff6e0')
        save(i,im)
    for tile in (5,11,15):
        im=Image.new('RGB',(768,768),'#58595b' if tile!=15 else '#0d6576')
        d=ImageDraw.Draw(im)
        for x in range(0,768,192):
            for y in range(0,768,192):
                if tile==11:
                    d.polygon([(x,y),(x+192,y),(x+96,y+96)],'#fff5e0')
                    d.polygon([(x,y),(x,y+192),(x+96,y+96)],'#e4dac7')
                    d.polygon([(x,y+192),(x+192,y+192),(x+96,y+96)],'#ad9f8e')
                    d.polygon([(x+192,y),(x+192,y+192),(x+96,y+96)],'#887c70')
                    continue
                for r,color in ([(95,'#f6e9d2'),(64,'#a29686'),(48,'#374451')] if tile==5 else
                                [(98,'#e8c66f'),(86,'#114264'),(72,'#3ab9b3'),(49,'#f8df96'),(29,'#204a68')]):
                    points=[]
                    for j in range(16):
                        R=r*(1 if j%2==0 else .62)
                        points.append((x+96+R*math.cos(j*math.pi/8),y+96+R*math.sin(j*math.pi/8)))
                    d.polygon(points,color)
        save(tile,im)
    atlas.save('textures/'+NAME+'.color.png')
    path=Path('server/ps_assets/materials.json')
    data=json.loads(path.read_bytes())
    obj=copy.deepcopy(data['bne_kz_homes'])
    obj.update(name=NAME,mapTo=NAME,persistentId=str(uuid.uuid5(uuid.NAMESPACE_URL,NAME)))
    obj['Stages'][0]['baseColorMap']=obj['Stages'][0]['baseColorMap'].replace('bne_kz_homes',NAME)
    data[NAME]=obj
    path.write_bytes((json.dumps(data,indent=2,ensure_ascii=False)+'\n').encode())
if __name__=='__main__':build()
