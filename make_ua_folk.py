"""Original 1024px atlas of tiled shelter panels, floral friezes and limestone."""
from pathlib import Path
import math,random,json,uuid
from PIL import Image,ImageDraw,ImageColor

rng=random.Random(5804)
art=Image.new('RGB',(1024,1024),'#665e50')
d=ImageDraw.Draw(art)
def shade(c):
    shift=rng.randint(-14,14)
    return tuple(max(0,min(255,v+shift)) for v in ImageColor.getrgb('#'+c))
for i,palette in enumerate(['1a5261 29938d f9e3af ed9c33 b53f29','393951 577da0 f5ebcb d04736 edb22e',
                            '343d36 6e9e65 f0dfb3 ed9936 b43c24','164d7b 3e98bb d9e6d1 e59a3b ead056']):
    colors=palette.split()
    for y in range(32):
        for x in range(64):
            u,v=x-31.5,y-15.5
            r=math.hypot(u,v)
            if i==0:
                m=abs((x+.5)%16-8)+abs(v)
                c=4 if m<5 else 3 if m<7 else 2 if m<9 else int(m/3)%2
            elif i==1:
                angle=math.atan2(v,u)
                c=3 if r<4 else 4 if r<11+3*math.cos(8*angle) else 2 if r<16 else int((abs(u)-abs(v))/4)%2
            elif i==2:
                wave=abs(v+6*math.sin(u*.27))
                c=3 if wave<2 else 2 if wave<4 else 1 if wave<8 else 0
                if (abs(u)-21)**2+v*v<22:c=4
            else:
                c=4 if (u+10)**2+(v+5)**2<59 else 1 if v<1 else [2,0,1][int((v-2*math.sin(u*.25))//3)%3]
            a,b=(i%2)*512+8*x,(i//2)*256+8*y
            d.rectangle((a,b,a+6,b+6),shade(colors[c]))
for row in range(2):
    y=576+128*row
    d.rectangle((0,y-64,1023,y+63),'#fcf4df')
    def petal(x,y,angle,l,w,color):
        pts=[]
        for i in range(20):
            t=i*math.pi/10
            u=l*(1-math.cos(t))/2;v=w*math.sin(t)*(.72+.28*math.cos(t))
            pts.append((x+u*math.cos(angle)-v*math.sin(angle),y+u*math.sin(angle)+v*math.cos(angle)))
        d.polygon(pts,color)
    d.line([(x,y+17*math.sin(x*math.pi/128)) for x in range(1024)],'#36643b',4)
    for j in range(8):
        x=64+128*j;v=1 if j%2 else -1
        for side in (-1,1):
            petal(x+side*17,y,math.atan2(v,side),53,13,'#428454')
            petal(x+side*30,y,math.atan2(-v*.46,side),35,8,'#286659')
        cy=y-v*11
        for rad,n,col in [(40,12,['#c22b1e','#1e6b94'][row]),(26,9,['#ee6431','#39a9af'][row])]:
            for t in range(n):petal(x,cy,t*math.tau/n,rad,10,col)
        d.ellipse((x-9,cy-9,x+9,cy+9),'#f7bf34')
        for dx,dy in [(53,25),(58,36),(47,37)]:
            d.ellipse((x+dx-5,y+dy*v-5,x+dx+5,y+dy*v+5),'#a12620')
for y in range(768,1024,32):
    x=-rng.randrange(65)
    while x<1024:
        w=rng.randint(48,103)
        d.rounded_rectangle((x,y,x+w-3,y+29),4,shade(rng.choice(['bbac90','cfc3ac','a69984','d5c7b1'])))
        x+=w
name='bne_ua_folk'
art.save('textures/'+name+'.color.png')
p=Path('server/ps_assets/materials.json')
mats=json.loads(p.read_bytes())
base=mats['bne_ua_street']
stage=dict(base['Stages'][0],baseColorMap=base['Stages'][0]['baseColorMap'].replace(base['name'],name))
mats[name]=dict(base,name=name,mapTo=name,persistentId=str(uuid.uuid5(uuid.NAMESPACE_URL,name)),Stages=[stage])
p.write_bytes((json.dumps(mats,ensure_ascii=False,indent=2)+'\n').encode())
