"""Chișinău. Surveyed centres and bearings in degrees counterclockwise from east."""
import math
import numpy as np
import moldova,mdcityart as art

# OSM ways 78244325, 1306056243 and relation 15457843. Local x runs away
# from the axis of Dacia on BOTH sides. Each elbow has its own ground sample.
SITES={
 'east_head':(46.977211,28.8717086,47.6,30,14,70),
 'east_mid':(46.977330,28.8720643,2.3,40,13,64),
 'east_low':(46.9773486,28.8725841,2.7,40,13,50),
 'east_tail':(46.9772487,28.8729657,-43.2,31,14,38),
 'west_head':(46.976190,28.8703542,227.2,31,15,70),
 'west_mid':(46.9759339,28.8701932,272.5,40,12,64),
 'west_low':(46.9755807,28.8702194,272.7,40,12,50),
 'west_tail':(46.9753314,28.8703984,317.5,31,13,38),
 'romanita':(46.9907607,28.8374197,0,28,28,75),
 'circus':(47.0373401,28.8491752,45,56,56,26),
 'arch':(47.0247308,28.8325971,136,11,11,13),
 'cathedral':(47.0260634,28.8345275,-44.4,38,38,37),
 'bell':(47.0255775,28.8338238,-45,14,14,33),
 'presidency':(47.0284388,28.8281252,136,38.6,37,28),
 'cosmos':(47.0144671,28.8532563,225.9,40,15.8,63),
 'parliament':(47.0271452,28.8263127,135.8,134,72,32)}

def inside(y,x):
    return y is not None and x is not None and 46.95<y<47.085 and 28.75<x<28.94 and moldova.zone(y,x)=='Chișinău'

# A diagonal band along Ștefan cel Mare and the parallel streets of Centru.
# Use the footprint centroid, never the tile centre, for this local mix.
def old_town(y,x):
    return 47.009<y<47.0375 and -.020<x-28.835+(y-47.024)*1.43<.018

_SHOPS={'commercial','office','offices','retail','shop','hotel','bank','restaurant','cafe','pharmacy'}
_HOMES={'house','detached','terrace','townhouse','semidetached_house','single_family'}
_NORMAL=moldova.shared.GENERIC|moldova.shared.FLAT_CLASSES|_HOMES|_SHOPS

