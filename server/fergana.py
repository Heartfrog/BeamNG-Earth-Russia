"""Uzbek agricultural districts. All selection uses geographic coordinates or stable map IDs."""
from functools import lru_cache
from pathlib import Path
import gzip,json,sys
import numpy as np
import armenia,uzbekistan as uz,silkroad,ferganaart as art

@lru_cache(1)
def data():
    d=json.loads(gzip.decompress((Path(__file__).parent/'data/uz_rural.bin').read_bytes()))
    d['sites']=sorted(d['sites']+[p for p in d['stops'] if p[2]=='market'])
    d['ys']=np.array([p[0] for p in d['sites']])
    d['stop_y']=np.array([p[0] for p in d['stops']])
    for key,b in [('markets','bounds'),('zones','boxes')]:
        d[key]=[(k,np.array(p)) for k,p in d[key]]
        d[b]=np.array([[*p.min(0),*p.max(0)] for _,p in d[key]])
    return d

def regional(y,x):
    return uz.zone(y,x) not in ('','Tashkent') and not silkroad.region(y,x)

def inside(frame,points):
    y,x,_=frame.enu_to_geodetic(*np.asarray(points).T,0.)
    return uz.inside(y,x) and all(not silkroad.region(a,b) and uz.zone(a,b)!='Tashkent' for a,b in zip(y,x))

def nearby(y,x,r=0.,markets=False):
    d=data()
    a,b,c,e=d['bounds' if markets else 'boxes'].T
    for i in np.flatnonzero((a<=x+r)&(b<=y+r)&(c>=x-r)&(e>=y-r)):
        yield d['markets' if markets else 'zones'][i]

def hint(y,x,area):
    import rusigns
    d=data()
    i,j=np.searchsorted(d['ys'],[y-.00016,y+.00016])
    for Y,X,k,_ in d['sites'][i:j]:
        if ((Y-y)*111080)**2+((X-x)*84100)**2 < min(13**2,area*.205):
            return 'bazaar' if k=='market' else k
    for k,p in nearby(y,x):
        if k in ('farmyard','silk','textile') and rusigns.in_ring((x,y),p):return k
    if any(rusigns.in_ring((x,y),p) for _,p in nearby(y,x,markets=True)):return 'bazaar'

def prayer_hall(s,y,x,box):
    """Fit the prayer hall to the wing containing a mosque node on an irregular lot."""
    import rusigns
    d=data()
    i,j=np.searchsorted(d['ys'],[y-.0006,y+.0006])
    for Y,X,k,_ in d['sites'][i:j]:
        if k!='mosque' or abs(X-x)>.00085:continue
        p=s.ring.mean(0)+np.array([(X-x)*111320*np.cos(np.radians(y)),(Y-y)*111080])
        if not rusigns.in_ring(p,s.ring):continue
        _,u,A,B=box(s.ring)
        v=np.array([-u[1],u[0]])
        # Bound the model by both sides of the wing, even for off-centre map nodes.
        spans=[]
        for axis in (u,-u,v,-v):
            r=.5
            while r<23 and rusigns.in_ring(p+r*axis,s.ring):r+=.5
            spans.append(r-.5)
        l,r,a,b=spans
        c=p+u*(l-r)/2+v*(a-b)/2
        for scale in (.96,.84,.69,.54):
            L=(l+r)*.5*scale;D=(a+b)*.5*scale
            if min(L,D)<3.2:break
            if all(rusigns.in_ring(c+t*u*L+h*v*D,s.ring) for t in (-1,-.5,0,.5,1) for h in (-1,0,1)):
                return (c,u,L,D) if L>=D else (c,v,D,L)

