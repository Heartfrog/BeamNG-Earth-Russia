"""Offline kilometre plates. Coordinates and integer distances from OSM, ODbL."""
from functools import lru_cache
from pathlib import Path
import gzip,json
import numpy as np
import furniture,russian

MAT='bne_kilometres'

@lru_cache(1)
def index():
    cells={}
    for filename in ('ru_by_km.bin','ua_km.bin','az_km.bin','kz_km.bin','kg_km.bin','tj_km.bin','uz_km.bin','tm_km.bin','md_km.bin'):
        with gzip.open(Path(__file__).parent/'data'/filename,'rt',encoding='utf8') as src:
            for key,rows in json.load(src)['cells'].items():
                cells.setdefault(key,[]).extend(rows)
    return cells

def nearby(frame,box):
    x,y,X,Y=box
    la,lo,_=frame.enu_to_geodetic(np.array([x-40,x-40,X+40,X+40]),np.array([y-40,Y+40,y-40,Y+40]),0.)
    if np.ptp(lo)>180:return
    cells=index()
    for a in range(int(min(la)*10),int(max(la)*10)+1):
        for b in range(int(min(lo)*10),int(max(lo)*10)+1):
            for row in cells.get(f'{a}:{b}',()):
                if min(la)<=row[0]<=max(la) and min(lo)<=row[1]<=max(lo):yield row

def candidates(frame,box,roads,cc):
    seen=[]
    for lat,lon,number,node in nearby(frame,box):
        if (russian.borders().at(lat,lon) if cc in ("AZ","KZ","KG","TJ","UZ","TM","MD") else russian.country(lat,lon))!=cc:continue
        p=np.array(frame.geodetic_to_enu(lat,lon,0.)[:2])
        best=None
        for fid,sp,line,_ in roads:
            if len(line)<2 or sp.cls not in ('trunk','primary','motorway','secondary','tertiary'):continue
            v=np.diff(line[:,:2],axis=0)
            ll=(v*v).sum(1)
            t=np.clip(((p-line[:-1,:2])*v).sum(1)/np.maximum(ll,1e-9),0,1)
            q=line[:-1,:2]+v*t[:,None]
            dist=((p-q)**2).sum(1)
            i=int(dist.argmin())
            if ll[i]<.01 or dist[i]>(sp.width/2+8)**2:continue
            if best is None or dist[i]<best[0]:
                best=dist[i],fid,sp,q[i],v[i]/np.sqrt(ll[i])
        if best is None:continue
        _,fid,sp,q,d=best
        if (sp.cls=='tertiary' and cc!='MD') or sp.link or sp.urban or sp.kind!='paved':continue
        if sp.oneway:
            if not sp.dir:continue
            d=d*sp.dir
        else:
            side=(p-q)@np.array([d[1],-d[0]])
            if side<-.35 or (abs(side)<=.35 and tuple(d)<(0.,0.)):d=-d
        xy=q+np.array([d[1],-d[0]])*(sp.width/2+2.15)
        if cc=='TM' and (sp.cls!='motorway' or not sp.oneway):continue
        if cc in ('UZ','TM','MD'):
            # Opposite carriageways may both map a marker. Keep one per approach.
            if any(n==number and np.linalg.norm(xy-a)<45 and d@b>.8 for n,a,b in seen):continue
            seen.append((number,xy,d))
        if furniture._owns(box,*xy):yield number,xy,d,q,bool(sp.oneway),fid

def draw(mesh,mat,job):
    number,p,d,_,divided=job
    mesh.transform(p,d)
    digits=str(number)
    w=.19*len(digits)+.16
    def uv(i):
        return [((i+x)/16,y) for x,y in ((.012,.01),(.988,.01),(.988,.99),(.012,.99))]
    def panel(x,X,y,z,Z,i):
        mesh.face(mat,[(x,y,z),(X,y,z),(X,y,Z),(x,y,Z)],uv(i))
    a,b=.036,1.52
    panel(-a,a,-a,-.22,b,12)
    panel(a,-a,a,-.22,b,12)
    for x,y in ((a,-a),(-a,a)):
        mesh.face(mat,[(x,y,-.22),(x,-y,-.22),(x,-y,b),(x,y,b)],uv(12))
    for side in (1,-1):
        if side<0 and divided:
            panel(w/2,-w/2,.05,1.30,1.72,12)
            continue
        x=-w/2
        for i in [10,*map(int,digits),11]:
            X=x+(.08 if i>=10 else .19)
            panel(side*x,side*X,-side*.05,1.30,1.72,i)
            x=X
    for a,b in ((-w/2,w/2),(w/2,-w/2)):
        y=.05 if a>0 else -.05
        z=1.72 if a<0 else 1.30
        mesh.face(mat,[(a,-.05,z),(b,-.05,z),(b,.05,z),(a,.05,z)],uv(12))
        mesh.face(mat,[(a,-y,1.30),(a,y,1.30),(a,y,1.72),(a,-y,1.72)],uv(12))
