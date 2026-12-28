"""Original Akhal-Teke medallion and fired-brick archivolt for the regional atlas."""
from PIL import Image,ImageDraw
import json,uuid,copy
from pathlib import Path
name='bne_tm_heritage'
atlas=Image.open('textures/bne_uz_silk.color.png').convert('RGB')
im=Image.new('RGB',(512,512),'#135355')
d=ImageDraw.Draw(im)
gold='#f4c465'
for m in (12,26,48):
    d.rounded_rectangle((m,m,511-m,511-m),radius=m,outline=gold,width=5)
d.ellipse((62,62,450,450),fill='#802e29',outline=gold,width=11)
d.polygon([(106,371),(140,287),(183,225),(221,185),(188,180),(231,156),(248,107),(273,150),
 (291,105),(301,165),(335,194),(344,232),(392,277),(389,305),(365,314),(299,275),(273,261),
 (264,298),(283,362),(312,399),(206,391)],fill=gold)
d.polygon([(127,363),(159,288),(211,222),(255,189),(204,257),(172,346)],fill='#61321d')
for x,y,r in [(313,215,8),(370,286,6)]:d.ellipse((x-r,y-r,x+r,y+r),fill='#311f18')
d.line([(269,170),(289,249),(367,296)],fill='#0c6867',width=9)
d.line([(335,279),(365,253)],fill='#0c6867',width=9)
d.ellipse((276,237,300,261),fill='#9d2825',outline='white',width=3)
for y in (366,377):d.line([(168,y),(279,y-42)],fill='#0c6867',width=6)
atlas.paste(im,(0,1536))
im=atlas.crop((0,0,512,512))
d=ImageDraw.Draw(im)
for x,y,col in [(35,20,'#996139'),(56,46,'#d49452'),(79,79,'#81502e'),(107,122,'#724531')]:
    d.polygon([(x,511),(x,220),(x+23,150),(256,y),(512-x-23,150),(512-x,220),(512-x,511)],fill=col)
# Recessed brickwork and a small timber screen high in the blind arch.
for y in range(178,512,14):
    x=max(111,256-(y-122)*2)
    d.line((x,y,512-x,y),fill='#8c5838',width=2)
    for j in range(x+(y//14%2)*16,512-x,32):
        d.line((j,y,j,y+12),fill='#855638',width=2)
d.rounded_rectangle((213,236,299,340),radius=36,fill='#34211c',outline='#c38b5d',width=7)
for x in range(226,294,14):d.line((x,255,x,322),fill='#875331',width=4)
atlas.paste(im,(1024,512))
atlas.save('textures/'+name+'.color.png')
path=Path('server/ps_assets/materials.json')
book=json.loads(path.read_bytes())
m=copy.deepcopy(book['bne_uz_silk'])
m.update(name=name,mapTo=name,persistentId=str(uuid.uuid5(uuid.NAMESPACE_URL,name)))
stage=m['Stages'][0]
stage.update(baseColorMap=stage['baseColorMap'].replace('bne_uz_silk',name))
book[name]=m
path.write_bytes((json.dumps(book,indent=2,ensure_ascii=False)+'\n').encode())