def assign(s,at,area,box,y,x):
    if not regional(y,x) or s.uz_silk or s.uz_form or s.min_h or s.deck or s.fr_house or s.portal or s.holes:return
    if not 42<=area<=21000 or len(s.ring)>65 or at.get('_piece') or at.get('portal'):return
    sub=at.get('subtype');cls=s.cls
    if sub in ('residential','military','education','medical') or s.height>18:return
    religion=str(at.get('religion') or '').lower()
    if religion and religion not in ('islam','muslim'):return
    generic=cls in armenia.GENERIC
    if cls=='mosque' or (cls=='place_of_worship' and religion):kind='mosque'
    elif cls in ('marketplace','bazaar','market') or at.get('amenity')=='marketplace':kind='bazaar'
    elif cls in ('barn','farm_auxiliary','cowshed','stable','agricultural'):kind='farmyard'
    elif generic or cls in ('warehouse','industrial','factory','commercial','retail','place_of_worship','roof','workshop'):
        tag=str(at.get('industrial') or at.get('product') or '').lower()
        if tag in ('textile','textiles','cotton','weaving','spinning','fabric','yarn','silk'):
            kind='silk' if tag=='silk' else 'textile'
        else:kind=hint(y,x,area)
        if not kind and sub=='agricultural':kind='farmyard'
        if kind=='mosque' and not (generic or cls=='place_of_worship'):return
        if kind=='bazaar' and cls in ('warehouse','industrial','factory'):return
        if kind in ('farmyard','textile','silk') and cls in ('commercial','retail','place_of_worship'):return
    else:return
    if kind in (None,'mosque') and (generic or cls in ('mosque','place_of_worship')) and area<=970:
        fit=prayer_hall(s,y,x,box)
        if fit:
            s.uz_farm='mosque';s.uz_hall=fit
            return
        if generic and kind=='mosque':return
    if cls in ('industrial','warehouse','factory','workshop') and not kind and not religion:
        import aral
        if aral.west(y,x) and 110<area<3600 and s.height<12 and not at.get('name') and not at.get('product'):
            ruined=str(at.get('abandoned') or at.get('disused') or '').lower() in ('yes','true','1')
            if ruined or armenia.seed(s)%100<(31 if y>43.35 else 9):kind='derelict'
    if not kind or (kind!='mosque' and (sub=='religious' or religion)):return
    if kind=='mosque' and area>970:return
    if kind in ('silk','textile') and area<153:return
    _,_,A,B=box(s.ring)
    if B<2.55 or A>112 or area<.71*(4*A*B):return
    if kind=='farmyard':kind='farm' if A>=14 and B>=10 else 'shed'
    s.uz_farm=kind

def active(s,lo,hi):
    return s.uz_farm=='wreck' or s.uz_farm and hi-lo<1.55

def frontage(roads,p,key,place):
    # A mapped market often occupies a solid building. Try a roadside produce counter
    # along the same block, always on the market side of the street.
    import exitsigns,kzhighways
    hit=exitsigns._nearest(p,[r for r in roads if not r[1].link and r[1].cls in
                              ('residential','living_street','unclassified','tertiary','secondary','service')])
    if not hit or hit[0]>54:return
    u=kzhighways.frontage(hit,p)
    for offset in (5.6,8.6):
        c=hit[6]-kzhighways.right(u)*(hit[2].width/2+offset)
        for gap in (0,6,-6,12,-12,18,-18):
            if place('stall',c+gap*u,u,key):return

def compounds(frame,box,place,rings):
    import buildings,rusigns
    mid=(np.asarray(box[:2])+box[2:])*.5
    y,x,_=frame.enu_to_geodetic(*mid,0.)
    for k,p in nearby(y,x,.007):
        if k!='farmyard':continue
        poly=np.column_stack(frame.geodetic_to_enu(p[:-1,1],p[:-1,0],0.)[:2])
        if len(poly)<3:continue
        c,u,A,B=buildings.oriented_box(poly)
        if A<17 or B<12 or not (box[0]<=c[0]<box[2] and box[1]<=c[1]<box[3]):continue
        lo=poly.min(0);hi=poly.max(0)
        if any(len(r) and np.all(r[0][:2]>=lo) and np.all(r[0][:2]<=hi) and rusigns.in_ring(r[0][:2],poly) for r in rings):continue
        # A concave boundary can nick the yard even with all four corners inside.
        v=np.array([-u[1],u[0]])
        corners=np.column_stack(((poly-c)@u,(poly-c)@v))
        delta=np.roll(corners,-1,axis=0)-corners
        direction=np.where(delta==0,1e-12,delta)
        a=([-16.,-11.]-corners)/direction
        b=([16.,11.]-corners)/direction
        if np.any(np.maximum(np.minimum(a,b).max(1),0.)<=np.minimum(np.maximum(a,b).min(1),1.)):continue
        key=int(p[0,0]*1e6)+int(p[0,1]*1e6)
        place('compound',c,u,key,[poly])

