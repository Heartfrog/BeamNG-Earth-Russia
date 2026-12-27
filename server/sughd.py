"""Northern Tajikistan. OSM heritage anchors, trading streets and irrigated villages."""
from functools import lru_cache
from pathlib import Path
import math,gzip,json
import numpy as np
import azculture,tajikistan as tj,osh,sughdart as art
from armenia import GENERIC

ZONES=('Sughd','Zeravshan')
# OSM ID, latitude, longitude, local x angle from east, width, depth, estimated model top.
SITES={
 'panj':(244834947,40.279332,69.633205,-95.7,103,141,23),
 'sheikh':(288805595,40.278912,69.630659,103.8,69,80,17),
 'school':(288806206,40.279841,69.630607,14.7,42,16,13),
 'tomb':(591294642,40.279404,69.630769,106.1,22,36,22),
 'minaret':(288806175,40.278908,69.631070,14,4,4,21),
 'citadel':(1376079325,40.285736,69.616216,106,90,24,19),
 'rampart':(1376081324,40.284920,69.617133,16,138,10,12),
 'mug':(241983506,39.916213,69.007323,9.3,42,18,16),
 'kok':(519417985,39.908408,68.996207,3,40,34,21)}
SHOPS=('tea','fruit','market','shops')
TEMPLES=('mosque','madrasa','shrine')

@lru_cache(1)
def data():
    d=json.loads(gzip.decompress((Path(__file__).parent/'data/tj_sughd.bin').read_bytes()))
    d['ys']=np.array([r[0] for r in d['sites']])
    d['stop_y']=np.array([r[0] for r in d['stops']])
    d['markets']=[(fid,np.array(p)) for fid,p in d['markets']]
    d['bounds']=np.array([[*p.min(0),*p.max(0)] for _,p in d['markets']])
    return d

def inside(frame,points):
    y,x,_=frame.enu_to_geodetic(*np.asarray(points).T,0.)
    return all(tj.zone(a,b) in ZONES for a,b in zip(y,x))

def match(lat,lon):
    d=data()
    return azculture.match(lat,lon,(d['sites'],d['ys']))

def market(y,x):
    import rusigns
    a,b,c,e=data()['bounds'].T
    return any(rusigns.in_ring((x,y),data()['markets'][i][1])
               for i in np.flatnonzero((a<=x)&(b<=y)&(c>=x)&(e>=y)))

def assign(s,at,y,x,area,box):
    if (s.min_h or s.deck or s.fr_house or at.get('_piece') or at.get('_holes') or at.get('portal')
        or len(s.ring)>68 or not 15<area<40000):return
    cls=s.cls;sub=at.get('subtype');religion=str(at.get('religion') or '').lower()
    if religion not in ('','muslim','islam') or sub in ('residential','industrial','agricultural','military'):return
    tag=at.get('_sughd')
    name=str(at.get('name') or '').lower()
    generic=cls in GENERIC
    if cls in ('church','synagogue','cathedral','chapel','school','hospital','house','apartments'):return
    faith=generic or cls in ('mosque','madrasa','mausoleum','tomb','religious','place_of_worship','university')
    if faith and (cls=='madrasa' or tag=='madrasa' or 'мадраса' in name or 'медресе' in name):kind='madrasa'
    elif faith and (cls in ('mausoleum','tomb') or tag=='tomb'):kind='shrine'
    elif faith and (tag=='mosque' or cls=='mosque' or (religion and cls in azculture.PLAIN)):kind='mosque'
    else:
        if religion or sub=='religious' or s.steeple:return
        if not generic and cls not in osh.RETAIL+('cafe','restaurant','teahouse','warehouse','kiosk','tailor'):return
        if cls=='teahouse' or tag=='tea' or any(w in name for w in ('чойхона','чайхона','чайхана')):kind='tea'
        elif cls=='greengrocer' or tag=='fruit':kind='fruit'
        elif tag=='market' or cls in ('market','marketplace','bazaar') or market(y,x):kind='market' if area>=170 else 'shops'
        elif tag=='shops' or (cls in osh.RETAIL and area<1200):kind='shops'
        else:return
        if s.floors>3 or s.height<2.65 or (kind!='market' and area>1500):return
    _,_,A,B=box(s.ring)
    if B<1.8 or (kind in TEMPLES and (area<.68*4*A*B or A>4*B or A>70 or B<2.6)):return
    s.tj_north=kind
    if kind in TEMPLES or (kind=='market' and not at.get('roof_shape')):
        s.roof='flat';s.skel=None;s.hf=False;s.eave=None

def active(s,lo,hi):
    return bool(s.tj_north and not (s.holes or s.portal or s.min_h) and
                (s.tj_north in SITES or hi-lo<3.6))

