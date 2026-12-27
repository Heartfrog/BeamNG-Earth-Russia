from check_geroads import b,Job
import uzstreetart as art
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import numpy as np
from functools import lru_cache
W,H=540,370
sheet=Image.new('RGB',(W*3,H*7+90),'#e8e9e5')
draw=ImageDraw.Draw(sheet)
draw.text((28,22),'OʻZBEKISTON     /     Street furniture',font=ImageFont.truetype('segoeuib.ttf',36),fill='#213342')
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

panel('Chimyon  /  Mosaic shelter',obj('mosaic',h=1))
panel('Cotton flowers  /  Wing shelter',obj('wing',h=10))
panel('Tashkent  /  Glass shelter',obj('glass',seed=2))
panel('Choyxona  /  Tea house',obj('tea'))
panel('Nonvoyxona  /  Bakery',obj('bakery'))
panel('Doʻkon  /  Convenience kiosk',obj('kiosk'))
panel('Tarvuz  /  Watermelons',obj('melon'))
panel('Gilamlar  /  Carpet stall',obj('textile'))
panel('Bozor  /  Covered bazaar',obj('bazaar'))
panel('Metan  /  CNG station',obj('fuel',seed=2),obj('pylon',7,-2,seed=2))
panel('Benzin  /  Petrol station',obj('fuel'),obj('pylon',7,-2))
panel('Somsa  /  Takeaway',obj('somsa'))
panel('Palov  /  Plov restaurant',obj('plov'))
panel('Playground  /  Swings and slide',obj('play'))
panel('Courtyard  /  Shaded tables',obj('court'))
panel('Navroʻz  /  Spring festival',obj('ad',seed=2))
panel('Oʻrik  /  Fergana apricots',obj('ad',seed=6))
panel('Chorvoq  /  Tourism',obj('ad',seed=1))
import uzbekistan
from types import SimpleNamespace
s=SimpleNamespace(uz_zone='Fergana',ps_yard=(np.zeros(2),np.array([1.,0.]),11.,0.,0,38,None,[]))
m=b.Mesh()
uzbekistan.courtyard(m,s,0.,False,b.MATERIALS)
p,u,t,i,c=m.arrays()
show((p,u,t,i,b.MATERIALS,c),'Mahalla  /  Raised gas pipe')
panel('Ornamental railings  /  National colours',obj('rail',-2.5),obj('bunting',2.5))
panel('Silk Road  /  Mosaic shelter',obj('wing',h=11))
sheet.save('docs/uz-street.jpg',quality=94)
