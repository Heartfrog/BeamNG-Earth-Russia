from check_geroads import b,Job
import uzhighart as art, uzhighways as kg
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import numpy as np
from functools import lru_cache
W,H=438,304
sheet=Image.new('RGB',(W*3,H*4+90+233),'#e8e9e5')
draw=ImageDraw.Draw(sheet)
draw.text((28,22),'OʻZBEKISTON     /     A373 and A380',font=ImageFont.truetype('segoeuib.ttf',36),fill='#213342')
@lru_cache(None)
def tex(name):
 path=Path('textures')/(name+'.color.png')
 if not path.exists():return np.full((1,1,3),125)
 return np.asarray(Image.open(path).convert('RGB'))
count=0
def show(mesh,title):
 global count
 p,u,t,m,n,c=mesh[:6]
 p=p.copy()
 p[:,2]=np.maximum(p[:,2],0)
 f=np.array([.43,-.86,.28]);f/=np.linalg.norm(f)
 a=np.array([-f[1],f[0],0]);a/=np.linalg.norm(a)
 q=p@np.array([a,-np.cross(f,a),f]).T
 scale=min((W-48)/np.ptp(q[:,0]),(H-76)/np.ptp(q[:,1]))
 q[:,:2]=(q[:,:2]-(q.max(0)[:2]+q.min(0)[:2])/2)*scale+[W/2,(H-50)/2]
 z=np.full((H,W),-np.inf)
 canvas=np.full((H,W,3),[245,245,241],np.uint8)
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
 ox=count%3*W;oy=90+count//3*H
 sheet.paste(Image.fromarray(canvas),(ox,oy))
 draw.text((ox+22,oy+H-43),title,font=ImageFont.truetype('segoeuib.ttf',21),fill='#233c4d')
 count+=1
def obj(k,x=0,y=0,w=None,h=0,seed=0,u=(1.,0.)):
 return Job(k,np.array([x,y],float),np.array(u),0.,w or art.SIZE[k][0],height=h,seed=seed)
def panel(title,*jobs):
 show(art.mesh(b,jobs,np.zeros(2)),title)
panel('Qamchiq tunnel',obj('portal',w=10,h=6.8))
panel('Pass elevation',obj('pass'))
panel('Avalanche gallery',*[obj('gallery',x=i*5,h=6) for i in range(3)])
panel('Rockfall fencing',*[obj('net',x=i*5,h=2.6) for i in range(2)])
panel('Retaining wall',*[obj('wall',x=i*5,h=3.4) for i in range(2)])
panel('Bend markers',obj('bend'),obj('barrier',x=5))
panel('Snow poles',obj('snow'),obj('post',x=2))
panel('Freight parking',obj('parking'))
panel('Parked lorry',obj('lorry'))
panel('Roadside fuel',obj('fuel'))
panel('Highway café',obj('cafe',seed=1))
panel('Tea house',obj('cafe'))
# Surface swatches from the packaged road materials, shown without markings.
base=H*4+90
draw.text((24,base+14),'Road surfaces',font=ImageFont.truetype('segoeuib.ttf',24),fill='#213342')
for i,(material,label) in enumerate([('new','Tashkent'),('concrete','Concrete'),('weathered','Weathered'),
                                    ('repaired','Repairs'),('setts','Old town'),('poor','Broken asphalt'),
                                    ('gravel','Gravel'),('earth','Earth')]):
    tile=Image.open('textures/bne_wear_var_rs_'+material+'.color.png').convert('RGB')
    x=i*161+20
    w,h=tile.size
    tile=tile.crop((0,(h-w)//2,w,(h+w)//2)).resize((152,137),Image.Resampling.LANCZOS)
    sheet.paste(tile,(x,base+55))
    draw.text((x,base+196),label,font=ImageFont.truetype('segoeuib.ttf',17),fill='#213342')
sheet.save('docs/uz-highways.jpg',quality=95,subsampling=0)
