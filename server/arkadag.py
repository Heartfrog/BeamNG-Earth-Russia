"""Arkadag planned districts. Geometry and gates are separate from the Ashgabat profile."""
import math
from types import SimpleNamespace
import numpy as np
from neighborhood import DistrictGrid
import turkmenistan as tm
import arkart as art

# Street axes and approximate avenue dividers, in metres from the same fixed origin.
GRID=DistrictGrid(38.06,58.06,48,(-865,-592,-277,305,683,1250,1775,2180),(-1410,-870,-477,127,850))
# OSM junctions on the approach roads. Diameters leave the outer ring and approaches open.
CIRCLES=((38.0551882,58.0363247,43.),(38.0414712,58.0559364,43.))
# Centers of mapped civic sites. Overture often keeps only the building outline.
CIVIC=((38.069845,58.067502),(38.074445,58.068582),(38.073912,58.069310),
       (38.067906,58.074790),(38.063540,58.072625),(38.064897,58.078097),
       (38.068589,58.061840),(38.068052,58.062584))
PUBLIC=('government','administrative','government_office','civic','public','townhall','courthouse',
        'library','theatre','bank','office','offices','hotel','shopping_centre','mall','museum','university')
HOMES=('house','detached','semidetached_house','villa','terrace')
GENERIC=('building','yes',None,'')
FLATS=('apartments','residential','apartment','condominium')

def inside(y,x):
    if not y or not x or not 38.01<y<38.104 or not 58.01<x<58.128:return False
    u,v=GRID.local(y,x)
    return -1920<u<3460 and -1550<v<1280 and tm.zone(y,x)=='Arkadag'

def family(cls,at,area,y,x):
    if not inside(y,x):return
    sub=at.get('subtype')
    if sub in ('industrial','agricultural','religious','transportation') or at.get('_am_faith'):return
    if (cls in GENERIC and sub in (None,'','unknown','commercial','government') and area>=650 and
        any(((y-a)*111100)**2+((x-b)*87600)**2<23**2 for a,b in CIVIC)):return 'civic'
    if cls in PUBLIC or (cls in GENERIC and sub in ('government','office')):return 'civic'
    if cls not in FLATS+HOMES+GENERIC or sub not in ('residential',None,'','unknown'):return
    if cls in HOMES:return 'villa'
    if cls in FLATS:return 'estate' if area>=330 or cls=='apartments' else 'villa'
    if sub=='residential':return 'estate' if area>=480 else 'villa'
    # Only infer unlabelled residences in the repeated slab and villa rows.
    u,v=GRID.local(y,x)
    if -860<u<-588 and (v<-780 or 120<v<820) and 175<area<410:return 'villa'
    if (-565<u<675 or 1760<u<2170) and -1400<v<805 and 730<area<1560:return 'estate'

def floors(cls,at,area,y,x):
    kind=family(cls,at,area,y,x)
    if kind=='estate':return 7
    if kind=='villa':return 2
    if kind=='civic':return 4 if area<3100 else 6

def assign(s,at,area,box,y,x):
    if (s.min_h or s.deck or s.steeple or s.fr_house or at.get('_holes') or at.get('portal')
        or len(s.ring)>72 or not 85<area<35000 or s.height<3 or not s.floors
        or at.get('roof_shape') and s.roof!='flat'):return
    kind=family(s.cls,at,area,y,x)
    if not kind:return
    if kind=='villa' and s.floors>3:
        if s.cls in HOMES:return
        kind='estate'
    if kind=='estate' and s.floors<3:kind='villa'
    _,_,a,b=box(s.ring)
    if b<3 or area<.36*4*a*b:return
    if s.cls in GENERIC and at.get('subtype') in (None,'','unknown') and kind=='estate':
        if not (a>=17 and 5<b<26):return
    i,j=GRID.block(y,x)
    # Neighbours share a kit even across chunk seams. Per-building seeds remain intact.
    s.ark_group=(kind,i,j)
    s.roof='flat';s.skel=s.eave=None;s.hf=False
    s.shop=False;s.tank=None

def active(s,lo,hi):
    return bool(s.ark_group and not s.min_h and not s.holes and not s.portal and hi-lo<=3.5)

def tile(frame,box):
    y,x,_=frame.enu_to_geodetic((box[0]+box[2])/2,(box[1]+box[3])/2,0.)
    return inside(y,x)

