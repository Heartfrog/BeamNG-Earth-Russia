"""Uzbek Silk Road districts. Coordinates and mapped exceptions are local to five urban cores."""
import json,math
from pathlib import Path
from functools import lru_cache
import numpy as np
import armenia,uzbekistan as uz,silkart as art

# Centre, east-west and north-south influence radii, metres.
CENTRES={'Samarkand':(39.6554,66.9776,1720,1660),'Bukhara':(39.77495,64.416,1350,1030),
         'Khiva':(41.37827,60.3599,395,495),'Shahrisabz':(39.0553,66.829,790,1070),
         'Kokand':(40.537,70.944,1510,1080)}
# OSM way, relation or node, latitude, longitude, facade axis CCW from east,
# width, depth and approximate height. The front faces the right of the axis.
SITES={
 'ulugh':(2437665,39.654645,66.974902,101,57,81,33),
 'tilla':(2437664,39.655548,66.975520,10,77,68,32),
 'sher':(2437666,39.654923,66.976516,-79,59,69,32),
 'amir':(17849587,39.64863,66.969152,-163,44,66,37),
 'bibi':(17797143,39.660695,66.980018,97,97,132,43),
 'zinda1':(920170609,39.662264,66.987663,88,8,8,13),
 'zinda2':(920170610,39.662351,66.987667,88,8,8,15),
 'zinda3':(920170611,39.662421,66.987701,86,6.6,6.6,11),
 'zinda4':(920170612,39.662486,66.987711,79,6.3,6.3,12),
 'zinda5':(920170603,39.662403,66.987821,-91,6.5,6.5,10),
 'zinda6':(560949721,39.662742,66.987814,72,9.4,9.7,14),
 'zinda7':(920170599,39.662908,66.987849,77,11,11,15),
 'zinda8':(920700662,39.663093,66.987912,73,10,10,13),
 'kalyan':(3628025870,39.775684,64.415010,7,9,9,46.5),
 'kmosque':(5335620,39.775892,64.414138,97,73,121,32),
 'mirarab':(2002353,39.776048,64.415771,-83,55,69,29),
 'zargaron':(271130447,39.776395,64.416647,9,45,45,16),
 'sarrofon':(229522623,39.772479,64.418694,30,23,23,11),
 'telpak':(18942176,39.773952,64.417288,-81,49,36,14),
 'ark':(904471943,39.777802,64.409456,-96,43,20,23),
 'kalta':(178606424,41.378350,60.357983,158,13,13,29),
 'khodja':(185036985,41.376594,60.360125,23,8,8,45),
 'north':(185036976,41.381607,60.361220,158,19,16,12),
 'south':(185036987,41.374846,60.359709,-19,30,15,13),
 'west':(185037009,41.378671,60.357166,-110,16,15,12),
 'east':(185230693,41.377173,60.362156,67,15.5,43,13),
 'oqwest':(914149801,39.060728,66.829311,-10,21,21,38),
 'oqeast':(914149802,39.060668,66.829681,-10,23,25,39),
 'khudayar':(174718684,40.538696,70.938037,102,67,84,20)}
STREET=('shop','merchant','inn')
WALL=('rampart','arkwall')
GATES=('north','south','west','east','ark')
BIZ=('shop','retail','commercial','cafe','restaurant','bakery','kiosk','store','teahouse','hotel','guest_house')
# Large building polygons representing the wall itself. Never clear the citadel interior.
OUTLINES=((41.380682,60.35951,285,175),(41.37573,60.36074,257,100),(41.379995,60.361811,280,208),
          (41.376291,60.358178,243,307),(41.378984,60.357499,71,17),(39.777789,64.410891,259,213))

@lru_cache(1)
def records():
    return json.loads((Path(__file__).parent/'data/uz_silk.json').read_bytes())

def region(y,x):
    if not y or not x or not 39.03<y<41.4 or not 60.32<x<70.98:return ''
    for key,(Y,X,w,d) in CENTRES.items():
        if abs(y-Y)>.018 or abs(x-X)>.024:continue
        if ((y-Y)*111080/d)**2+((x-X)*85500/w)**2<=1 and uz.zone(y,x):return key
    return ''

