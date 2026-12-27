"""Rasterize the shipped station meshes and show the bilingual sign artwork."""
from check_estates import b, ruborder as rb
from make_kg_border import NAME
from pathlib import Path
from PIL import Image,ImageFont,ImageDraw
from functools import lru_cache
import numpy as np

@lru_cache(None)
def tex(name):
 path=Path('textures')/(name+'.color.png')
 if not path.exists():return np.full((1,1,3),125)
 return np.asarray(Image.open(path).convert('RGB'))
def render(mesh,W,H,f):
 p,u,t,m,n,c=mesh[:6]
 p=p.copy()
 p[:,2]=np.maximum(p[:,2],0)
 f=np.array(f);f/=np.linalg.norm(f)
 a=np.array([-f[1],f[0],0]);a/=np.linalg.norm(a)
 q=p@np.array([a,-np.cross(f,a),f]).T
 scale=min((W-48)/np.ptp(q[:,0]),(H-26)/np.ptp(q[:,1]))
 q[:,:2]=(q[:,:2]-(q.max(0)[:2]+q.min(0)[:2])/2)*scale+[W/2,(H-4)/2]
 z=np.full((H,W),-np.inf)
 canvas=np.full((H,W,3),[241,241,235],np.uint8)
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


def sheet():
    page=Image.new('RGB',(1600,1420),'#f1f1eb')
    d=ImageDraw.Draw(page)
    ink='#172e41'
    def label(x,y,text,size,color=ink):
        d.text((x,y),text,font=ImageFont.truetype('segoeuib.ttf',size),fill=color)
    d.rectangle((0,0,1600,106),ink)
    label(48,20,'КЫРГЫЗСТАН   /   Border crossings',45,'#fffdf5')
    label(1320,36,'SCENERY   71',25,'#ffcf60')
    for x,w,code,width,paired,view,title in (
          (30,860,'KG-TJ',8.,True,[.30,-.96,.23],'Two-way road    /    Kyzyl-Bel'),
          (935,630,'KG-CN',6.,False,[-.42,-.92,.25],'One-way approach    /    China')):
        jobs=[(np.zeros(2),np.array([1.,0.]),code,width,0.,6.8,paired)]
        page.paste(render(rb.mesh(jobs,b.Mesh,b.MATERIALS),w,455,view),(x,127))
        label(x+15,590,title,25)
    d.line((44,645,1556,645),'#aab1b1',2)
    label(48,668,'NEIGHBOUR',20)
    label(346,668,'CANOPY',20)
    label(991,668,'BORDER CONTROL',20)
    atlas=Image.open('textures/'+NAME+'.color.png')
    for i,title in enumerate(('Kazakhstan','Uzbekistan','Tajikistan','China')):
        y=716+170*i
        label(48,y+37,title,32)
        label(49,y+85,('Kazakh','Uzbek','Tajik','Chinese')[i],23,'#53697b')
        for j,x in enumerate((346,991)):
            tile=atlas.crop((1024*j,256*(1+i),1024*(1+j),256*(2+i)))
            page.paste(tile.resize((564,141),Image.Resampling.LANCZOS),(x,y))
    page.save('docs/kg-border.png')

if __name__=='__main__':sheet()
