"""Turkmen farm and industrial sites. Units in metres, equipment extents are half sizes."""
from functools import lru_cache
from pathlib import Path
import sys,gzip,json,math
import numpy as np
import uzindustry as shared, azoilart as oil, turkmenistan as tm
CC='TM'
region=tm
SIZES=dict(shared.SIZES,chemical=(22,14,37),compressor=(16,10,12),header=(6,4,4),textile=(26,12,12))
WIDTH=shared.WIDTH

@lru_cache(1)
def data():
    return json.loads(gzip.decompress((Path(__file__).parent/'data/tm_industry.bin').read_bytes()))

@lru_cache(3)
def records(layer):
    rows=data()[layer]
    return rows,np.array([r[0] for r in rows])

def nearby(layer,y,x,dy,dx):
    rows,ys=records(layer)
    lo,hi=np.searchsorted(ys,[y-dy,y+dy])
    out=[r for r in rows[lo:hi] if abs(r[1]-x)<dx]
    if layer=='jobs':
        for a,b,kind,key,yaw,length in nearby('flow',y,x,dy+.0008,dx+.0011):
            n=math.ceil(length/(14 if kind=='gaspipe' else 18))
            for i in range(n):
                off=((i+.5)/n-.5)*length
                Y=a+off*math.sin(yaw)/111195
                X=b+off*math.cos(yaw)/(111195*math.cos(math.radians(a)))
                if abs(Y-y)<=dy and abs(X-x)<=dx:out.append([Y,X,kind,key,yaw,length/n])
    return out

@lru_cache(1)
def zones():
    index={}
    for kind,key,ring in data()['areas']:
        p=np.asarray(ring);x,y=p.min(0);X,Y=p.max(0)
        for i in range(int(y*100),int(Y*100)+1):
            for j in range(int(x*100),int(X*100)+1):
                index.setdefault((i,j),[]).append((kind,p))
    return index

def use(y,x):
    import rusigns
    # Smaller process plots take priority over surrounding industrial land.
    points=nearby('sites',y,x,.00007,.00009)
    site=min(points,key=lambda r:(r[0]-y)**2+(.78*(r[1]-x))**2)[2] if points else ''
    if site and site!='workshop':return site
    for name,p in zones().get((int(y*100),int(x*100)),()):
        if rusigns.in_ring((x,y),p):return name
    return site

def assign(s,at,area,box,y,x):
    if (not tm.zone(y,x) or s.tm_sea or s.tm_form or s.ark_group or s.tm_culture
        or s.min_h or s.deck or s.fr_house or s.portal or s.holes or at.get('_piece')
        or at.get('portal') or at.get('religion') or (s.floors or 0)>4 or s.height>38
        or at.get('subtype') in ('residential','mixed_use','religious','education','medical','military','commercial')):return
    works=s.cls in ('industrial','factory','warehouse','manufacture','works','workshop','hangar')
    ag=s.cls in ('barn','farm_auxiliary','stable','cowshed','agricultural')
    if not works and not ag and s.cls not in ('silo','yes','building','shed','storage_tank','pumping_station'):return
    kind=use(y,x)
    if s.cls=='silo':kind='silo'
    if ag and not kind:kind='farm'
    if works:
        tag=at.get('industrial') or at.get('product')
        kind={'cotton_gin':'cotton','cotton':'cotton','textile':'textile','textiles':'textile'}.get(tag,kind)
    if not kind or area<32:return
    _,_,A,B=box(s.ring)
    if B<2.6 or A>155 or A/B>12:return
    if kind in ('tank','silo') and A/B<1.24 and B>=3:module=kind
    elif area<.86*4*A*B:return
    elif kind=='pump' and A>=5 and B>=3:module='pump'
    elif kind=='farm' and (works or ag or area>=290) and A>9 and B>4:module='collective' if A>21 else 'barn'
    elif kind in ('cotton','textile') and A>=12 and B>=6 and s.cls!='warehouse':module=kind
    elif kind=='compressor' and A>=12 and B>=6 and works:module='compressor'
    elif kind in ('workshop','chemical','gasfield','oilfield','refinery','gas','depot','bales','compressor','cotton','textile') and A>=10 and B>=4 and (works or area>=400):
        module='barn' if s.cls=='warehouse' or kind=='bales' else 'factory'
    else:return
    s.tm_industry=module
    s.tm_zone='';s.roof='flat';s.hf=s.shop=False;s.skel=s.eave=s.tank=None

def render(m,s,lo,hi,lite,mats,tok=None):
    import buildings
    c,u,A,B=buildings.oriented_box(s.ring)
    kind=s.tm_industry
    h=max(s.height,min(SIZES[kind][2],B*2.6),5.)+hi-lo
    draw(m,mats,kind,c,u,lo,int(s.seed*1000000007),lite,tok,size=(A*.97,B*.97,h))

