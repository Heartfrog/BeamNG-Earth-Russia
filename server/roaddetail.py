"""Single placement pass shared by the draped road mesh and physical terrain."""
import numpy as np
import furniture as ft
import roads
import regionalpaint as rp

ATLAS = 'bne_rd_details'
HUMPS = {'RU':9,'KZ':9,'UA':10}
SPEED = {'RU','KZ'}
ASPHALT = {'new','standard','repaired','weathered','poor','poor2'}


def hump_inputs(md,frame,box,drive,terrain=False):
    """When the base drive switches are off, read only local traffic-calming nodes."""
    plan = rp.region(frame,box)
    native = getattr(md,'drive_tags',None)
    if not plan or md is None or (not terrain and (plan.cc not in HUMPS or native is not None)):
        return drive
    import drivetags
    if native is None:
        if not hasattr(md,'_rd_nodes'):
            md._rd_nodes = drivetags.DriveTags(md.cache_dir,md.fetcher)
        native = md._rd_nodes
    x,y,X,Y = box
    la,lo,_ = frame.enu_to_geodetic(np.array([x-24,x-24,X+24,X+24]),np.array([y-24,Y+24,y-24,Y+24]),0.)
    try:
        rows = native.nodes(la.min(),lo.min(),la.max(),lo.max()) or ()
    except OSError:
        return drive
    pts = []
    for i,lon,lat,tags in rows:
        if 'traffic_calming' in tags:
            a,b,_ = frame.geodetic_to_enu(lat,lon,0.)
            pts.append((float(a),float(b),tags,i))
    return dict(drive or {},rd_nodes=pts) if pts else drive


def uv(k):
    u,v = k%4/4,1-k//4/4
    return [[u+.002,v-.002],[u+.248,v-.002],[u+.248,v-.248],[u+.002,v-.248]]


class Batch:
    def __init__(self,box):
        self.box = box
        self.layers = {}

    def put(self,k,p,t,w,length,offset=0.):
        normal = np.array([-t[1],t[0]])
        c = p[:2]+normal*offset
        a,b = t*(length*.5),normal*(w*.5)
        x,y,X,Y = self.box
        radius = np.abs(a)+np.abs(b)
        if c[0]+radius[0]<=x or c[0]-radius[0]>=X or c[1]+radius[1]<=y or c[1]-radius[1]>=Y:
            return
        layer = 'mark' if k>=9 else 'spot'
        if layer not in self.layers:
            self.layers[layer] = dict(m=ATLAS,layer=layer,w=0.,tl=1.,p=8,n=[],poly=[],uvq=[],quads=1)
        ch = self.layers[layer]
        # Crop each tyre to its own narrow strip. No rectangle spans the lane,
        # even if a graphics setting drops the opacity channel.
        intervals = ((.07,.24),(.76,.93)) if k==2 else ((0.,1.),)
        coords = np.array(uv(k))
        for left,right in intervals:
            p0,p1 = c+b*(1-2*left),c+b*(1-2*right)
            corners = np.array([p0+a,p1+a,p1-a,p0-a])
            tex = coords.copy()
            tex[:,0] = coords[0,0]+(coords[1,0]-coords[0,0])*np.array([left,right,right,left])
            ch['poly'].extend(np.column_stack((corners,np.full(4,p[2]))).round(3).tolist())
            ch['uvq'].extend(tex.tolist())


def joints(decks):
    """Short fixed ribbons near real abutments only. Never turn a tile cut into a joint."""
    for ch in decks:
        if (not ch.get('deck') or not ch.get('fixed') or ch.get('ctx') or ch.get('rs_hide')
                or ch.get('bk') or ch.get('ws') or ch.get('tunnel') or not ch.get('abut')):
            continue
        line = np.asarray(ch['n'],float)
        if len(line)<2 or ch['w']<3:
            continue
        for side in (1,-1):
            l = line[::side]
            if not any(np.linalg.norm(l[0,:2]-np.asarray(q)[:2])<.15 for q in ch['abut']):
                continue
            if ft._arclen(l)[-1]<5.:
                continue
            p,_ = ft._at(l,np.array([1.15,2.15]))
            if np.linalg.norm(p[1,:2]-p[0,:2])<.97:
                continue
            yield dict(roads._chunk(dict(m='bne_rd_joint',p=8,layer='mark',tl=1.),ch['w']-.5,p),
                       fixed=True,fid=ch.get('fid'))


