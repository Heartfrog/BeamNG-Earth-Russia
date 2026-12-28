"""Caspian model sheet. Use --mapped after replay to show selected OSM outlines."""
import sys
from check_tmcoast import b,tc,np,building,hotel,Job,Path,json
from preview_kgborder import render,Image,ImageFont,ImageDraw
from preview_ashgabat import evening

def item(s):return b.build([(s,0.,0.)])

def view(i,shapes):
    s=hotel(i)
    if str(i) in shapes:
        _,_,y,x,area,n=tc.data()[0][i]
        r=np.asarray(shapes[str(i)])
        s=b.plan(r,{'class':'hotel','seed_id':str(i)},lat=y,lon=x)
        e=np.roll(r,-1,axis=0)-r
        u=e[np.argmax(np.linalg.norm(e,axis=1))]
        u/=np.linalg.norm(u)
    else:u=np.array([1.,0.])
    return item(s),[u[1]+.36*u[0],-u[0]+.36*u[1],.37]

def group(rows):
    jobs=[Job(kind,np.array([x,y]),np.array([1.,0.]),0.,tc.SIZES[kind][0],seed=k)
          for kind,x,y,k in rows]
    return tc.art.mesh(b,jobs,np.zeros(2))

def sheet():
    shapes=json.loads(Path('.runtime/tmhotel_shapes.json').read_bytes()) if '--mapped' in sys.argv else {}
    w,h=520,376
    paper=Image.new('RGB',(3*w,4*h+114),'#f1f1eb')
    d=ImageDraw.Draw(paper)
    def text(x,y,title,pt,color):
        d.text((x,y),title,font=ImageFont.truetype('segoeuib.ttf',pt),fill=color)
    d.rectangle((0,0,paper.width,111),'#063849')
    text(28,10,'Türkmenbaşy    /    Awaza',45,'#fff8e7')
    text(31,74,'CASPIAN COAST     •     RESORTS, CITY AND HARBOR',18,'#a8dfdb')
    text(1266,44,'BEAMNG.EARTH    /    96',20,'#ffdc91')
    samples=[(tc.data()[0][i][1]+'   /   hotel study',*view(i,shapes)) for i in (12,13,14,15)]
    samples+=[
        ('Coastal apartments',item(building(40.003,52.958,'apartments',54,17)),[.38,-1,.34]),
        ('Passenger terminal',item(building(40.00467,53.01814,'yes',87,37)),[.45,-1,.29]),
        ('Container quay',group([('gantry',0,0,0),('boxes',-17,-15,2),('boxes',-1,-15,3)]),[1,-.53,.37]),
        ('Cargo crane and stacks',group([('dock',0,0,3),('boxes',-14,-8,1),('boxes',-14,4,0)]),[1,-.6,.39]),
        ('Port warehouse',item(building(40.00563,53.02897,'warehouse',72,34)),[.56,-1,.34]),
        ('Beach furniture',group([('cabana',-4,1,0),('shade',3.,0,0),('boards',7.5,1,0)]),[.38,-1,.34]),
        ('Promenade',group([('palm',-5,1,1),('seat',-2,0,0),('lamp',1,1,0),('palm',4,1,4),('seat',6,0,1)]),[.24,-1,.25]),
        ('Evening lighting study',*view(14,shapes))]
    for i,(label,m,axis) in enumerate(samples):
        x=i%3*w;y=114+i//3*h
        im=(evening if i==11 else render)(m,2*(w-24),2*(h-65),axis)
        paper.paste(im.resize((w-24,h-65),Image.Resampling.LANCZOS),(x+12,y+9))
        d.line((x+24,y+h-46,x+w-24,y+h-46),'#becfca',2)
        text(x+24,y+h-38,'%02d'%(i+1),19,'#a46a23')
        text(x+68,y+h-40,label,21,'#113444')
    paper.save('docs/tmcoast.jpg',quality=94,subsampling=0)

if __name__=='__main__':sheet()
