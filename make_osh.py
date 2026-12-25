"""Southern Kyrgyz decorative brickwork, glazed patterns and market lettering."""
from pathlib import Path
import json,copy,uuid,math
from PIL import Image,ImageDraw,ImageFont
NAME='bne_kg_south'
SIGNS=('ЧАЙКАНА','БАЗАР','ДҮКӨН','НААБАЙКАНА','ЖЕМИШТЕР','ЖАШЫЛЧАЛАР','КИЙИМ','ТАТТУУЛАР')

def build():
    base=Image.open('textures/bne_kg_homes.color.png').convert('RGB')
    atlas=Image.new('RGB',(2048,2048),'white')
    def put(i,tile):atlas.paste(tile.resize((512,512),Image.Resampling.LANCZOS),(i%4*512,i//4*512))
    for i,j in [(1,1),(4,8),(5,10),(7,7)]:
        x=j%4*512;y=j//4*512
        put(i,base.crop((x,y,x+512,y+512)))
    for t in (0,2):
        tile=Image.new('RGB',(512,512),'#9d8066')
        d=ImageDraw.Draw(tile)
        for row in range(16):
            for col in range(-1,9):
                x=64*col-32*(row%2);y=row*32
                a=(row*7+col*13)%4
                shade=('#f0c78d','#e8b476','#facf97','#e5ae6f')[a]
                if t==2:
                    r=(row%8 if row%8<=4 else 8-row%8)
                    if (2*col-row%2+r)%8 in (0,1) or (2*col-row%2-r)%8 in (0,1):
                        shade=('#a95535','#a44428','#ac5833','#a54c25')[a]
                d.rectangle((x+1,y+1,x+63,y+30),fill=shade)
                d.line((x+2,y+2,x+61,y+2),fill='#ffd399',width=2)
        put(t,tile)
    for i in (3,6):
        tile=Image.new('RGB',(768,768),'#184867' if i==6 else '#6e3526')
        d=ImageDraw.Draw(tile)
        for x in range(0,769,192):
            for y in range(0,769,192):
                for radius,col in [(105,'#fae2ab'),(94,'#278888' if i==6 else '#c67842'),(68,'#122e52' if i==6 else '#7a3322'),(44,'#ffd681'),(22,'#386275')]:
                    d.polygon([(x+math.cos(n*math.pi/8)*radius*(.62 if n%2 else 1),
                                y+math.sin(n*math.pi/8)*radius*(.62 if n%2 else 1)) for n in range(16)],col)
                d.polygon([(x+96,y+42),(x+150,y+96),(x+96,y+150),(x+42,y+96)],'#ecd3a3')
                d.ellipse((x+67,y+67,x+125,y+125),fill='#318c8a' if i==6 else '#934229')
        put(i,tile)
    for i,(label,color) in enumerate(zip(SIGNS,'126456 175983 8b3326 9c5622 c54d23 41712f 404687 9e3f60'.split())):
        tile=Image.new('RGB',(800,164),'#'+color)
        d=ImageDraw.Draw(tile)
        for p in (13,20):d.rectangle((p,p-5,799-p,168-p),outline='#ffdd96',width=3)
        d.text((400,76),label,font=ImageFont.truetype('segoeuib.ttf',min(100,990//len(label))),fill='#fff5dc',anchor='mm')
        put(i+8,tile)
    atlas.save('textures/'+NAME+'.color.png')
    path=Path('server/ps_assets/materials.json')
    data=json.loads(path.read_bytes())
    obj=copy.deepcopy(data['bne_kg_city'])
    obj.update(name=NAME,mapTo=NAME,persistentId=str(uuid.uuid5(uuid.NAMESPACE_URL,NAME)))
    obj['Stages'][0]['baseColorMap']=obj['Stages'][0]['baseColorMap'].replace('bne_kg_city',NAME)
    data[NAME]=obj
    path.write_bytes((json.dumps(data,indent=2,ensure_ascii=False)+'\n').encode())

if __name__=='__main__':build()
