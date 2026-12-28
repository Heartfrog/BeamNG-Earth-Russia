"""Caspian coast. Fit buildings to supplied footprints and keep furniture on dry land."""
from functools import lru_cache
from pathlib import Path
import json,math
import numpy as np
import turkmenistan as tm
import tmseaart as art
from neighborhood import DistrictGrid

BLOCKS=DistrictGrid(40.004,52.977,8,(-2020,-1400,-760,-310,310,710,1280,1910),(-580,-180,260,710,1230))
STAYS=('hotel','resort','apart_hotel','apartments_hotel')
GENERIC=('yes','building','commercial','public',None,'')
FLATS=('apartments','residential','apartment','condominium')
PORT=('warehouse','industrial','factory','hangar','storage','storage_tank')
MOTIFS=('lagoon','sail','terrace','pearl')
# Width, depth, terrain tolerance. Only the supporting footprint of a crane needs land.
SIZES={'gantry':(17,18,1.5),'dock':(15,14,1.3),'boxes':(13,10,.86),'light':(3,3,.86),
       'shade':(6.6,4.6,.55),'cabana':(6.8,5.6,.64),'boards':(5,3,.5),
       'palm':(2,2,.55),'seat':(4,1.8,.36),'lamp':(2,1.8,.36)}

@lru_cache(None)
def data():
    raw=json.loads((Path(__file__).parent/'data/tmcoast.json').read_bytes())
    grid={}
    for i,(kind,y,x,heading) in enumerate(raw['sites']):
        grid.setdefault((int(y*100),int(x*100)),[]).append((i,kind,y,x,heading))
    return raw['hotels'],grid

def district(y,x):
    if not y or not x or not 39.926<y<40.034 or not 52.796<x<53.055:return ''
    if not tm.zone(y,x)=='Caspian':return ''
    if 39.932<y<40.001 and x<52.889:return 'awaza'
    if 39.997<y<40.009 and 53.012<x<53.051:return 'port'
    if 39.982<y<40.026 and 52.941<x<53.012:return 'city'
    return ''

def match(y,x,area):
    if area<420:return None
    best=1e8
    found=None
    for i,(_,name,Y,X,A,levels) in enumerate(data()[0]):
        d=((y-Y)*111100)**2+((x-X)*85400)**2
        if d<best and .43<A/area<2.15 and d<min(45.,.43*math.sqrt(A)+10)**2:
            found=i
            best=d
    return found

def classify(cls,at,area,y,x):
    region=district(y,x)
    if not region:return
    sub=at.get('subtype')
    if at.get('_am_faith') or sub in ('religious','education','agricultural','medical','military'):return
    if region=='port':
        if cls in ('ferry_terminal','passenger_terminal') or (cls in GENERIC and area>950 and
            math.hypot((y-40.00467)*111100,(x-53.018139)*85400)<50):return 'terminal',30
        if not 53.0236<x<53.047 or not 40.002<y<40.0075:return
        if cls in PORT+GENERIC and sub not in ('residential','commercial'):
            if area>650:return 'shed',31
            if 53.03025<x<53.0318 and 40.0045<y<40.00495 and 72<area<212:return 'silo',31
        return
    if cls in STAYS+GENERIC+FLATS and sub!='industrial':
        i=match(y,x,area)
        if i is not None or cls in STAYS and area>=370:
            return MOTIFS[i%4 if i is not None else int(x*9000)%4],i if i is not None else 29
    if cls in FLATS or (cls in GENERIC and sub=='residential'):
        if 310<=area<=8800:
            a,b=BLOCKS.block(y,x)
            return 'flats',(a+2*b+int(y*900))%4
    if region=='awaza' and cls in ('house','villa','detached','bungalow','chalet','guest_house') and 88<area<490:
        return 'villa',int(x*780)%3

def floors(cls,at,area,y,x):
    choice=classify(cls,at,area,y,x)
    if not choice:return
    kind,index=choice
    if kind in MOTIFS:
        n=data()[0][index][5] if index<29 else 0
        if index<29 and 'Ýaht' in data()[0][index][1]:return 4
        return n or (6 if area<1500 else 8+index%5)
    return dict(flats=(5,6,5,8)[index%4],villa=2,terminal=4,shed=2 if area<2000 else 3,silo=7)[kind]

def assign(s,at,area,y,x):
    if (s.min_h or s.deck or s.steeple or s.fr_house or at.get('_holes') or at.get('portal')
        or len(s.ring)>96 or not 70<area<48000 or s.height<2.6 or not s.floors
        or at.get('roof_shape') and s.roof!='flat'):return
    choice=classify(s.cls,at,area,y,x)
    if not choice:return
    kind,index=choice
    if kind=='flats' and s.floors<3:return
    if kind in MOTIFS and s.floors<2:return
    if kind=='shed' and s.height>32:return
    s.tm_sea=choice
    s.roof='flat';s.skel=s.eave=None;s.hf=s.shop=False;s.tank=None

def active(s,lo,hi):
    return bool(s.tm_sea and not s.min_h and not s.holes and not s.portal and hi-lo<=4.8)

def plan(frame,box,roads,props,park,obstacles,rings,bands,ground,sea):
    import azinfra,furniture,kzhighways
    from geroadart import Job
    x,y,X,Y=box
    lat,lon,_=frame.enu_to_geodetic(np.array([x,x,X,X]),np.array([y,Y,y,Y]),0.)
    candidates=[]
    for a in range(int(min(lat)*100),int(max(lat)*100)+1):
        for b in range(int(min(lon)*100),int(max(lon)*100)+1):
            candidates.extend(data()[1].get((a,b),()))
    if not candidates:return []
    free=azinfra.clearance(roads,rings,list(props)+[('park',*p[:2]) for p in park or ()],obstacles,bands)
    out=[]
    candidates.sort()
    # Transform each group once, then sample clearance and elevation only in the owner tile.
    yx=np.array([row[2:4] for row in candidates])
    east,north,_=frame.geodetic_to_enu(*yx.T,0.)
    for i in np.flatnonzero((east>=x-1)&(north>=y-1)&(east<=X+1)&(north<=Y+1)):
        seed,kind,la,lo,heading=candidates[i]
        c=np.array([east[i],north[i]])
        if not furniture._owns(box,*c) or not district(la,lo):continue
        t=math.radians(heading)
        u=np.array([math.cos(t),math.sin(t)])
        w,d,tol=SIZES[kind]
        if not free(c,math.hypot(w,d)/2+.26):continue
        v=np.array([u[1],-u[0]])
        footprint=np.array([c+i*w*u+j*d*v for i in (-.5,0,.5) for j in (-.5,0,.5)])
        if not tm.inside(*frame.enu_to_geodetic(*footprint.T,0.)[:2]) or not kzhighways.dry(frame,footprint,sea):continue
        z=np.asarray(ground(footprint))
        if not np.isfinite(z).all() or np.ptp(z)>tol:continue
        out.append(Job(kind,c,u,float(z.max()),w,seed=seed))
        if len(out)>=92:break
    return out

def apply(bld,frame,box,*args):
    import geroads
    jobs=plan(frame,box,*args)
    for i in range(0,len(jobs),22):bld=geroads.attach(bld,jobs[i:i+22],box,art)
    return bld