def draw(m,mats,kind,c,u,g,k,lite=False,tok=None,length=0,dz=0,size=None):
    if kind not in ('header','chemical','compressor','textile'):
        return shared.draw(m,mats,kind,c,u,g,k,lite,tok,length,dz,size)
    def model(a,box,tube,silo,kind,A,B,H,k,lite,solid,paint,metal):
        accent=(6,10,6,3)[k%4]
        if kind=='header':
            box(-A,A,-B,B,-.45,.15,2,1)
            for y in (-2.8,2.8):
                tube((-5,y,1.27),(5,y,1.27),.37,8,8)
                for x in (-5.,5.):tube((x,y,1.27),(x,y,0),.37,6,8)
            for x in (-3.,0.,3.):
                tube((x,-2.8,1.27),(x,2.8,1.27),.22,4,6)
                box(x-.39,x+.39,-.45,.45,.9,1.78,6)
                silo(x,0,.1,2.42,0,7,1.78)
                silo(x,0,.43,2.5,3,7,2.42)
                if not lite:
                    for y in (-1.9,1.9):box(x-.3,x+.3,y-.15,y+.15,.15,1.12,0)
        elif kind=='compressor':
            box(-15,15,-9,9,-.53,.18,2,1)
            box(-14,14,-2.8,8,.18,7.7,5,0)
            box(-14.3,14.3,-3,8.2,7.7,8.23,accent)
            for x in (-9,0,9):
                box(x-2.88,x+2.88,-2.94,-2.77,.18,5.01,accent,5)
                box(x-3.56,x+3.56,-3.04,-2.8,5.55,7.02,7,4)
                silo(x,4,1.,11.7,metal,7,8.22)
                silo(x,4,1.17,11.9,3,7,11.4)
                tube((x,-2.9,2.7),(x,-6,2.7),.44,4,8)
                tube((x,-6,2.7),(x,-6,1.32),.44,4,8)
                if not lite:
                    for d in (-2.,2.):box(x+d-.15,x+d+.15,-3.12,-3,5.5,7.1,2)
            tube((-14,-6,1.32),(14,-6,1.32),.55,6,8)
            for x in (-14,-5,5,14):box(x-.28,x+.28,-6.7,-5.3,.17,.97,8)
        elif kind=='chemical':
            # Fertilizer prilling tower, conveyor, dryer and product bins.
            box(-21,21,-13,13,-.6,.21,2,1)
            silo(-13,5,5.3,33,5,1,.21)
            for z in (3.,18.,30.):silo(-13,5,5.46,z+.73,6,7,z)
            silo(-13,5,5.77,35,8,4,33)
            silo(-13,5,5.93,36,6,7,35,3.)
            box(-16,-10,2,8,36,37,2)
            box(-4,20,1,11,.21,9,11,0)
            box(-4.3,20.3,.7,11.3,9,9.6,6)
            tube((-9,5,29),(15,5,9.3),1.14,8,4)
            for x in (-3,6,14):
                z=29-(x+9)*.82
                if z>10:tube((x,5,9.5),(x,5,z),.42,0)
            for x in (-12,-4,4,12):
                silo(x,-6,2.74,12,metal,0,.21)
                silo(x,-6,2.82,14,accent,7,12,.92)
                silo(x,-6,.62,15.25,0,7,14)
                if not lite:
                    for z in (2.,7.,11.):silo(x,-6,2.81,z+.15,5,7,z)
            tube((-13,-6,15),(14,-6,15),.46,4,6)
            tube((-13,-6,15),(-13,2,15),.46,4,6)
        else:
            # Repeated glazed monitors on a long mill hall.
            box(-25,25,-11.6,11.6,-.55,7.7,11,1)
            box(-25.3,25.3,-11.8,11.8,7.65,8,accent)
            for x in (-20,-10,0,10,20):
                box(x-3.8,x+3.8,-10,10,8,10.85,8,4)
                box(x-4,x+4,-10.15,10.15,10.8,11.2,accent,0)
            if not solid:
                for side in (-1,1):
                    y=side*11.62
                    for x in range(-22,23,4):
                        box(x-1.72,x+1.72,y-.11,y+.11,2.55,6.4,7,4)
                        if not lite:box(x-1.75,x+1.75,y-.15,y+.15,4.5,4.66,2)
                for x in (-24.96,24.96):
                    box(x-.16,x+.16,-3.4,3.4,.06,5.8,accent,5)
        if size:
            for i,(p,t,col) in enumerate(a.faces):
                a.faces[i]=(np.asarray(p,float)*np.divide(size,(A,B,H)),t,col)
    oil.draw(m,mats,kind,c,u,g,k,lite,tok,size=SIZES[kind],custom=model)

def apply(bld,frame,box,lines,near,rings,props,park,access,ground,bands,wells,sea,wires,turbines,*,fuel=(),items=(),profile=None):
    import azoil,tmguides,kzindustry,tjindustry
    if profile is None:
        if not tmguides.interior(frame,box):return bld
        profile=sys.modules[__name__]
    kzindustry.bundle(frame,wires,profile.CC)
    pylons,replace=tjindustry.towers(frame,box,props,profile.region)
    if pylons:
        result=azoil.attach(bld,pylons,box,[],[],profile)
        if result is not bld:
            props[:]=[p for i,p in enumerate(props) if i not in replace]
            bld=result
    limits=list(rings)
    # Protect the active forecourt even if the pumps have no building polygon.
    for station in fuel or ():
        if not isinstance(station,dict):continue
        for area in station.get('areas',()):
            c=np.array(area['pos'][:2],float)
            limits.append(np.array([c-10.,c+10.]))
    for s,_,_ in items:
        if s.ps_yard:
            for c,u,w,*_ in [s.ps_yard[:7],*s.ps_yard[7]]:
                limits.append(np.array(box[:2])+c+np.array([-w/2,w/2])[:,None]*u)
    if bld:limits.extend(np.array([[r[0],r[1]],[r[3],r[4]]]) for r in bld[1] if len(r)>=6)
    planned,_=azoil.prepare(frame,box,lines,near,limits,props,park,access,ground,bands,wells,sea,profile)
    jobs=list(kzindustry.filter_jobs(planned,props,turbines or ()))
    while jobs:
        result=azoil.attach(bld,jobs,box,wells,[],profile)
        if result is not bld:return result
        if bld and len(bld[0])>=azoil.roads.BLD_PARTS_MAX:break
        jobs=jobs[:len(jobs)//2]
    return bld