def frontage(s,attrs,area,k,y,x):
    n=s.floors or 0
    if (s.cls not in _NORMAL or attrs.get('subtype') not in
        (None,'','unknown','residential','mixed_use','commercial','office','retail')
        or attrs.get('_land')=='industrial' or attrs.get('religion') or attrs.get('garage')
        or attrs.get('_piece') or s.plain or s.roof not in ('flat','gabled','hipped')
        or not 1<=n<=5 or not 2.55<=s.height/n<=5.1 or not 68<=area<=5500
        or len(s.ring)>96 or sum(map(len,attrs.get('_holes') or ()))>96):return
    edges=np.linalg.norm(np.roll(s.ring,-1,axis=0)-s.ring,axis=1)
    if max(edges)<5.5 or edges.sum()*n>3600 or area*2/edges.sum()<2.1:return
    shop=s.cls in _SHOPS or attrs.get('subtype') in ('commercial','office','retail')
    mixed=s.cls in ('mixed_use','residential_commercial') or attrs.get('subtype')=='mixed_use' or s.shop
    # A limited mix of street-level shops on unlabeled boulevard blocks.
    if (s.cls in moldova.shared.GENERIC and attrs.get('subtype') in (None,'','unknown')
        and n<=3 and 245<=area<=2700 and abs(x-28.8326+(y-47.02473)*1.43)<.0024):
        mixed=mixed or k//73%100<46
    dated=s.ge_year
    if dated and dated>=1946:return
    # Keep some detached homes, panel blocks and the original merchant style.
    # Large low blocks and articulated rings are often outside the house kit.
    if not dated:
        if s.cls in _HOMES and k%100>=58:return
        if s.cls in ('apartments','apartment','multifamily') and n>=4 and k%100>=36:return
        if shop and n<=3 and 100<area<1550 and s.height>=4 and k%100>=82:return
        if not shop and not mixed and area<320 and k//37%100>=69:return
        if not shop and not mixed and 320<=area<=630 and k//37%100>=85:return
        if not shop and not mixed and n>=4 and area<=1650 and k//37%100>=64:return
    if shop or mixed:
        forms=('arcade','arcade','emporium','emporium','brick_store')
    elif n==1 or s.cls in _HOMES:
        forms=('manor','manor','rose','brick_house')
    elif n>=4:
        forms=('loggia','loggia','rose','brick_house')
    else:
        forms=('manor','rose','brick_house','loggia')
    return forms[k//101%len(forms)]

def assign(s,attrs,area,y,x):
    if not inside(y,x) or (s.min_h or s.deck or s.steeple or s.fr_house
        or attrs.get('portal') or attrs.get('_am_faith')):return
    k=moldova.shared.seed(s)
    if old_town(y,x):
        # The stock big-box rule suppresses windows on generic 1200 m²
        # low-rises. In Centru these also include whole street blocks.
        import mdindustry
        form=frontage(s,attrs,area,k,y,x)
        if form and s.cls in moldova.shared.GENERIC and mdindustry.use(y,x):form=None
        if form:
            # Replace the facade only. Keep the engine's roof and courtyard geometry.
            s.md_form=form
            return
    if (attrs.get('_holes') or len(s.ring)>52 or s.height<4
        or (attrs.get('roof_shape') and s.roof!='flat') or not 80<area<42000):return
    cls,sub,n=s.cls,attrs.get('subtype'),s.floors or 0
    if sub in ('religious','industrial','agricultural') or not 1<=n<=32:return
    core=abs(x-28.835+(y-47.024)*1.43)<.015 and 47.01<y<47.037
    if cls in ('government','public','parliament','administrative','government_office','civic','townhall','courthouse','embassy') or sub=='government':
        s.md_form='limestone' if core or k%3 else 'modernist'
    elif cls in ('theatre','theater','library','university','museum','community_centre','cinema','arts_centre','cultural_centre','college'):
        s.md_form='modernist'
    elif cls in ('mall','shopping_centre','shopping_mall','market','marketplace','supermarket','department_store') or (sub=='commercial' and n<=4 and area>1700):
        s.md_form='market' if cls in ('market','marketplace') or n<=2 and k%2 else 'mall'
    elif cls in ('commercial','office','offices','retail','shop','hotel') or sub in ('commercial','office'):
        if core and n<=3 and area<1550:s.md_form='merchant'
        elif n>=4:s.md_form='glass' if k%4 or n>=9 else 'modernist'
    elif cls in ('apartments','residential','mixed_use','residential_commercial','building','yes',None) and sub in (None,'','unknown','mixed_use','residential'):
        if n>=6 and area>=380 and k%100<56:
            s.md_form='terrace' if n>=11 and k//103%3 else 'screen'
    if s.md_form:
        s.roof='flat'
        s.skel=s.eave=None
        s.hf=False

def active(s,lo,hi):
    if s.md_form in art.OLD_TOWN:
        return not (s.min_h or s.portal or hi-lo>4)
    return s.md_form and not (s.min_h or s.holes or s.portal or s.roof!='flat' or hi-lo>4)

def sites(items,frame,box,own,elev,plan,catalog=SITES,slot="md_form"):
    x0,y0,x1,y1=box
    kept=list(items)
    added=[]
    for key,(lat,lon,angle,w,d,h) in catalog.items():
        x,y,_=frame.geodetic_to_enu(lat,lon,0.)
        if not (x0-195<x<x1+195 and y0-195<y<y1+195):continue
        c=np.array([x-x0,y-y0])
        a=math.radians(angle)
        u=np.array([math.cos(a),math.sin(a)])
        v=np.array([-u[1],u[0]])
        def overlaps(item):
            r=item[0].ring-c
            p,q=r@u,r@v
            X,Y=(p.min()+p.max())*.5,(q.min()+q.max())*.5
            if slot=="md_culture":
                # Avoid erasing a neighboring building near a long hall or abbey.
                if abs(X)>w*.44 or abs(Y)>d*.44:return False
                if np.ptp(p)>1.42*w+2 or np.ptp(q)>1.52*d+2:return False
            if slot=="dn_form":
                import dniester
                covered=dniester.covers(key,np.column_stack((p,-q)),w,d)
                if covered is not None:return covered
            if key.endswith(('_mid','_low')):
                # Combined parent polygons for stepped apartment building parts.
                if 72<np.ptp(p)<145 and np.ptp(q)<45 and abs(X)<32 and abs(Y)<14:return True
            if key=='circus' and 94<np.ptp(q)<152 and abs(X)<25 and abs(Y)<56:return True
            if abs(X)>w*.51 or abs(Y)>d*.51:return False
            if key in ('romanita','circus') and math.hypot(X,Y)>w*.54:return False
            return np.ptp(p)<1.52*w+6 and np.ptp(q)<1.52*d+6
        alt=float(np.asarray(elev(np.array([lat]),np.array([lon]))).reshape(-1)[0])
        z=float(frame.geodetic_to_enu(lat,lon,alt)[2])
        if not np.isfinite(z):continue
        kept=[item for item in kept if not overlaps(item)]
        if not (own.owns(x,y) if own is not None else x0<=x<x1 and y0<=y<y1):continue
        A,B=u*w/2,v*d/2
        r=np.array([c-A-B,c+A-B,c+A+B,c-A+B])
        s=plan(r,{'class':'building','height':h,'roof_shape':'flat','seed_id':'md_'+key},lat=lat,lon=lon)
        s.md_form=s.dn_form=None
        setattr(s,slot,key)
        s.md_zone=None;s.height=h;s.min_h=0.;s.roof='flat'
        s.gring=np.full(4,z);s.skel=s.tank=s.hf=s.shop=s.steeple=s.ps_yard=None
        added.append((s,z,z))
    return kept+added