def sites(items,frame,box,own,elev,plan):
    """Match the mapped footprint, including parts on a neighbouring tile."""
    x0,y0,x1,y1=box
    for key,(fid,lat,lon,angle,w,d,h) in SITES.items():
        x,y,_=frame.geodetic_to_enu(lat,lon,0.)
        if not (x0-125<x<x1+125 and y0-125<y<y1+125):continue
        c=np.array([x-x0,y-y0])
        t=math.radians(angle);u=np.array([math.cos(t),math.sin(t)]);v=np.array([-u[1],u[0]])
        def same(item):
            r=item[0].ring-c
            p,q=r@u,-r@v
            X,Y=(min(p)+max(p))/2,(min(q)+max(q))/2
            if np.ptp(p)>w*1.36+3 or np.ptp(q)>d*1.4+3:return False
            if abs(X)>w*.5 or abs(Y)>d*.5:return False
            if key=='sheikh' and -12<X<15 and Y>-8 and np.ptp(p)<40:return False
            if key=='panj' and X>37 and abs(Y)<54:return False
            return True
        ground=float(np.asarray(elev(np.array([lat]),np.array([lon]))).reshape(-1)[0])
        z=float(frame.geodetic_to_enu(lat,lon,ground)[2])
        if not np.isfinite(z):continue
        items=[i for i in items if i[0].tj_north in SITES or not same(i)]
        if not (own.owns(x,y) if own is not None else x0<=x<x1 and y0<=y<y1):continue
        A,B=u*w/2,v*d/2
        r=np.array([c-A-B,c+A-B,c+A+B,c-A+B])
        s=plan(r,{'class':'building','height':h,'roof_shape':'flat','seed_id':'sughd_'+str(fid)},lat=lat,lon=lon)
        s.tj_north=key;s.tj_zone=None;s.height=h;s.min_h=0.;s.roof='flat'
        s.gring=np.full(4,z);s.skel=s.tank=s.hf=s.shop=s.steeple=None
        items.append((s,z,z))
    return items

def approaches(items,origin):
    rows=[]
    for s,lo,hi in items:
        if s.ps_yard:
            c,u,w,offset=s.ps_yard[:4]
            rows.append([*(origin+c+u*offset),2.3])
        elif s.front in range(len(s.ring)) and (s.tj_zone in ZONES or s.tj_north in SHOPS):
            p=s.ring[s.front];edge=s.ring[(s.front+1)%len(s.ring)]-p
            L=np.linalg.norm(edge)
            if L<4:continue
            n=max(1,min(40,round(L/(4.2 if s.tj_north=='market' else 3.54))))
            if s.tj_north not in SHOPS:n=1
            for j in range(n):
                if j==n//2 or (s.tj_north!='tea' and j%3==1):
                    rows.append([*(origin+p+edge*((j+.5)/n)),1.05])
    return np.array(rows).reshape(-1,3)

def lowlands(frame,points):
    y,x,_=frame.enu_to_geodetic(*np.asarray(points).T,0.)
    return all(tj.zone(a,b) in ('Khatlon','Hisor') for a,b in zip(y,x))

def apply(bld,frame,box,*args):
    import sys,azinfra,tjland
    centre=(np.asarray(box[:2])+box[2:])*.5
    south=lowlands(frame,[centre])
    if not south and not inside(frame,[centre]):return bld,[]
    if not args[0] and south:return bld,[]
    fields=list(args[-1])
    water,trees,jobs=osh.plan(frame,box,*args[:-1],fields,region=sys.modules[__name__],fields_only=south)
    jobs=tjland.cotton(frame,jobs,fields,south)
    bld=art.attach(bld,jobs,box)
    return azinfra.attach(bld,water,box),trees

def walls(frame,box,ground,clear,guards,sea,jobs):
    """Sample mapped fortress wall paths independently of the gatehouse."""
    import furniture,euguardrails,kzhighways
    from geroadart import Job
    y,x,_=frame.enu_to_geodetic((box[0]+box[2])/2,(box[1]+box[3])/2,0.)
    if not (40.28<y<40.293 and 69.607<x<69.625):return
    for fid,path in data()['walls']:
        xy=np.array(path)
        pts=np.column_stack(frame.geodetic_to_enu(xy[:,1],xy[:,0],0.)[:2])
        for start,end in zip(pts,pts[1:]):
            L=np.linalg.norm(end-start)
            if L<2.:continue
            n=math.ceil(L/7.8);w=L/n;u=(end-start)/L
            for j in range(n):
                c=start+u*w*(j+.5)
                if not furniture._owns(box,*c):continue
                p=np.array([c-u*w/2,c,c+u*w/2])
                if not all(clear(q,1.4) and not euguardrails._near_barrier(q,guards,1.6) for q in p):continue
                if not kzhighways.dry(frame,p,sea):continue
                z=ground(p)
                if not np.isfinite(z).all() or np.ptp(z)>w*.34:continue
                jobs.append(Job('wall',c,u,float((z[0]+z[2])/2),w,float(z[2]-z[0]),seed=fid))
