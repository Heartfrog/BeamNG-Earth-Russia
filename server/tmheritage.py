"""Turkmenistan. Indexed heritage placements plus explicit classifications on newer footprints."""
from functools import lru_cache
from pathlib import Path
import math,json
import numpy as np
import turkmenistan as tm,tmhart as art

@lru_cache(None)
def grid():
    index={}
    for row in json.loads((Path(__file__).parent/'data/tmheritage.json').read_bytes())['sites']:
        index.setdefault((int(row[1]*40),int(row[2]*40)),[]).append(row)
    return index

def assign(s,attrs,area,y,x):
    if not y or not x or not (35<y<43.1 and 51.9<x<67):return
    if attrs.get('religion') not in (None,'','muslim','islam'):return
    kind={'mosque':'mosque','mausoleum':'tomb','caravanserai':'caravan','minaret':'minaret',
          'cultural_center':'culture','cultural_centre':'culture'}.get(s.cls)
    if not kind and attrs.get('religion') in ('muslim','islam') and s.cls in ('place_of_worship','religious'):
        kind='mosque'
    if not kind or not tm.zone(y,x):return
    if area<(6 if kind=='minaret' else 320 if kind=='caravan' else 36):return
    s.tm_culture=(kind,None,0.)

def active(s,lo,hi):
    return s.tm_culture and (s.tm_culture[1] is not None or hi-lo<3.5)

def sites(items,frame,box,own,elev,plan):
    x0,y0,x1,y1=box
    orig=np.array([x0,y0])
    lat,lon,_=frame.enu_to_geodetic((x0+x1)/2,(y0+y1)/2,0.)
    dy,dx=int((y1-y0+320)/5200)+1,int((x1-x0+320)/3800)+1
    iy,ix=int(lat*40),int(lon*40)
    rows=[r for y in range(iy-dy,iy+dy+1) for x in range(ix-dx,ix+dx+1)
          for r in grid().get((y,x),())]
    if not rows:return items
    coords=np.array([r[1:3] for r in rows])
    xy=np.column_stack(frame.geodetic_to_enu(*coords.T,0.)[:2])
    extra=[]
    for row,c in zip(rows,xy):
        kind,y,x,angle,w,d,h,fid=row
        if not (x0-155<c[0]<x1+155 and y0-155<c[1]<y1+155):continue
        owns=own.owns(*c) if own is not None else x0<=c[0]<x1 and y0<=c[1]<y1
        overlay=kind in ('rampart','enclosure','memory','horse')
        if not owns and overlay:continue
        t=math.radians(angle)
        u=np.array([math.cos(t),math.sin(t)])
        v=np.array([-u[1],u[0]])
        A,B=u*w/2,v*d/2
        if kind=='rampart':
            Y,X,_=frame.enu_to_geodetic(*np.array([c-A,c+A]).T,0.)
        else:Y,X=np.array([y]),np.array([x])
        z=np.asarray(frame.geodetic_to_enu(Y,X,elev(Y,X))[2])
        rise=float(z[-1]-z[0])
        if not np.isfinite(z).all() or abs(rise)>max(3,w*.55):continue
        g=float(z.mean())
        p=c-orig
        if not overlay:
            def match(it):
                s=it[0]
                if s.cls in ('church','synagogue','temple','cathedral'):return False
                r=s.ring-p
                a,b=r@u,r@v
                return (abs(a.max()+a.min())<w and abs(b.max()+b.min())<d and
                        np.ptp(a)<w*1.45+5 and np.ptp(b)<d*1.45+5)
            items=[i for i in items if not match(i)]
        if not owns:continue
        r=np.array([p-A-B,p+A-B,p+A+B,p-A+B])
        s=plan(r,{'class':'building','height':h,'roof_shape':'flat','seed_id':f'tm_{fid}_{y}_{x}'},lat=y,lon=x)
        s.tm_culture=(kind,fid,rise)
        s.ark_group=s.tm_zone=s.tm_form=s.tm_sea=s.ps_yard=None
        s.skel=s.tank=s.hf=s.shop=s.steeple=None
        s.height=h;s.min_h=0.;s.roof='flat';s.gring=np.full(4,g)
        extra.append((s,g,g))
    return items+extra