def surface(frame,points,spec,raw,quality):
    if (spec.kind!='paved' or spec.link or spec.cls not in ('primary','secondary','tertiary','residential','unclassified')
        or (raw or '').lower() not in ('','asphalt','paved','unknown') or spec.surf not in (None,'','asphalt','paved')
        or quality not in ('','good','excellent')):return
    pts=np.asarray(points)
    lat,lon,_=frame.enu_to_geodetic(*pts[[0,len(pts)//2,-1],:2].T,0.)
    if all(inside(y,x) for y,x in zip(lat,lon)):return 'new'

def widths(feats,out,cols):
    import roads
    ll=np.asarray(feats.lonlat).reshape(-1,2)
    if not len(ll) or ll[:,0].max()<58.01 or ll[:,0].min()>58.128 or ll[:,1].max()<38.01 or ll[:,1].min()>38.104:return out
    offsets=np.asarray(feats.coord_off)[np.asarray(feats.ring_off)[np.asarray(feats.part_off,dtype=int)]]
    for i,s in enumerate(out):
        if (not s or s.cls not in ('primary','secondary','tertiary') or s.kind!='paved' or s.link
            or not s.urban or s.lanes or cols['has_w'][i] or np.isfinite(cols['osm_w'][i])
            or np.isfinite(cols['osm_lanes'][i]) or (s.oneway and not s.median)):continue
        a,b=map(int,offsets[i:i+2])
        if b-a<2 or not all(inside(y,x) for x,y in ll[a:b]):continue
        if any(k.startswith(('lane','parking','cycleway','turn','bus','width','junction')) for k in roads.lane_tags(feats,i) or ()):continue
        if s.oneway:target=min(10.5,s.median-5.)
        else:target=12.8 if s.cls!='tertiary' else 10.
        if target>s.width:out[i]=s._replace(width=min(target,s.width+2.))
    return out

def walks(frame,rows):
    import sidewalks
    for w in rows or ():
        pts=w.get('pts')
        if (pts is None or len(pts)<2 or w.get('surface') or w.get('mat') or w.get('median')
            or w.get('town_mat',1)!=1):continue
        if all(inside(*frame.enu_to_geodetic(*p[:2],0.)[:2]) for p in (pts[0],pts[-1])):
            w['brick']=False
            if sidewalks.V2:w['town_mat']=sidewalks.TOWN_PAVERS

def stops(frame,props):
    import shelters
    from geroadart import Job
    native={d.group:d for d in shelters.SHELTERS.values()}
    for i,p in enumerate(props):
        if p[0] not in native:continue
        if not inside(*frame.enu_to_geodetic(*p[1:3],0.)[:2]):continue
        d=native[p[0]]
        # Reuse the stock curb pose, footprint and height. Its front faces local -X.
        a=math.radians(p[4])
        u=np.array([math.sin(a),-math.cos(a)])
        c=np.array(p[1:3])+np.array([u[1],-u[0]])*(d.front-d.back)/2
        if np.isfinite(p[3]):
            yield i,Job('shelter',c,u,p[3]-d.lift,min(4.2,d.half*2),height=min(.78,(d.front+d.back)*.5))

def plan(frame,box,roads,walks,props,*args):
    import dushanbe,furniture
    if not tile(frame,box):return [],[],[]
    profile=SimpleNamespace(inside=inside,entrances=None,WATER=(),SQUARES=(),CIRCLES=CIRCLES,circular_clearance=True)
    # The shared planner grows existing adult trees. Keep that operation local here.
    jobs,trees=dushanbe.plan(frame,box,roads,walks,list(props),*args,profile=profile)
    keep=[j for j in jobs if j.kind in ('circle','median','lamp')]
    avoid=[(j.c,j.width*.5+1.4) for j in keep if j.kind in ('lamp','circle')]
    trees=[p for p in trees if all(np.linalg.norm(c-p[1:3])>r for c,r in avoid)]
    for p in trees:p[6]=4.1+.85*p[7]
    for i,p in enumerate(props):
        if p[0]==furniture.G_STREET_TREE and len(p)>=8 and inside(*frame.enu_to_geodetic(*p[1:3],0.)[:2]):
            props[i]=[*p[:6],min(p[6],4.6),*p[7:]]
    return keep,trees,list(stops(frame,props))

def apply(bld,frame,box,roads,walks,props,*args,placed=None):
    import geroads
    jobs,trees,seats=plan(frame,box,roads,walks,props,*args)
    taken=set()
    for i in range(0,len(seats),16):
        part=seats[i:i+16]
        new=geroads.attach(bld,[j for _,j in part],box,art)
        if new is not bld:
            taken.update(k for k,_ in part)
            if placed is not None:placed.extend(j for _,j in part)
        bld=new
    for i in range(0,len(jobs),24):bld=geroads.attach(bld,jobs[i:i+24],box,art)
    if taken:props[:]=[p for i,p in enumerate(props) if i not in taken]
    return bld,trees
