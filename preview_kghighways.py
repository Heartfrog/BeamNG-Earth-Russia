from check_geroads import b,Job
import kghighart as art, kghighways as kg
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import numpy as np
from functools import lru_cache
W,H=540,370
sheet=Image.new('RGB',(W*3,H*4+90),'#e8e9e5')
draw=ImageDraw.Draw(sheet)
draw.text((28,22),'КЫРГЫЗСТАН     /     Mountain roads',font=ImageFont.truetype('segoeuib.ttf',36),fill='#213342')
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
dolon=kg.data()['passes'].index(['ДОЛОН',3038])
panel('Dolon Pass  /  3,038 m',obj('pass',seed=dolon),obj('snow',-2.4),obj('post',2.35))
panel('Livestock warning',obj('herd'),obj('snow',1.5),obj('post',-1.5))
panel('Bend markers and drainage',obj('bend'),obj('drain',0,-1.1))
panel('Precast barriers and parapets',obj('barrier',-2.5),obj('block',2.5))
panel('Retaining wall and rockfall mesh',obj('wall',-2.5,h=2.1),obj('net',2.5,h=2.1))
panel('Avalanche gallery',*[obj('gallery',i*5.,h=5.52) for i in (-1,0,1)])
panel('Mountain tunnel',obj('portal',w=10,h=6.8))
panel('Chychkan gallery entrance',obj('shed_portal',w=10,h=6.8))
panel('Roadside memorial',obj('memorial'))
panel('Mountain café',obj('cafe',seed=1))
panel('Petrol station',obj('fuel'))
panel('Viewpoint',obj('lookout'))
sheet.save('docs/kg-highways.jpg',quality=93)
