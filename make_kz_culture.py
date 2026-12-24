"""Central Asian glazed masonry, geometric friezes and Kazakh village hall fascia."""
from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import json,uuid,copy,math
NAME='bne_kz_culture'
def build():
    atlas=Image.open('textures/bne_az_culture.color.png').convert('RGB')
    def paste(i,im):
        atlas.paste(im.resize((512,512),Image.Resampling.LANCZOS),((i%4)*512,(i//4)*512))
    for i in (8,9,10,14):
        bg=['#135685','#097b83','#263675','#cb9c6c'][i-8 if i!=14 else 3]
        im=Image.new('RGB',(768,768),bg)
        d=ImageDraw.Draw(im)
        for x in range(0,769,192):
            for y in range(0,769,192):
                for r,col in [(133,'#faf1ca'),(119,'#249caa'),(92,bg),(63,'#e7c58f'),(44,'#15366a')]:
                    d.polygon([(x+r*math.cos(j*math.pi/2),y+r*math.sin(j*math.pi/2)) for j in range(4)],col)
                if i!=14:
                    for r,col in [(75,'#faf5dc'),(60,'#0f4674'),(37,'#4fc3bd')]:
                        d.polygon([(x+r*(.62 if j%2 else 1)*math.cos(j*math.pi/8),y+r*(.62 if j%2 else 1)*math.sin(j*math.pi/8)) for j in range(16)],col)
        paste(i,im)
    im=Image.new('RGB',(1024,132),'#24485c')
    d=ImageDraw.Draw(im)
    d.text((512,60),'МӘДЕНИЕТ ҮЙІ',anchor='mm',font=ImageFont.truetype('segoeuib.ttf',104),fill='#ffebbc')
    paste(12,im)
    # A five-point star on a dark granite memorial plaque.
    im=Image.new('RGB',(512,512),'#313236')
    d=ImageDraw.Draw(im)
    d.polygon([(256+math.sin(t*math.pi/5)*(94 if t%2 else 225),252-math.cos(t*math.pi/5)*(94 if t%2 else 225)) for t in range(10)],'#dcb25e')
    paste(13,im)
    residential=Image.open('textures/bne_kz_homes.color.png').convert('RGB')
    paste(15,residential.crop((0,1024,512,1536)))
    atlas.save('textures/'+NAME+'.color.png')
    path=Path('server/ps_assets/materials.json')
    data=json.loads(path.read_bytes())
    obj=copy.deepcopy(data['bne_az_culture'])
    obj.update(name=NAME,mapTo=NAME,persistentId=str(uuid.uuid5(uuid.NAMESPACE_URL,NAME)))
    obj['Stages'][0]['baseColorMap']=obj['Stages'][0]['baseColorMap'].replace('bne_az_culture',NAME)
    data[NAME]=obj
    path.write_bytes((json.dumps(data,indent=2,ensure_ascii=False)+'\n').encode())
if __name__=='__main__':build()
