"""Procedural masonry, arabesques and pointed arch tiles, 4 x 4 at 512 px."""
from pathlib import Path
from PIL import Image,ImageDraw
import json,uuid,random,math,copy
NAME='bne_az_culture'
def build():
    rng=random.Random(1382)
    atlas=Image.new('RGB',(2048,2048))
    for i in range(16):
        im=Image.new('RGB',(512,512),'#f4f1e8')
        d=ImageDraw.Draw(im)
        def star(x,y,r):
            for size,col in [(1,'#e8c581'),(.89,'#194c65'),(.62,'#5dc3b4'),(.43,'#f1e4c6'),(.31,'#195974')]:
                d.polygon([(x+r*size*(.63 if j%2 else 1)*math.cos(j*math.pi/8),
                            y+r*size*(.63 if j%2 else 1)*math.sin(j*math.pi/8)) for j in range(16)],fill=col)
        if i in (0,1,2,3,14):
            w,h={0:(128,64),1:(64,32),2:(64,16),3:(32,32),14:(32,64)}[i]
            d.rectangle((0,0,512,512),'#ab9e8e' if i!=3 else '#71878b')
            for y in range(0,512,h):
                for x in range(-w//2 if y//h%2 and i!=3 else 0,512,w):
                    v=rng.randrange(199 if i in (1,2) else 222,254)
                    d.rectangle((x+1,y+1,x+w-1,y+h-1),(v,v-3,v-8))
                    if i in (3,14):d.line((x+2,y+2,x+w-2,y+2),fill='white',width=2)
        if i in (6,8,9,10):
            d.rectangle((0,0,512,512),['#135265','#1f5062','#27504a','#543428'][(6,8,9,10).index(i)])
            for y in range(0,513,128 if i==6 else 512):
                for x in range(0,513,128):
                    star(x,y,64 if i==6 else 106)
            if i!=6:
                for y in (24,42,470,488):d.line((0,y,511,y),fill='#ead09a',width=7)
                for x in range(64,512,128):star(x,256,118)
        if i in (4,5,11,12,13,15):
            d.rectangle((0,0,511,511),'#d3b991' if i!=11 else '#ba7850')
            def arch(m,color):
                y=184
                pts=[(m,512),(m,y)]+[(256+q*(256-m),y-(y-m)*(1-abs(q))**.62) for q in [j/64 for j in range(-64,65)]]+[(512-m,512)]
                d.polygon(pts,color)
            for m,col in [(13,'#85664a'),(22,'#fff2c2'),(39,'#af8051'),(48,'#f5dba3'),(59,'#34271f')]:arch(m,col)
            if i==4:
                for x in range(75,441,36):
                    for y in range(92,497,24):
                        if y>=184-110*(1-abs(x-256)/195)**.62:
                            d.polygon([(x-15,y),(x,y-10),(x+15,y),(x,y+10)],fill=rng.choice(('#588294','#98c6c3','#b49159','#779196')))
            if i in (5,15):
                for x in (68,260):
                    d.rectangle((x,192,x+184,509),'#693921',outline='#d49550',width=6)
                    for y in (264,415):star(x+92,y,70)
                for x in (234,278):d.ellipse((x-10,343,x+10,363),fill='#e1b87c')
            if i==11:
                arch(65,'#366063')
                for y in range(160,500,79):
                    for x in range(100,500,78):star(x,y,38)
            if i in (12,13):
                arch(67,'#45332b')
                if i==13:d.rectangle((118,238,394,509),'#71442c',outline='#a37c57',width=8)
        atlas.paste(im,((i%4)*512,(i//4)*512))
    atlas.save('textures/'+NAME+'.color.png')
    path=Path('server/ps_assets/materials.json')
    data=json.loads(path.read_bytes())
    mat=copy.deepcopy(data['bne_az_baku'])
    mat.update(name=NAME,mapTo=NAME,persistentId=str(uuid.uuid5(uuid.NAMESPACE_URL,NAME)))
    mat['Stages'][0]['baseColorMap']=mat['Stages'][0]['baseColorMap'].replace('bne_az_baku',NAME)
    data[NAME]=mat
    path.write_bytes((json.dumps(data,indent=2,ensure_ascii=False)+'\n').encode())
if __name__=='__main__':build()
