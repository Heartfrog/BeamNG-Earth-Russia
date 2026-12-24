"""Neighbourhood decisions made once before the walk is draped in either renderer."""
from dataclasses import dataclass
import math
import numpy as np
from rudetail import roll

@dataclass(frozen=True)
class Country:
    paving: tuple
    lawn: int
    rail: int
    avenue: int
    furniture: int
    lamp: int

PROFILES={
    'RU':Country(('stone','slabs','stone','pavers_mixed'),92,30,67,35,0),
    'GE':Country(('stone','pavers','slabs','pavers_mixed'),74,23,45,42,0),
    'UA':Country(('pavers','stone','slabs','pavers_mixed'),94,26,72,34,0),
    'BY':Country(('slabs','pavers','slabs','stone'),95,23,74,31,1),
}

def region(frame,box):
    import russian,heritage,belarus,ukraine,georgia
    x,y,X,Y=box
    lat,lon,_=frame.enu_to_geodetic((x+X)/2,(y+Y)/2,0.)
    cc=russian.country(float(lat),float(lon))
    if cc not in PROFILES or not russian.interior(frame,box):return None
    # Only a hint. Close frontage and setback both take precedence over distance.
    centres={'GE':georgia.CENTRES,'RU':heritage.CENTRES,'BY':belarus.CENTRES,'UA':ukraine.CENTRES}.get(cc,())
    return PROFILES[cc],centres+tuple((a,b,r*.09) for a,b,r in russian.HUBS)

def segments(rings):
    parts=[np.asarray(r)[:,:2] for r in rings if len(r)>=3]
    if not parts:return None
    a=np.vstack(parts)
    b=np.vstack([np.roll(p,-1,axis=0) for p in parts])
    return a,b-a,np.minimum(a,b),np.maximum(a,b)

def setback(edges,p,n):
    """First wall hit on perpendicular rays, including angled and concave buildings."""
    if edges is None:return np.full(len(p),np.inf)
    a,v,low,high=edges
    bounds=np.vstack((p,p+40*n))
    take=((high>=bounds.min(0))&(low<=bounds.max(0))).all(1)
    delta=a[take]-p[:,None,:]
    v=v[take]
    def cross(u,w):return u[...,0]*w[...,1]-u[...,1]*w[...,0]
    det=cross(n[:,None,:],v)
    with np.errstate(divide='ignore',invalid='ignore'):
        t=cross(delta,v)/det
        u=cross(delta,n[:,None,:])/det
    return np.min(np.where((abs(det)>1e-8)&(t>0)&(t<=40)&(u>=0)&(u<=1),t,np.inf),axis=1,initial=np.inf)

class District:
    def __init__(self,frame,box,config,rings,items,props,lines):
        self.frame,self.box=frame,box
        self.profile,self.centres=config
        self.walls=segments(rings)
        self.blocks=segments([s.ring+np.asarray(box[:2]) for s,*_ in items or ()
            if s.cls in ('apartments','residential','mixed_use') and (s.floors or 0)>=3])
        self.props=np.array([r[1:3] for r in props if len(r)>=3 and
            isinstance(r[1],(float,int,np.number))],float).reshape(-1,2)
        self.paths=[(np.asarray(q)[:,:2],r) for q,r,cls,*_ in lines
                    if cls in ('footway','path','pedestrian') and len(q)>1]
        self.taken=[]

    def classify(self,w,curb,out,width):
        p=curb[:,:2]
        arc=np.r_[0.,np.linalg.norm(np.diff(p,axis=0),axis=1).cumsum()]
        if arc[-1]<6:return
        samples=np.linspace(.1,.9,7)*arc[-1]
        def at(q):return np.column_stack([np.interp(samples,arc,c) for c in q.T])
        pos,n=at(p),at(out)
        n/=np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-6)
        dist=setback(self.walls,pos,n)
        apt=setback(self.blocks,pos,n)
        lat,lon,_=self.frame.enu_to_geodetic(*pos[3],0.)
        scale=math.cos(math.radians(lat))
        core=any(math.hypot(lat-a,(lon-b)*scale)*111<r for a,b,r in self.centres)
        close=np.count_nonzero(dist<=width+5)
        blocks=np.count_nonzero((apt>width+4)&(apt<=dist+.5)&np.isfinite(apt))
        if close>=4 or (core and close>=2 and blocks<3):
            mode='historic' if core else 'frontage'
        elif blocks>=2:
            mode='residential'
        elif core and np.count_nonzero(dist<18)>=3:
            mode='avenue'
        else:return
        w['district']=mode
        prof=self.profile
        if mode in ('historic','frontage'):
            w['district_paving']=prof.paving[roll(w['fid'],'stone')%len(prof.paving)] if core else 'slabs'
            w['district_rates']=(0,0,100)
        elif mode=='avenue':
            w['district_rates']=(42,14,44)
            w['district_paving']='slabs'
        else:
            w['district_rates']=(prof.lawn,prof.rail,prof.avenue)
        # Never turn an inferred pedestrian link into an additional drivable cut.
        if self.paths:
            import roads
            w['path_cuts']=roads.walk_drives(w['pts'],self.paths,curb)
        return arc

    def furnish(self,w,curb,out,width,arc):
        import furniture
        if width<2.35 or w.get('marks') or w.get('ru_extra') is not None:return
        key=w['fid'],w['side']
        central=w['district'] in ('historic','frontage')
        step=self.profile.furniture if central else 48
        gaps=[*w.get('ramps',()),*w.get('ru_cuts',())]
        for j,s in enumerate(np.arange(8+roll(key,'start')%13,arc[-1]-7,step)):
            if any(a-4<s<b+4 for a,b in gaps):continue
            if not central and roll((key,j),'seat')>=62:continue
            i=np.searchsorted(arc,s)-1
            normal=out[i]/max(np.linalg.norm(out[i]),1e-8)
            xy=np.array([np.interp(s,arc,c) for c in curb[:,:2].T])+.58*normal
            if not furniture._owns(self.box,*xy):continue
            if np.any(((self.props-xy)**2).sum(1)<3.6**2):continue
            if any(np.linalg.norm(xy-q)<7 for q in self.taken):continue
            if np.min(setback(self.walls,xy[None,:],normal[None,:]))<1.6:continue
            lamp=central and (j+roll(key,'lamp'))%2==0
            w.setdefault('district_seats',[]).append((float(s),self.profile.lamp if lamp else 2))
            self.taken.append(xy)
            if not central:w['ru_cuts'].append((float(s-2),float(s+2)))
