"""Rebuild the shared Georgian seaside atlas with Pillow."""
import json,random,sys,uuid
from pathlib import Path
from PIL import Image,ImageDraw
sys.path.insert(0,'server')
import georgia

rng=random.Random(212)
atlas=Image.new('RGB',(2048,2048),'white')
def pane(x,y,w,h,rail=False,lobby=False):
    base=rng.choice([95,128,147,164,192,187])
    for j in range(h):
        n=int(base*(1-.47*j/h)+12*(j<.08*h))
        d.line((x,y+j,x+w,y+j),fill=(n,n,min(255,n+5)))
    d.rectangle((x,y,x+w,y+h),outline='#34414b',width=max(2,w//40))
    if rail:
        if rng.random()<.72:
            for j in range(x+5,x+int(w*rng.uniform(.2,.78)),6):
                n=rng.randint(160,222)
                d.rectangle((j,y+7,j+5,y+int(h*.68)),fill=(n,n,n))
        d.rectangle((x,y+int(.68*h),x+w,y+h),fill='#738b97',outline='#47566a',width=3)
        d.rectangle((x,y+int(.94*h),x+w,y+h),fill='#f2efe8')
    if lobby:d.rectangle((x,y+h//4,x+w,y+h//4+7),fill='#c7bc9c')

for i in range(16):
    t=Image.new('RGB',(512,512),'white')
    d=ImageDraw.Draw(t)
    if i<=6 or i in (8,14,15):
        rows=4 if i>=14 else 1
        cols=8 if i>=14 else (6 if i==8 else 4)
        for j in range(rows):
            for l in range(cols):
                pane(l*512//cols,j*512//rows,512//cols,512//rows,4<=i<=6 or i==15,i==8)
        if i<4:
            d.rectangle((0,460,511,511),fill='#465462')
            d.line((0,506,511,506),fill='#c1cdd0',width=8)
    elif 9<=i<=11:
        d.rectangle((0,0,511,511),fill=['#124553','#263047','#733929'][i-9],outline='#eed49b',width=16)
        txt=['სასტუმრო','ზღვა','რივიერა'][i-9]
        f=georgia.font(92)
        l,b,r,h=f.getbbox(txt)
        mask=Image.new('L',(r-l,h-b))
        ImageDraw.Draw(mask).text((-l,-b),txt,font=f,fill=255)
        t.paste('#fff1c9',(42,124,470,388),mask.resize((428,264),Image.Resampling.LANCZOS))
    elif i==12:
        d.rectangle((0,0,511,511),fill='#38b9bf')
        for j in range(950):
            x,y=rng.randrange(512),rng.randrange(512)
            d.arc((x,y,x+30,y+8),0,170,fill=rng.choice(['#7fddd5','#299eae']),width=2)
    elif i==13:
        for j in range(0,512,32):
            d.rectangle((0,j,511,j+31),fill=rng.choice(['#786049','#966f51','#997b5b']))
            for x in range(-50,550,64):
                d.line([(x,j),(x+32,j+25),(x+64,j)],fill='#503e32',width=6)
    atlas.paste(t,(512*(i%4),512*(i//4)))
name='bne_ge_coast'
atlas.save('textures/'+name+'.color.png')
path=Path('server/ps_assets/materials.json')
m=json.loads(path.read_bytes())
base=m['bne_ge_homes']
stage=base['Stages'][0]
m[name]=dict(base,name=name,mapTo=name,persistentId=str(uuid.uuid5(uuid.NAMESPACE_URL,name)),
             Stages=[dict(stage,baseColorMap=stage['baseColorMap'].replace(base['name'],name))])
path.write_bytes((json.dumps(m,ensure_ascii=False,indent=2)+'\n').encode())
