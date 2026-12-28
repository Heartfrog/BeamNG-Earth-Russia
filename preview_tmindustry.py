from check_geroads import b,Job
import tmindustry as art
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import numpy as np
from functools import lru_cache
W,H=540,370
sheet=Image.new('RGB',(W*3,H*6+90),'#e8e9e5')
draw=ImageDraw.Draw(sheet)
draw.text((28,22),'TÜRKMENISTAN     /     Industry and agriculture',font=ImageFont.truetype('segoeuib.ttf',36),fill='#213342')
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
 if not title.startswith("Dam"):p[:,2]=np.maximum(p[:,2],0)
 f=np.array([.43,-.86,.68 if title.startswith(('Gas well','Irrigation','Gas collection','Farm','Pipe')) else .32]);f/=np.linalg.norm(f)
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
def panel(name,*jobs):
    m=b.Mesh()
    for kind,x,y,k,L in jobs:
        art.draw(m,b.MATERIALS,kind,np.array([x,y],float),np.array([1.,0.]),0.,k,length=L)
    p,u,t,i,c=m.arrays()
    show((p,u,t,i,b.MATERIALS,c),name)
def obj(kind,x=0,y=0,k=3,L=0):return kind,x,y,k,L

panel('Western oil fields  /  Pumpjacks',obj('pumpjack',-7,0),obj('pumpjack',7,3,2))
panel('Galkynyş  /  Gas treatment',obj('gas'),obj('rack',0,-13))
panel('Gas well  /  Flow control',obj('gaswell'),obj('gaspipe',0,4,L=14))
panel('Gas collection  /  Valve manifold',obj('header'))
panel('Compressor station',obj('compressor',k=0))
panel('Pipeline  /  Concrete supports',obj('gaspipe',L=22))
panel('Türkmenbaşy  /  Refinery',obj('plant'),obj('rack',0,-12),obj('tank',25,1),obj('flare',-19,6))
panel('Tejen  /  Fertilizer works',obj('chemical'))
panel('Petroleum storage',obj('tank',-11,0),obj('tank',11,0,4),obj('rack',0,-13))
panel('Soviet workshop',obj('factory',k=2))
panel('Cotton gin  /  Cyclone separators',obj('cotton',k=1),obj('bales',-8,-15))
panel('Textile mill  /  Glazed roof monitors',obj('textile',k=0))
panel('Farm compound  /  Livestock sheds',obj('collective',-5,12,1),obj('barn',0,-10,0))
panel('Machinery shed and silos',obj('machinery'),obj('silos',-11,18))
panel('Irrigation  /  Pump house and canal',obj('pump'),obj('widecanal',0,-8,L=22))
panel('Flare stack and pipe racks',obj('flare'),obj('rack',7,-7))
panel('Electrical substation',obj('grid'))
panel('Long-distance transmission tower',obj('pylon',L=38))
sheet.save('docs/tm-industry.jpg',quality=94)