def near_city(y,x):
    # The tile centre may be outside the style district while a wall crosses its edge.
    return any(abs(y-Y)<.023 and abs(x-X)<.027 for Y,X,_,_ in CENTRES.values())

def tag(y,x):
    best=1.;kind=''
    for Y,X,v,r in records()['tags']:
        if abs(Y-y)>.00022:continue
        dist=((Y-y)*111080)**2+((X-x)*85000)**2
        if dist<r*r*best:kind,best=v,dist/(r*r)
    return kind

def assign(s,at,area,box,y,x):
    city=region(y,x)
    if not city or s.min_h or s.deck or s.fr_house or s.portal or at.get('portal') or at.get('_piece') or len(s.ring)>94:return
    cls,sub=s.cls,at.get('subtype')
    if sub in ('industrial','military','agricultural') or str(at.get('religion') or '').lower() not in ('','muslim','islam'):return
    if cls in ('school','church','cathedral','synagogue','hospital','apartments','garage','warehouse','industrial','chapel'):return
    if not 23<area<18500:return
    key=armenia.seed(s)
    home=cls in armenia.HOME_CLASSES or sub=='residential'
    generic=cls in armenia.GENERIC
    mapped=tag(y,x) if not home else ''
    if mapped:kind=mapped
    elif cls in ('madrasa','madrasah','caravanserai','mausoleum','tomb','mosque','marketplace','bazaar','market'):
        kind={'madrasah':'madrasa','caravanserai':'caravan','mausoleum':'tomb','marketplace':'market','bazaar':'market'}.get(cls,cls)
    elif sub=='religious' or s.steeple or at.get('religion'):return
    elif cls in BIZ or sub=='commercial':
        kind='inn' if cls in ('hotel','guest_house') else 'shop'
    elif home and city=='Kokand' and key%100<67:kind='merchant'
    elif generic and not home and s.floors<=2 and area<420 and key%100<{'Bukhara':53,'Khiva':44,'Kokand':34,'Samarkand':21,'Shahrisabz':16}[city]:
        kind='merchant' if city=='Kokand' or key%4==1 else 'shop'
    else:return
    if s.floors>4:return
    if kind=='market' and area<175:kind='shop'
    if kind in STREET:
        if s.floors>3 or s.height<2.68 or area>1600 or s.holes or at.get('_holes'):return
    else:
        _,_,A,B=box(s.ring)
        if B<3. or A>72 or A>B*3.6 or area<(0.31 if at.get('_holes') else .65)*4*A*B:return
        if kind in ('caravan','madrasa') and B<7:return
        if kind=='market' and B<5:return
        s.roof='flat';s.hf=s.skel=s.eave=None
    s.uz_silk=kind;s.uz_district=city

def active(s,lo,hi):
    return bool(s.uz_silk and (s.uz_silk in SITES or s.uz_silk in WALL or hi-lo<2.4))