def approaches(items,origin):
    rows=[]
    for s,lo,hi in items:
        if s.ps_yard:
            c,u,w,offset=s.ps_yard[:4]
            rows.append([*(origin+c+u*offset),2.45])
        elif s.front in range(len(s.ring)) and (s.uz_zone or s.uz_farm):
            rows.append([*(origin+(s.ring[s.front]+s.ring[(s.front+1)%len(s.ring)])*.5),.95])
    return np.array(rows).reshape(-1,3)

def avenues(frame,box,roads,walks,props,park,drives,obstacles,rings,walls,rails,bands,ground,doors,urban,channel_rate):
    import almaty,sidewalks
    from rudetail import roll
    paths=list(walks or ())
    used={(w.get('fid'),w.get('side')) for w in paths}
    y,x,_=frame.enu_to_geodetic(*((np.asarray(box[:2])+box[2:])*.5),0.)
    valley=uz.zone(y,x)=='Fergana'
    # Project a channel directly off a village lane when there is no sidewalk on that side.
    # Virtual paths are sampling guides only. Never add a paved walk to the road layer.
    for fid,sp,line,_ in roads:
        if not rings or len(line)<2 or sp.link or sp.kind!='paved' or sp.cls not in ('residential','living_street','unclassified'):continue
        for side in (-1,1):
            if (fid,side) in used or roll((fid,side),'uz-lane')>=(84 if valley else 48):continue
            line0,out=sidewalks.run_geometry(line,side,0.)
            line0[:,:2]+=out*(sp.width/2+.08)
            paths.append(dict(fid=fid,side=side,pts=line0,w=1.2))
    water,trees,free=almaty.avenues(frame,box,roads,paths,props,park,drives,obstacles,rings,walls,rails,
                                  bands,ground,doors,False,channel_rate=89 if valley else 62)
    for p in trees:
        p[0]='poplar'
        p[6]=12.8+4.3*p[7]
    return water,trees,free

FRUIT={'apple':4.55,'peach':3.3,'apricot':3.94,'mulberry':5.95,'pomegranate':3.18,'almond':4.62,'persimmon':4.25,'fig':3.66}
def tag(f,i):
    for key in ('crop','trees','produce'):
        if key not in f.attrs:continue
        val=str(f.attrs[key][i]).lower()
        if val not in ('none','','nan','yes','unknown'):
            return next((k for k in (*FRUIT,'cotton') if k in val),'cotton' if 'хлопок' in val else 'other')

def orchards(part,lu,rows):
    import vegetation as v,rusigns,kgland
    def indices(p):
        return np.flatnonzero(kgland.inside(p.lat,p.lon,'UZ'))
    if len(rows):
        j=indices(rows)
        rows.height[j]*=1.08
    if not len(part) or lu is None or 'class' not in lu.attrs:return
    ids=indices(part)
    if not len(ids):return
    lat,lon=part.lat[ids],part.lon[ids]
    for i in np.flatnonzero((lu.kind==3)&(np.asarray(lu.attrs['class'])=='orchard')):
        for rings in lu.parts(int(i)):
            if not rings or len(rings[0])<3:continue
            p=np.asarray(rings[0])[:,:2]
            l,b=p.min(0);r,t=p.max(0)
            hit=np.flatnonzero((lon>=l)&(lon<=r)&(lat>=b)&(lat<=t))
            if not len(hit):continue
            y,x=(b+t)*.5,(l+r)*.5
            kind=tag(lu,i)
            options=('apricot','apple','peach','mulberry','apricot','peach') if uz.zone(y,x)=='Fergana' else ('apple','apricot','peach','mulberry','apple')
            if uz.zone(y,x)=='South':
                options=('pomegranate','apricot','fig','apple','almond','persimmon')
            default=kind or options[int(v._fid_key(lu.ids[i]))%len(options)]
            mapped=[(k,q) for k,q in nearby(y,x,max(r-l,t-b)) if k in FRUIT or k=='other'] if not kind else []
            for j in hit:
                point=(lon[j],lat[j])
                if not rusigns.in_ring(point,p) or any(rusigns.in_ring(point,h) for h in rings[1:]):continue
                k=next((key for key,q in mapped if rusigns.in_ring(point,q)),default)
                if k not in FRUIT:continue
                a=ids[j];h=FRUIT[k]
                part.group[a]=v.G_OAK_WEST if k=='mulberry' else v.G_DECIDUOUS
                part.height[a]=h+.39*np.sin(lon[j]*310033+lat[j]*136057)
                part.radius[a]=min(2.5,h*.46)

