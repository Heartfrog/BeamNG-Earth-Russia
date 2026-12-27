"""GBAO buildings and mapped roadside sites, in local ENU metres."""
import math
import numpy as np
import armenia,azculture,pamirland,tajikistan as tj,pamirart as art

def match(lat,lon):
    d=pamirland.data()
    return azculture.match(lat,lon,(d['trade'],d['ys']))

def within(poly,y,x):
    import rusigns
    return bool(np.all(poly.min(0)<[x,y]) and np.all(poly.max(0)>[x,y]) and rusigns.in_ring((x,y),poly))

def infer(cls,at,area,y,x):
    if at.get('subtype') not in ('','residential','unknown',None) or at.get('religion'):return
    if not (cls in armenia.HOME_CLASSES or cls in armenia.GENERIC):return
    if at.get('_pam_site') in ('office','hydro'):return
    if 35<=area<245 and tj.zone(y,x) in tj.PAMIR:return 1

def assign(s,at,area,y,x,box):
    if (s.min_h or s.deck or s.fr_house or s.steeple or at.get('portal') or at.get('_holes') or
        at.get('_piece') or at.get('religion') or at.get('subtype') in ('military','religious','education') or
        not 8<area<5800 or len(s.ring)>55):return
    zone=tj.zone(y,x)
    if zone not in tj.PAMIR:return
    east=zone=='East Pamir'
    cls=s.cls;tag=at.get('_pam_site')
    generic=cls in armenia.GENERIC
    home=cls in armenia.HOME_CLASSES or at.get('subtype')=='residential'
    kind=None
    if not home and east:
        if cls in ('ger','yurt') or (generic and tag=='felt' and area<=75):
            _,_,A,B=box(s.ring)
            if 1.65<=B<=5 and A/B<1.55:kind='felt'
        elif cls in ('government','administrative','civic','public','townhall','government_office','office') or (generic and tag=='office'):
            if 45<=area<3800 and s.floors<=5:kind='office'
        elif cls in ('industrial','warehouse','hangar','factory','ruins','abandoned','workshop') or (
             generic and (tag=='derelict' or (area>80 and any(within(p,y,x) for p in pamirland.data()['industry'])))):
            if 30<area<2800 and s.floors<=3:
                kind='derelict' if cls in ('ruins','abandoned') or tag=='derelict' or armenia.seed(s)%5==0 else 'shed'
        elif (cls in ('retail','commercial','shop','kiosk','convenience','marketplace','market') or
              generic and (tag=='container' or within(pamirland.data()['market'],y,x))) and area<700 and s.floors<=2:
            kind='container'
        elif (generic or cls in ('fuel','gas_station')) and tag=='fuel' and area<130:kind='fuel'
    if not east and not home and tag=='hydro' and (generic or cls in ('industrial','service','power','generator')):kind='hydro'
    if not kind and s.tj_zone in tj.PAMIR and s.floors<=2 and 37<=area<=560 and (home or generic):
        if at.get('roof_shape') and s.roof!='flat':return
        if tj.choose(s,0,0) not in tj.HOUSES:return
        kind='white' if east else 'chid'
    if not kind:return
    s.pam_use=kind
    s.roof='flat';s.skel=None;s.hf=False;s.eave=None
    if kind not in ('white','chid'):s.tj_zone=None

def active(s,lo,hi):
    if not s.pam_use or s.min_h or s.holes or s.portal:return False
    if s.pam_use in ('chid','white'):return tj.choose(s,lo,hi) in tj.HOUSES
    return hi-lo<(1.1 if s.pam_use=='felt' else 4.)

def same(frame,points,region):
    lat,lon,_=frame.enu_to_geodetic(*np.asarray(points).T,0.)
    return all(tj.zone(y,x)==region for y,x in zip(lat,lon))