def sites(items,frame,box,own,elev,plan):
    x0,y0,x1,y1=box
    origin=np.array([x0,y0])
    def owns(x,y):return own.owns(x,y) if own is not None else x0<=x<x1 and y0<=y<y1
    def near(p,margin):return x0-margin<p[0]<x1+margin and y0-margin<p[1]<y1+margin
    def local(y,x):return np.array(frame.geodetic_to_enu(y,x,0.)[:2])
    def add(key,c,u,w,d,h,z,rise=0.,tower=False):
        A,B=u*w/2,np.array([-u[1],u[0]])*d/2
        p=c-origin
        r=np.array([p-A-B,p+A-B,p+A+B,p-A+B])
        y,x,_=frame.enu_to_geodetic(*c,0.)
        s=plan(r,{'class':'building','height':h,'roof_shape':'flat','seed_id':'uz_'+key},lat=y,lon=x)
        s.uz_form=s.uz_zone=None;s.uz_silk=key;s.uz_district=region(y,x)
        s.uz_ramp=(rise,tower);s.height=h;s.min_h=0.;s.roof='flat'
        s.gring=np.full(4,z);s.skel=s.tank=s.hf=s.shop=s.steeple=None
        extra.append((s,z,z))
    extra=[]
    remove=[]
    for y,x,w,d in OUTLINES:
        c=local(y,x)
        if near(c,405):remove.append((c-origin,w,d))
    def old_wall(item):
        r=item[0].ring
        if not remove:return False
        mid=(r.min(0)+r.max(0))*.5
        size=max(np.ptp(r,axis=0))
        for c,w,d in remove:
            if size>.64*max(w,d) and np.linalg.norm(mid-c)<.26*max(w,d):return True
        return False
    items=[it for it in items if not old_wall(it)]
    for key,(fid,lat,lon,angle,w,d,h) in SITES.items():
        c=local(lat,lon)
        if not near(c,152):continue
        a=math.radians(angle);u=np.array([math.cos(a),math.sin(a)]);v=np.array([-u[1],u[0]])
        def same(item):
            r=item[0].ring+origin-c
            p,q=r@u,r@v
            a,b=np.ptp(p),np.ptp(q)
            if a>w*1.34+4 or b>d*1.34+4:return False
            return abs(p.min()+p.max())<w*1.02 and abs(q.min()+q.max())<d*1.02
        z=float(frame.geodetic_to_enu(lat,lon,float(np.asarray(elev(np.array([lat]),np.array([lon]))).flat[0]))[2])
        if not np.isfinite(z):continue
        items=[it for it in items if not same(it)]
        if owns(*c):add(key,c,u,w,d,h,z)
    for ark,coords in records()['walls']:
        y,x=np.array(coords).T
        pts=np.column_stack(frame.geodetic_to_enu(y,x,0.)[:2])
        if np.any(pts.max(0)<origin-30) or np.any(pts.min(0)>np.array(box[2:])+30):continue
        runs=[]
        for p,q in zip(pts,pts[1:]):
            L=np.linalg.norm(q-p)
            if L<.3:continue
            n=math.ceil(L/(24 if ark else 29))
            for j in range(n):
                c=p+(q-p)*((j+.5)/n)
                if owns(*c):runs.append((c,(q-p)/L,L/n))
        if not runs:continue
        samples=np.array([c+u*w*t for c,u,w in runs for t in (-.5,.5)])
        y,x,_=frame.enu_to_geodetic(*samples.T,0.)
        z=np.asarray(frame.geodetic_to_enu(y,x,elev(y,x))[2]).reshape(-1,2)
        for (c,u,w),(g,G) in zip(runs,z):
            if not np.isfinite(g+G) or abs(G-g)>max(3,w*.55):continue
            add('arkwall' if ark else 'rampart',c,u,w,6 if ark else 3.1,17 if ark else 9,(g+G)/2,G-g,w>=12)
    return items+extra

REGISTAN=(39.654808,66.975727)
def paving(frame,box,roads,drives,ground):
    """Fit a non-colliding tile carpet between the three separate Registan facades."""
    import azinfra,furniture
    free=azinfra.clearance(roads,[],[],drives,None)
    a=math.radians(10)
    u=np.array([math.cos(a),math.sin(a)])
    v=np.array([-u[1],u[0]])
    c=np.array(frame.geodetic_to_enu(*REGISTAN,0.)[:2])
    cells=[]
    for i in range(-6,7):
        for j in range(-6,7):
            mid=c+4*(i*u+j*v)
            if not furniture._owns(box,*mid) or not free(mid,2.86):continue
            q=[mid+2*(x*u+y*v) for x,y in [(-1,-1),(1,-1),(1,1),(-1,1)]]
            r=max(abs(i),abs(j))
            tile=11 if r==0 else 2 if r in (2,6) else 0
            cells.append((q,tile,0 if tile else (21 if (i+j)%2==0 else 29)))
    if not cells:return []
    xy=np.array([p for p,t,k in cells])
    z=np.asarray(ground(xy.reshape(-1,2))).reshape(-1,4)
    return [(np.column_stack((p,h+.037)),t,k) for (p,t,k),h in zip(cells,z)
            if np.isfinite(h).all() and np.ptp(h)<.43]

def apply(bld,frame,box,roads,drives,ground):
    import geroads
    return geroads.attach(bld,paving(frame,box,roads,drives,ground),box,art)