def crops(frame,jobs,fields):
    import vegetation as v,rusigns,uzland
    if not any(j.kind=='crop' for j in jobs):return jobs
    avoid=[];tags={}
    for f in fields:
        if f is None or not len(f) or 'class' not in f.attrs:continue
        for i in np.flatnonzero(f.kind==3):
            if f.attrs['class'][i] in ('orchard','vineyard'):
                for part in f.parts(int(i)):
                    if not part or len(part[0])<3:continue
                    p=np.asarray(part[0])[:,:2]
                    avoid.append((p,p.min(0),p.max(0)))
            elif f.attrs['class'][i]=='farmland':tags[int(v._fid_key(f.ids[i]))]=tag(f,i)
    result=[]
    for j in jobs:
        if j.kind!='crop':
            result.append(j);continue
        y,x,h=frame.enu_to_geodetic(*j.c,j.z)
        point=np.array([x,y]);known=tags.get(j.seed)
        if known and known!='cotton':continue
        if any(uzland.mapped(name,y,x) for name in ('grape','fruit','other','works','channel')):continue
        if uzland.mapped('cotton',y,x):known='cotton'
        nearby_plots=[('other',p) for p,l,r in avoid if np.all(point>=l-.000065) and np.all(point<=r+.000065)]
        for k,p in [*nearby_plots,*nearby(y,x,.000065)]:
            if k=='cotton':
                if rusigns.in_ring(point,p):known='cotton'
                continue
            q=(p-point)*[81000,111000]
            d=np.roll(q,-1,axis=0)-q
            t=np.clip(-np.sum(q*d,1)/np.maximum(np.sum(d*d,1),1e-10),0,1)
            if rusigns.in_ring(point,p) or np.min(np.linalg.norm(q+t[:,None]*d,axis=1))<4.35:break
        else:
            region=uz.zone(y,x)
            rate={'Fergana':67,'Khorezm':61,'South':55,'Bukhara':46,'Samarkand':32,
                  'Karakalpakstan':39,'Kyzylkum':12}.get(region,36)
            if uzland.mapped('wet',y,x):rate=min(76,rate+10)
            if known=='cotton' or h<1200 and j.seed%100<rate:result.append(j._replace(kind='cotton'))
            else:result.append(j)
    return result

def plan(frame,box,*args):
    import osh
    centre=(np.asarray(box[:2])+box[2:])*.5
    if not inside(frame,[centre]):return [],[],[]
    fields=list(args[-1])
    water,trees,jobs=osh.plan(frame,box,*args[:-1],fields,region=sys.modules[__name__])
    return water,trees,crops(frame,jobs,fields)

def apply(bld,frame,box,*args):
    import azinfra,aral
    y,x,_=frame.enu_to_geodetic(*((np.asarray(box[:2])+box[2:])*.5),0.)
    if not aral.west(y,x):
        water,trees,jobs=plan(frame,box,*args)
    else:
        roads,walks,props,park,drives,obstacles,rings,walls,rails,bands,ground,items,sea,fields=args
        fields=list(fields)
        water,trees,jobs=plan(frame,box,*args[:-1],fields)
        if len(rings)<4 and any(m[0] for m in aral.masks(np.array([y]),np.array([x]))):
            trees=[]
            water=[j for j in water if j.kind=='az_irrigation']
        regional=aral.plan(frame,box,roads,list(props)+trees+[('park',*p[:2]) for p in park or ()],
                           drives,obstacles,rings,bands,ground,sea,items,water+jobs,fields)
        jobs=[j for j in jobs if j.kind!='compound' or j.seed%5!=0]
        bld=aral.attach(bld,regional,box)
    bld=art.attach(bld,jobs,box)
    return azinfra.attach(bld,water,box),trees