def plan(frame,box,roads,props,park,drives,obstacles,rings,rails,bands,ground,items,sea=None,fields=(),fuel=(),native=None):
    import azinfra,euguardrails,exitsigns,furniture,kzhighways as kh,osh,rusigns
    from geroadart import Job
    origin=np.array(box[:2]);centre=(origin+box[2:])*.5
    y,x,_=frame.enu_to_geodetic(*centre,0.)
    zone=tj.zone(y,x)
    jobs=[];trees=[];camps=[]
    if zone not in tj.PAMIR:return jobs,trees,camps
    east=zone=='East Pamir'
    d=pamirland.data()
    limits=list(rings)
    for s,_,_ in items:
        limits.append(s.ring+origin)
        if s.ps_yard:
            limits.append(np.array([origin+c+u*p*w/2 for c,u,w,*_ in [s.ps_yard[:7],*s.ps_yard[7]] for p in (-1,1)]))
    pads=[]
    for site in fuel or ():
        for part in site.get('props',[])+site.get('areas',[]):
            p=np.asarray(part['pos'][:2]);pads.append(np.array([p-3,p+3]))
    clear=azinfra.clearance(roads,limits+pads,list(props)+[('park',*p[:2]) for p in park or ()],drives+obstacles,bands)
    guard=euguardrails._rail_segments(rails)
    used=[]
    def fits(p,r):
        return clear(p,r) and not euguardrails._near_barrier(p,guard,r+.15)
    def place(kind,c,u,k,poly=()):
        field=kind in ('ditch','crop')
        if not furniture._owns(box,*c) or len(jobs)>=64:return False
        if field:kind='terrace' if kind=='crop' else 'canal'
        w,b,_=art.SIZE[kind]
        normal=kh.right(u)
        patch=np.array([c+u*i*w*.5+normal*j*b for i in (-1,0,1) for j in (-1,0,1)])
        radius=math.hypot(w*.5,b)
        if any(np.linalg.norm(c-p)<r+radius+.14 for p,r in used):return False
        if poly and not all(rusigns.in_ring(q,poly[0]) and not any(rusigns.in_ring(q,r) for r in poly[1:]) for q in patch):return False
        if not all(fits(p,math.hypot(b,w*.18)+.1) for p in patch[[1,4,7]]):return False
        if not same(frame,patch,zone) or not kh.dry(frame,patch,sea):return False
        z=np.asarray(ground(patch))
        if not np.isfinite(z).all():return False
        slope=z[7]-z[1]
        residual=z-(patch-c)@u*slope/w
        if abs(slope)>w*(.18 if field else .09) or np.ptp(residual)>(1.65 if kind=='terrace' else .52):return False
        if kind=='terrace' and residual[3]<residual[5]:
            u=-u;slope=-slope
        if kind=='felt':
            if np.ptp(z)>.72:return False
            camps.append(Job('small',c,u,float(z.max()),w,seed=k))
        else:
            level=residual.max() if field else residual.mean()
            jobs.append(Job(kind,c,u,float(level),w,float(slope),seed=int(k)))
        if not field:used.append((c,radius))
        return True
    a,b=np.searchsorted(d['stops_y'],[y-.008,y+.008])
    for lat,lon,kind,k in d['stops'][a:b]:
        if abs(lon-x)>.01 or tj.zone(lat,lon)!=zone:continue
        c=np.array(frame.geodetic_to_enu(lat,lon,0.)[:2])
        if not furniture._owns(box,*c):continue
        if kind=='fuel' and any(math.hypot((lat-s['ll'][0])*111000,(lon-s['ll'][1])*88000)<48 for s in fuel or () if s.get('ll')):continue
        if any(j.kind==kind and np.linalg.norm(j.c-c)<(38 if kind=='fuel' else 19) for j in jobs):continue
        hit=exitsigns._nearest(c,roads) if roads else None
        if kind in ('container','fuel') and (not hit or hit[0]>50 or hit[2].link):continue
        u=kh.frontage(hit,c) if hit else np.array([1.,0.])
        if not place(kind,c,u,k) and kind=='hydro':
            # A mapped plant centroid can be in the powerhouse. Fit the intake beside it.
            for delta in (10,-10,17,-17):
                if place(kind,c+u*delta,u,k):break
    if east:
        if abs(x-73.974)<.006 and abs(y-38.175)<.005:
            poly=d['market']
            r=np.column_stack(frame.geodetic_to_enu(poly[:,1],poly[:,0],0.)[:2])
            edges=np.diff(r,axis=0);u=edges[np.linalg.norm(edges,axis=1).argmax()]
            u=u/np.linalg.norm(u);v=kh.right(u)
            for j,t in enumerate(np.arange((r@v).min()+4,(r@v).max(),11)):
                for i,s in enumerate(np.arange((r@u).min()+4,(r@u).max(),7.3)):
                    if len(jobs)>=22:break
                    place('container',u*s+v*t,u if j%2 else -u,j*47+i,[r])
        return jobs,trees,camps
    # Only bridge mapped pedestrian spans. Clear live roads even at midspan.
    paths=d['bridges']
    nearby=paths[(abs(paths[:,1]-x)<.01)&(abs(paths[:,2]-y)<.008)]
    decks=[]
    if len(nearby) and native:
        import footbridges,railways
        cells,base=native
        if railways.FOOTBRIDGES_ON:
            for _,line,width,_ in footbridges.parts(frame,cells,box):
                if footbridges.deck(line,np.asarray(base(line)),[]) is not None:
                    decks.append(dict(n=line,w=width))
    free=azinfra.clearance([],[],[],decks,None) if decks else None
    for key,x0,y0,x1,y1 in nearby:
        p,q=np.column_stack(frame.geodetic_to_enu(np.array([y0,y1]),np.array([x0,x1]),0.)[:2])
        c=(p+q)*.5;w=np.linalg.norm(q-p)
        if not furniture._owns(box,*c) or w<3:continue
        u=(q-p)/w
        samples=np.linspace(p,q,math.ceil(w/1.6)+1)
        if free and not all(free(t,1.24) for t in samples):continue
        if not all(fits(t,1.24) for t in samples) or not same(frame,samples,zone):continue
        z=ground(samples)
        if not np.isfinite(z).all() or abs(z[-1]-z[0])>.20*w or np.max(z-np.linspace(z[0],z[-1],len(z)))>.33:continue
        jobs.append(Job('bridge',c,u,float((z[0]+z[-1])*.5+.28),w,float(z[-1]-z[0]),seed=int(key)))
        used.append((c,w*.52))
    if roads:osh.farms(frame,box,fields,roads,place)
    if len(jobs):
        used.extend((j.c,3.35) for j in jobs if j.kind in ('terrace','canal'))
    a,b=np.searchsorted(d['trees'][:,0],[y-.006,y+.006])
    candidates=d['trees'][a:b]
    candidates=candidates[abs(candidates[:,1]-x)<.008]
    if len(candidates):
        xy=np.column_stack(frame.geodetic_to_enu(candidates[:,0],candidates[:,1],0.)[:2])
        for c,(_,_,k) in zip(xy,candidates):
            if len(trees)>=32:break
            if not furniture._owns(box,*c) or not fits(c,1.64):continue
            if any(np.linalg.norm(c-p)<r+2.4 for p,r in used):continue
            patch=c+np.array([[0,0],[.86,0],[-.86,0],[0,.86],[0,-.86]])
            if not same(frame,patch,zone) or not kh.dry(frame,patch,sea):continue
            z=ground(patch)
            if not np.isfinite(z).all() or np.ptp(z)>.79:continue
            trees.append(['poplar',*map(float,c),float(z[0]-.12),float(k%360),1.,float(9.6+k%55*.096),float(k%97/97)])
            used.append((c,3.1))
    return jobs,trees,camps

def apply(bld,frame,box,*args):
    import issyk
    jobs,trees,camps=plan(frame,box,*args)
    bld=issyk.attach(bld,box,camps)
    return art.attach(bld,box,jobs),trees