def flake(chunks):
    for ch in chunks:
        if ch['m']=='bne_rs_worn' and len(ch['n'])>1:
            x,y = ch['n'][0][:2]
            if ft._h01(int(x//55),int(y//55),'peel')<.42:
                ch['m'] = 'bne_rd_flaked'


def rail_hits(records,rails):
    if not rails:
        return {}
    lines = [line[:,:2] for _,_,line,_ in records]
    out = {}
    for (track,_),hits in zip(rails,roads._crossings_by(lines,[r[0] for r in rails])):
        track = np.asarray(track)[:,:2]
        for j,s,p in hits:
            arc = ft._project(track,p[None])
            _,t = ft._at(track,arc)
            _,d = ft._at(lines[j],np.array([s]))
            # Panels run along the tracks, including oblique crossings.
            sine = abs(t[0,0]*d[0,1]-t[0,1]*d[0,0])
            if sine>.70:
                out.setdefault(j,[]).append((s,t[0],sine))
    return out


def nearby(line,box,length):
    a,b,A,B = box
    lo,hi = np.minimum(line[1:,:2],line[:-1,:2]),np.maximum(line[1:,:2],line[:-1,:2])
    hits = np.flatnonzero(((lo<(A+15,B+15)) & (hi>(a-15,b-15))).all(axis=1))
    if not len(hits):
        return
    # Bound the work even on long straight Overture sections. A segment's entry
    # and exit times give the exact station interval inside the padded tile.
    emitted = set()
    for i in hits:
        v = line[i+1,:2]-line[i,:2]
        t0,t1 = 0.,1.
        for axis,l,h in ((0,a-15,A+15),(1,b-15,B+15)):
            if abs(v[axis])>1e-7:
                p,q = (l-line[i,axis])/v[axis],(h-line[i,axis])/v[axis]
                t0,t1 = max(t0,min(p,q)),min(t1,max(p,q))
        if t0>t1:
            continue
        dist = length[i+1]-length[i]
        for j in range(int((length[i]+t0*dist)//24),int((length[i]+t1*dist)//24)+1):
            if j not in emitted:
                emitted.add(j)
                yield j


def limit(tile,plan,fid,spec,tags):
    if (plan.cc not in SPEED or not spec.urban or spec.cls not in ('residential','tertiary','secondary')
            or spec.oneway or spec.lanes!=2 or spec.median or tags.get('mixed') or rp.unmarked(tags)
            or any('turn:lanes' in k or 'cycleway' in k or 'parking' in k for k in tags)):
        return None
    f,i,_ = tile.seen[fid]
    value = roads._osm(f,'maxspeed',i,20,60)
    if value in (20,30,40,50,60) and value==spec.kmh:
        return int(value)


def add(tile,plan,chunks,tr,rails,drive,decks,box):
    # A pavement-only profile has no regional paint controls or wear details.
    if plan is None:return
    # The native spots depend on the render tile. Use the stable per-way utility
    # sites below instead, so terrain jobs can locate every physical cover too.
    chunks[:] = [c for c in chunks if c['m']!='bne_spot_manhole']
    flake(chunks)
    chunks.extend(joints(decks))
    batch = Batch(box)
    # Map feature boundaries do not establish a resurfacing seam. Only
    # place inset repair seams on the repaired material itself.
    for kind,p,t,w,span,profile in sites(tile,plan,tr,rails,drive,box):
        if kind!='hump':
            batch.put(kind,p,t,w,span)
        elif plan.cc in HUMPS:
            _,ramp,top = profile
            if plan.cc=='KZ':
                bands = max(1,round(span/1.2))
                for i in range(bands):
                    centre = p.copy()
                    centre[:2] += t*span*((i+.5)/bands-.5)
                    batch.put(9,centre,t,w,span/bands)
            else:
                for sign in (-1,1):
                    centre = p.copy()
                    centre[:2] += t*sign*(top*.5+ramp*.5)
                    batch.put(HUMPS[plan.cc],centre,-sign*t,w,min(1.15,ramp))
    chunks.extend(batch.layers.values())


def _site(k,p,t,w,span,offset=0.,profile=None):
    c = p.copy()
    c[:2] += np.array([-t[1],t[0]])*offset
    return k,c,t,w,span,profile


def sites(tile,plan,tr,rails,drive,box,terrain=False):
    """Return complete road-aligned features before clipping to any render tile."""
    crossings = rail_hits(tile.detail,rails)
    drive = drive or {}
    humps = [(x,y,t) for x,y,t,_ in drive.get('rd_nodes',drive.get('nodes',()))
             if t.get('traffic_calming') in ('hump','bump','table')
             and t.get('crossing') is None and t.get('highway')!='crossing']
    for index,(fid,spec,line,key) in enumerate(tile.detail):
        width = float(spec.width)
        if width<3 or width>23:
            continue
        length = ft._arclen(line)
        total = length[-1]
        tags = plan.tags.get(fid,{})
        events = []
        reserved = []
        for s,t,sine in crossings.get(index,()):
            if not any(abs(s-v)<2 for v in reserved):
                events.append((s,'rail',(t,sine)))
                reserved.append(s)
        if humps and width<14 and spec.cls not in ('motorway','trunk') and (spec.kmh or 0)<=60:
            xy = np.array([(x,y) for x,y,_ in humps])
            dist = ft._project(line,xy)
            pts,_ = ft._at(line,dist)
            for s,p,q,(_,_,data) in zip(dist,pts,xy,humps):
                if np.linalg.norm(p[:2]-q)<1.8 and not any(abs(s-v)<6 for v in reserved):
                    events.append((s,'hump',data))
                    reserved.append(s)
        value = None if terrain else limit(tile,plan,fid,spec,tags)
        if value and total>=85 and 5.8<=width<=11 and ft._h01(fid,'roundel')<.28:
            events.extend([(24.,'speed',(1,value)),(total-24.,'speed',(-1,value))])
        if (not terrain and plan.cc=='MD' and key in ('broken','broken2','slabs','concrete')
                and spec.cls in ('service','unclassified','residential') and 3.5<=width<=10):
            import mdpavement
            for j in nearby(line,box,length):
                s=j*24.+12.
                if ft._h01(fid,j,'md-lorry')>.54 or s>total-9:continue
                q=ft._at(line,np.array([s]))[0][0,:2]
                if mdpavement.industrial(*plan.frame.enu_to_geodetic(*q,0.)[:2]):
                    events.append((s,'lorry',1 if j%2 else -1))
        if key in ASPHALT or key=='concrete':
            for j in nearby(line,box,length):
                s = j*24.+12.
                r = ft._h01(fid,j,'detail')
                if spec.cls in ('motorway','trunk') and not spec.urban and width>=7 and (spec.kmh or 90)>=80:
                    if ft._h01(fid,j//6,'shoulder')<.48:
                        events.append((s,'rumble',None))
                elif not spec.urban and key not in ('new','concrete') and r<.34:
                    if not terrain:
                        events.append((s,'stones',1 if j%2 else -1))
                elif plan.cc=='MD' and key=='new' and spec.urban and width>=5.4 and spec.cls not in ('motorway','trunk') and r<.055:
                    events.append((s,'cover',1 if j%2 else -1))
                elif spec.urban and key!='new' and width>=5.4 and .73<r<.94:
                    events.append((s,'cover',1 if j%2 else -1))
                elif not terrain and key in ('repaired','weathered','poor','poor2'):
                    if r<.13 and not rp.unmarked(tags) and not tags.get('mixed') and width>=6:
                        events.append((s,'ghost',None))
                    elif .35<r<.53:
                        events.append((s,'tar',None))
                    elif .55<r<.64 and key=='repaired':
                        events.append((s,'seam',None))
            if not terrain and spec.urban and width>=5.6 and total>40 and key!='new':
                # Approach wear before stop bars and marked crossings only.
                for a,v,_,_,lo,hi in plan.controls:
                    mid = a+.5*v
                    s = ft._project(line,mid[None])[0]
                    p,t = ft._at(line,np.array([s]))
                    if np.linalg.norm(p[0,:2]-mid)<width*.52 and abs(v@t[0])<np.linalg.norm(v)*.35:
                        for direction in ([roads._travel(spec)] if spec.oneway else [-1,1]):
                            stop = s-direction*10
                            if not any(k=='brake' and d==direction and abs(t-stop)<8. for t,k,d in events):
                                events.append((stop,'brake',direction))
        if not events:
            continue
        station = np.array([e[0] for e in events])
        points,dirs = ft._at(line,station)
        _,before = ft._at(line,station-5.)
        _,after = ft._at(line,station+5.)
        cuts = roads._RoadCuts(tr,tr.fids!=fid,tr.half+2.)
        blocked = cuts.inside(np.ascontiguousarray(points[:,:2])).copy()
        lane = min(1.8,width*.25)
        # Check the entire run of long edge details, especially through slip roads.
        long = np.array([k in ('rumble','stones') for _,k,_ in events])
        if long.any():
            for offset in (-11.8,-5.9,5.9,11.8):
                sample,_ = ft._at(line,station[long]+offset)
                delta = sample[:,:2]-points[long,:2]-offset*dirs[long]
                blocked[long] |= (np.linalg.norm(delta,axis=1)>.11) | cuts.inside(np.ascontiguousarray(sample[:,:2]))
        for (s,kind,data),p,t,bend,block in zip(events,points,dirs,(before*after).sum(axis=1),blocked):
            if kind=='rail':
                cross,sine = data
                perp = np.array([-cross[1],cross[0]])
                k = 7 if ft._h01(fid,'panel')<.5 else 8
                yield _site(k,p,perp,(width-.3)/sine,3.6)
                continue
            clearance = 11.8 if kind=='rumble' else 6.
            if block or bend<(.997 if kind in ('rumble','stones') else .975) or min(total-s,s)<clearance:
                continue
            if kind!='hump' and any(abs(s-v)<clearance+3. for v in reserved):
                continue
            if kind not in ('rumble','hump','cover') and not plan.clear(p,4. if kind=='brake' else clearance*.7):
                continue
            if kind=='hump':
                import calming
                profile = calming.profile_of(data,plan.cc,0.)
                yield _site('hump',p,t,width-.55,2*profile[1]+profile[2],profile=profile)
            elif kind=='speed':
                direction,speed = data
                yield _site(9+speed//10,p,direction*t,1.9,3.7,-lane)
            elif kind=='rumble':
                for side in ([roads._travel(spec)] if spec.oneway else [1,-1]):
                    yield _site(5,p,side*t,.38,23.8,-width*.5+.42)
            elif kind=='lorry':
                if bend>.996 and s>9:
                    yield _site(2,p,data*t,2.47,13.5,0. if width<5.8 or spec.oneway else -lane)
            elif kind=='brake':
                yield _site(2,p,data*t,2.15,8.,0. if spec.oneway and spec.lanes==1 else -lane)
            elif kind=='stones':
                yield _site(4,p,data*t,.54,9.,-width*.5+.31)
            elif kind=='cover':
                # Put the cover close to a wheel path rather than under the centre of the car.
                outer = min(width*.5-.93,lane+.71)
                yield _site(0,p,t,1.72,1.72,data*outer)
            elif kind=='ghost':
                yield _site(3,p,t,.28,4.4,.4)
            elif kind=='tar':
                yield _site(1,p,t,min(2.1,width*.44),3.9,-lane*.85)
            elif kind=='seam':
                yield _site(6,p,t,min(3.1,width*.43),4.6,-lane*.85)
