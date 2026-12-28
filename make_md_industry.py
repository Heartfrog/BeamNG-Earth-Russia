"""Moldovan factory finishes and product pictograms."""
from pathlib import Path
from PIL import Image,ImageDraw
import json,uuid,math
import numpy as np
name='bne_md_industry'
atlas=Image.open('textures/bne_az_industry.color.png').convert('RGB')
assert atlas.size==(2048,2048)
rng=np.random.default_rng(116)
def save(i):
    a=im.resize((500,500),Image.Resampling.LANCZOS)
    atlas.paste(Image.fromarray(np.pad(np.asarray(a),((6,6),(6,6),(0,0)),mode='edge')),(i%4*512,i//4*512))
cream='#ffedc4';gold='#ffc959'
for i,bg in [(9,'#672444'),(10,'#18675a'),(14,'#175575'),(15,'#184960')]:
    im=Image.new('RGB',(800,800),bg)
    d=ImageDraw.Draw(im)
    d.rectangle((21,21,779,779),outline=cream,width=16)
    if i==9:
        for j in range(4):
            for l in range(4-j):
                x=400+(l-(3-j)*.5)*141;y=310+118*j
                d.ellipse((x-68,y-68,x+68,y+68),gold if j%2 else cream)
        d.line((395,263,421,140,482,88),cream,21)
        for s in (-1,1):d.polygon([(408,232),(400+s*114,88),(400+s*281,104),(400+s*187,225)],'#a7be55')
    if i==10:
        d.line((400,337,418,185,482,84),cream,23)
        d.polygon([(409,233),(290,94),(146,112),(236,209)],gold)
        for x in (307,493):d.ellipse((x-186,243,x+186,681),'#ee5536',outline=cream,width=13)
        d.ellipse((270,255,530,656),'#ee5536')
        d.arc((176,298,449,600),165,257,cream,20)
    if i==14:
        for x,y in [(248,438),(552,438),(400,202)]:
            d.polygon([(x-143,y),(x,y-85),(x+143,y),(x+143,y+150),(x,y+236),(x-143,y+150)],cream)
            d.line((x-143,y,x,y+84,x+143,y),bg,14)
            d.line((x,y+84,x,y+236),bg,14)
    if i==15:
        d.ellipse((323,76,477,230),outline=cream,width=32)
        d.line((400,220,400,652),cream,41);d.line((199,291,601,291),cream,35)
        d.arc((127,75,673,680),0,180,cream,39)
        for s in (-1,1):d.polygon([(400+s*270,314),(400+s*178,448),(400+s*341,427)],cream)
    save(i)
# Pale sawn stone and weathered Flemish bond.
for i in (12,13):
    im=Image.new('RGB',(800,800),'#b5aca0')
    d=ImageDraw.Draw(im)
    for j in range(16):
        for n in range(-1,9):
            x=n*100+50*(j%2)
            col=np.array((235,223,194) if i==12 else (172,96,66))+rng.integers(-19,14)
            d.rectangle((x,j*50,x+95,j*50+45),tuple(col.tolist()))
    im=Image.fromarray(np.clip(np.asarray(im)+rng.normal(0,6,(800,800,1)),0,255).astype('uint8'))
    save(i)
atlas.save('textures/'+name+'.color.png')
p=Path('server/ps_assets/materials.json')
m=json.loads(p.read_bytes())
m[name]=json.loads(json.dumps(m['bne_az_industry']).replace('bne_az_industry',name))
m[name]['persistentId']=str(uuid.uuid5(uuid.NAMESPACE_URL,'beamng-earth/'+name))
p.write_bytes((json.dumps(m,ensure_ascii=False,indent=2)+'\n').encode())
