"""Render a terrain palette and vegetation layout study from the offline test cells."""
import check_tjland as q
from check_tjland import t,v,s,geodesy,sg,sughdart,np,NS,cell
from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
W,H=760,425
paper='#f4f2ea'
ink='#213729'
sheet=Image.new('RGB',(W*2+104,H*2+374),paper)
draw=ImageDraw.Draw(sheet)
def label(x,y,title,size,color=ink,face='segoeuib.ttf'):
    draw.text((x,y),title,fill=color,font=ImageFont.truetype(face,size))
label(42,23,'TAJIKISTAN    /    REGIONAL SCENERY                                         LANDSCAPE STUDIES     •     80',19,'#60744d')
label(40,49,'From the Pamir plateau to the valley farms',45)
def panel(image,n,title,body):
    x=42+(n%2)*(W+20)
    y=132+(n//2)*(H+87)
    sheet.paste(image,(x,y))
    label(x,y+6+H,title,25)
    label(x,y+40+H,body,19,'#455145','segoeui.ttf')

def terrain(pt,h):
    a,b=pt
    lat,lon=np.mgrid[a+.004:a-.004:425j,b-.009:b+.009:760j]
    frame=geodesy.EnuFrame(a,b)
    noise=t.patches(lat,lon)
    base=np.full_like(lat,s.DRYGRASS,'B')
    out=t.paint(base,dict(lat=lat,lon=lon,u=frame.geodetic_to_enu(lat,lon,h)[2]),frame)
    palette={s.GRASS:[104,139,72],s.DRYGRASS:[181,158,110],s.DUSTY:[199,170,142],s.ROCK:[133,117,107]}
    rgb=np.zeros((H,W,3))
    for k,c in palette.items():rgb[out==k]=c
    dy,dx=np.gradient(noise)
    shade=1+.9*dx-1.7*dy+np.random.default_rng(21).normal(0,.036,noise.shape)
    return Image.fromarray(np.clip(rgb*shade[:,:,None],0,255).astype('B'))

panel(terrain(q.EAST,3650),0,'01    Murghab   /   3,650 m','Exposed rock, dust and isolated dry grass on the high plateau.')
panel(terrain((37.49,71.6),2100),1,'02    Khorog   /   2,100 m','Green bands follow mapped river channels through the dry valley.')

def layout():
    cd=cell(q.VALLEY,'crop')
    chm=cd.layers['canopy']
    cd.layers['land_use'].attrs['class']=np.array(['orchard'])
    blank=np.zeros((256,256),bool)
    road=blank.copy()
    road[121:137]=True
    seg=[(np.array([[5.,129.,251.,129.]]),np.array([8.]))]
    line=t.groves(cd.bounds,chm,road,q.cover('crop'),(),lambda y,x:np.full(len(y),425),seg,blank)
    orchard=v.orchard_items(cd.layers['land_use'],chm,v._dilate(road,23),cd.bounds)
    t.fruit(orchard)
    img=Image.new('RGB',(W,H),'#b9a36a')
    d=ImageDraw.Draw(img)
    d.rectangle((0,0,W,218),'#a4a45f')
    for j in range(220,435,13):
        d.line((0,j,W,j),'#a18e5b',3)
    d.rectangle((0,175,W,238),'#d3bf94')
    d.rectangle((0,183,W,230),'#6a6861')
    for j in range(0,W,60):d.line((j,206,j+30,206),'#d4cfba',2)
    items=[]
    for group in [orchard,line]:
        r,c=t.pixels(chm,*v._to3857(group.lon,group.lat))
        for row,col,h,g in zip(r,c,group.height,group.group):
            items.append((207+(row-129)*2.65,(col-128)*3.45+380,h,g))
    for y,x,h,g in sorted(items):
        pop=g==v.G_POPLAR
        high=h*4.9
        R=9 if pop else h*2.2
        d.ellipse((x-R*.5,y-2,x+high*.57,y+R*.65),'#7e794b')
        d.line((x,y,x,y-high*.72),'#584d32',3)
        top=y-high
        d.ellipse((x-R,top,x+R,y-high*.18),'#365237')
        d.ellipse((x-R,top,x+R*.47,y-high*.38),'#588148' if pop else '#648441')
        d.ellipse((x-R*.7,top,x,top+high*.42),'#88a555')
    return img
panel(layout(),2,'03    Lowland roadside   /   planting plan','A line of tall poplars beside rows of lower fruit trees.')

from functools import lru_cache
@lru_cache(None)
def tex(name):
 path=Path('textures')/(name+'.color.png')
 if not path.exists():return np.full((1,1,3),125)
 return np.asarray(Image.open(path).convert('RGB'))
def show(mesh):
 p,u,t,m,n,c=mesh[:6]
 p=p.copy()
 p[:,2]=np.maximum(p[:,2],0)
 f=np.array([.51,-.86,.65]);f/=np.linalg.norm(f)
 a=np.array([-f[1],f[0],0]);a/=np.linalg.norm(a)
 q=p@np.array([a,-np.cross(f,a),f]).T
 scale=min((W-48)/np.ptp(q[:,0]),(H-76)/np.ptp(q[:,1]))
 q[:,:2]=(q[:,:2]-(q.max(0)[:2]+q.min(0)[:2])/2)*scale+[W/2,(H-50)/2]
 z=np.full((H,W),-np.inf)
 canvas=np.full((H,W,3),[164,135,92],np.uint8)
 for ids,mid in zip(t,m):
  A,B,C=q[ids]
  v,w=B-A,C-A
  det=v[0]*w[1]-v[1]*w[0]
  if det>=-.01:continue
  x0,y0=np.floor(q[ids,:2].min(0)).astype(int)
  x1,y1=np.ceil(q[ids,:2].max(0)).astype(int)
  Y,X=np.mgrid[y0:y1+1,x0:x1+1]
  j=((X-A[0])*w[1]-(Y-A[1])*w[0])/det
  k=((Y-A[1])*v[0]-(X-A[0])*v[1])/det
  D=A[2]+j*v[2]+k*w[2]
  mask=(j>=-1e-6)&(k>=-1e-6)&(j+k<=1.000001)&(D>z[Y,X])
  if not mask.any():continue
  x,y=X[mask],Y[mask];z[y,x]=D[mask]
  uv=u[ids[0]]+j[mask,None]*(u[ids[1]]-u[ids[0]])+k[mask,None]*(u[ids[2]]-u[ids[0]])
  img=tex(n[mid]);h,w=img.shape[:2]
  norm=np.cross(p[ids[1]]-p[ids[0]],p[ids[2]]-p[ids[0]])
  light=.69+.38*max(0,norm@[-.45,-.72,.6]/max(np.linalg.norm(norm),1e-8))
  canvas[y,x]=np.clip(img[((1-uv[:,1])*h).astype(int)%h,(uv[:,0]*w).astype(int)%w]*light*c[ids[0],:3]/255,0,255)
 return Image.fromarray(canvas)

jobs=q.farm()[1]
jobs=[j for j in jobs if j.c[0]<18 and j.c[1]<23]
m=sughdart.mesh(sg.b,jobs,np.zeros(2))
panel(show(m),3,'04    Cotton   /   near mesh','Leaf clusters and pale cotton bolls share a non-colliding field mesh.')
label(42,1170,'Offline samples   /   Synthetic heights and land cover, illustrative terrain and tree colors   /   Waterways © OpenStreetMap contributors',17,'#516050','segoeui.ttf')
sheet.save('docs/tj-landscape.jpg',quality=94,subsampling=0)
