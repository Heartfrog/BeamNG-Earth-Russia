"""Georgian roadside atlas. Rebuild after make_ge_heritage.py."""
from pathlib import Path
import sys,json,uuid
import numpy as np
from PIL import Image,ImageDraw
sys.path.insert(0,'server')
import georgia
atlas=Image.new('RGB',(2048,2048),'white')
stone=Image.open('textures/bne_ge_heritage.color.png').convert('RGB')
rng=np.random.default_rng(733)
for i in range(16):
    t=Image.new('RGB',(512,512),'white')
    d=ImageDraw.Draw(t)
    if i<4:
        x,y=np.meshgrid(np.arange(512),np.arange(512))
        coarse=np.array(Image.fromarray(rng.normal(0,1,(32,58)).astype('f')).resize(t.size,Image.Resampling.BICUBIC))
        tone=coarse*13+rng.normal(0,9,x.shape)-np.maximum(y-345,0)*.23
        base=np.array([171,163,150]) if i!=3 else np.array([131,119,103])
        a=np.broadcast_to(base,(512,512,3)).copy()
        if i in (1,2):
            a[:]=[227,224,211]
            a[((x//128+i)%2==0) & (coarse<1.74)]=[45,46,46]
        t=Image.fromarray((a+tone[:,:,None]).clip(0,255).astype('uint8'))
        d=ImageDraw.Draw(t)
        for _ in range(90):
            x,y=rng.integers(6,505,2)
            d.ellipse((x,y,x+int(rng.integers(2,9)),y+4),fill='#726a5a')
    if i in (4,5,6):
        j={4:1,5:0,6:6}[i]
        t=stone.crop((j%4*512,j//4*512,j%4*512+512,j//4*512+512))
    if i in (8,9):
        d.rectangle((6,6,505,505),'#cd202a')
        d.polygon([(53,28),(239,28),(469,256),(239,484),(53,484),(281,256)],'white')
        if i==9:t=t.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    if i in (10,11,12):
        d.rectangle((0,0,511,511),['#a45f15','#306439','#12638d'][i-10],outline='#f5db99',width=14)
        txt=['თაფლი','ხილი','მინერალური წყალი'][i-10]
        f=georgia.font(96)
        l,b,r,h=f.getbbox(txt)
        m=Image.new('L',(r-l,h-b))
        ImageDraw.Draw(m).text((-l,-b),txt,font=f,fill=255)
        w=444 if i==12 else 201
        t.paste('white',(256-w//2,103,256-w//2+w,409),m.resize((w,306),Image.Resampling.LANCZOS))
    if i==13:
        for x in range(0,512,64):d.rectangle((x,0,x+31,512),'#b53125')
    if i==14:
        d.rectangle((0,0,511,511),'#f6f1e0')
        for x,y,w,h in ((256,256,65,512),(256,256,512,65),*((x,y,w,h) for x in (113,399) for y in (113,399) for w,h in ((23,102),(102,23)))):
            d.rectangle((x-w/2,y-h/2,x+w/2,y+h/2),'#c5232c')
    atlas.paste(t,(512*(i%4),512*(i//4)))
name='bne_ge_roads'
atlas.save('textures/'+name+'.color.png')
p=Path('server/ps_assets/materials.json')
m=json.loads(p.read_bytes())
base=m['bne_ge_homes']
stage=base['Stages'][0]
m[name]=dict(base,name=name,mapTo=name,persistentId=str(uuid.uuid5(uuid.NAMESPACE_URL,name)),
             Stages=[dict(stage,baseColorMap=stage['baseColorMap'].replace(base['name'],name))])
p.write_bytes((json.dumps(m,ensure_ascii=False,indent=2)+'\n').encode())
