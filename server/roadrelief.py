"""Shallow physical damage on the shared BeamNG terrain lattice, in metres."""
import os
import numpy as np

SIDE = 256
# Pixel centres of interior chips in make_pavement.tarmac, checked against the generator.
PITS = {'poor': ((277,616),(491,990),(654,1884)),
        'poor2': ((110,2050),(491,1444),(654,1083))}


def strength():
    if os.environ.get('BNE_PS_FLATS')!='russia':
        return 0.
    return {'off':0.,'0':0.,'mild':.55}.get(os.environ.get('BNE_ROAD_RELIEF','').lower(),1.)


def cache_key():
    return 'regional-pavement-v113-md-'+str(strength()) if os.environ.get('BNE_PS_FLATS')=='russia' else None


def _marks(line,fid,width,key,x,y):
    """Station, lateral offset, signed height, longitudinal and transverse radii."""
    import furniture as ft
    import regionalpavement as pv
    tl = pv.repeat_length(fid)
    s = ft._arclen(line)
    # Only expand repeats of segments near this patch, even on kilometre-long ways.
    lo = np.minimum(line[:-1,:2],line[1:,:2])
    hi = np.maximum(line[:-1,:2],line[1:,:2])
    near = ((hi >= (x-16,y-16)) & (lo <= (x+SIDE+16,y+SIDE+16))).all(axis=1)
    spans = set()
    for i in np.flatnonzero(near):
        spans.update(range(int(s[i]//tl),int(s[i+1]//tl)+1))
    copies = max(1,round(width/6.6))
    for n in sorted(spans):
        a = n*tl
        if key in PITS:
            pits = PITS[pv.variant(key,fid,n)]
            for j,(u,v) in enumerate(pits):
                if j==2 and ft._h01(fid,n,'extra')<.6:
                    continue
                px = (u/768 + (n+j)%copies)/copies
                offset = width*(.5-px)
                room = width*.5-abs(offset)
                if room<.65:
                    continue
                depth = .048+.025*ft._h01(fid,n,j,'pit')
                yield a+tl*(1-v/3072),offset,-depth,1.52,min(1.31,room)
        else:
            for j in range(6):
                r = ft._h01(fid,n,j,'joint')
                if r<.18:
                    continue
                # An occasional raised edge among sunken joints. Taper before the kerbs.
                h = .021+.025*ft._h01(fid,n,j,'slip')
                yield a+tl*(j+.5)/6,0.,h*.78 if r>.70 else -h,1.22,width*.5


def _remaining_damage(frame,spec,points,depths):
    """Estimate the part of each chip or slab lip already present in the base road profile."""
    import bumps
    if bumps.SCALE<=0:
        return depths
    lat,lon,_ = frame.enu_to_geodetic(points[:,0],points[:,1],0.)
    native,_ = bumps.offsets(lat,lon,bumps._gain(spec),bumps._group(spec))
    # The regional pass applies its strength after combining the stamps.
    # A bump in the other direction must never deepen a pothole.
    scale = strength()
    if not scale:
        return depths
    sign = np.sign(depths)
    return sign*np.maximum(0.,np.abs(depths)-np.maximum(0.,native*sign)/scale)


def _damage(grid,x,y,step,network,tile):
    import roads
    import furniture as ft
    tr = roads._TileRoads(network)
    stamps = []
    for fid,spec,line,_ in network:
        w = float(spec.width)-.18
        if (spec.kind!='paved' or spec.link or spec.cls in ('motorway','trunk','primary')
                or (spec.kmh or 0)>80 or not 2.8<=w<=14.):
            continue
        key = tile.material(fid,spec,line)
        if key not in ('poor','poor2','broken','broken2'):
            continue
        marks = np.asarray(list(_marks(line,fid,w,key,x,y)))
        if not len(marks):
            continue
        s = marks[:,0]
        length = ft._arclen(line)[-1]
        marks = marks[(s>8.) & (s<length-8.)]
        if not len(marks):
            continue
        s,off,h,rx,ry = marks.T
        p,d = ft._at(line,s)
        centre = p[:,:2]+off[:,None]*np.column_stack((-d[:,1],d[:,0]))
        near = ((centre >= (x-10,y-10)) & (centre <= (x+SIDE+10,y+SIDE+10))).all(axis=1)
        # Leave tight corners, junctions and other carriageways clean.
        _,before = ft._at(line,s-2.)
        _,after = ft._at(line,s+2.)
        cuts = roads._RoadCuts(tr,tr.fids!=fid,tr.half+2.5)
        ok = near & ((before*after).sum(axis=1)>.94) & ~cuts.inside(np.ascontiguousarray(centre))
        if ok.any():
            depth = _remaining_damage(tile.frame,spec,p[ok],h[ok])
            stamps.append(np.column_stack((centre[ok],d[ok],depth,rx[ok],ry[ok])))
    if not stamps:
        return
    # Evaluate just the small neighbourhood of each defect. Resolve overlaps by the
    # strongest depression or lip, never by adding heights from overlapping features.
    stamps = np.vstack(stamps)
    radius = int(np.ceil(np.hypot(stamps[:,5],stamps[:,6]).max()/step))
    sy,sx = np.mgrid[-radius:radius+1,-radius:radius+1].reshape(2,-1)
    for start in range(0,len(stamps),512):
        cx,cy,dx,dy,h,rx,ry = stamps[start:start+512].T[:,:,None]
        i = np.rint((cx-x)/step).astype(int)+sx
        j = np.rint((cy-y)/step).astype(int)+sy
        a,b = i*step+x-cx,j*step+y-cy
        along = (a*dx+b*dy)/rx
        across = (b*dx-a*dy)/ry
        # Slab joints run across both wheel tracks, potholes affect one side.
        fall = np.maximum(0,1-along**2-np.where(ry>1.35,across**6,across**2))
        dz = h*fall**1.35
        valid = (i>=0)&(j>=0)&(i<grid.shape[2])&(j<grid.shape[1])&(fall>0)
        np.maximum.at(grid[0],(j[valid],i[valid]),dz[valid])
        np.minimum.at(grid[1],(j[valid],i[valid]),dz[valid])


def _contacts(grid,x,y,step,network,tile,plan,cells,st,urban,widths):
    """Resolve small details on the same sampled ground as the road and its paint."""
    import drivefeat, railways, roaddetail, roads
    box = (x,y,x+SIDE,y+SIDE)
    for fid,spec,line,_ in network:
        if spec.link or spec.kind!='paved' or not 3.<=spec.width<=23.:
            continue
        f,i,_ = tile.seen[fid]
        if (roads.is_ring(f,i) or roads._rule_value(f.rules.get('subclass'),i)=='parking_aisle'
                or roads.road_tapers(f,urban,widths,False)[i]):
            continue
        key = tile.material(fid,spec,line)
        if key:
            tile.detail.append((fid,spec,line,key))
    if not tile.detail:
        return
    rails = railways.walk_cut_lines(tile.frame,cells,box)
    # Leave the base mod's existing physical humps alone when its own grader is on.
    drive = None
    if not drivefeat.CALMING and any(s.cls not in ('motorway','trunk') and (s.kmh or 0)<=60
                                    for _,s,_,_ in tile.detail):
        drive = roaddetail.hump_inputs(getattr(st,'md',None),tile.frame,box,None,terrain=True)
    sites = roaddetail.sites(tile,plan,roads._TileRoads(network),rails,drive,box,terrain=True)
    for k,p,t,width,span,profile in sites:
        if k in (7,8) and railways.RAIL_COLLIDE:
            continue
        # Limit each calculation to the nodes around one feature. Positions are
        # in the anchor frame, including across a patch or block boundary.
        reach = np.abs(t)*(span/2+step)+np.abs(t[::-1])*(width/2+step)
        centre = p[:2]-[x,y]
        i,j = np.maximum(0,np.floor((centre-reach)/step).astype(int))
        I,J = np.minimum(grid.shape[1],np.ceil((centre+reach)/step).astype(int)+1)
        if i>=I or j>=J:
            continue
        a = np.arange(i,I)*step-centre[0]
        b = np.arange(j,J)[:,None]*step-centre[1]
        u,v = a*t[0]+b*t[1],b*t[0]-a*t[1]
        if k=='hump':
            height,ramp,top = profile
            run = max(ramp,1.55,step*1.3)
            phase = np.clip((np.abs(u)-top/2)/run,0.,1.)
            dz = min(.095,height)*(.5+.5*np.cos(np.pi*phase))
            dz *= np.clip((width/2+.12-np.abs(v))/.75,0.,1.)
        elif k==0:
            # Model the settled asphalt collar as a shallow, single-wheel dip.
            dz = -.032*np.maximum(0.,1-(u*u+v*v)/max(1.22,step*.93)**2)**1.6
        elif k==5:
            # Actual grooves are finer than the terrain. Space the pulses above
            # the sampling limit and fade them out at both ends of the strip.
            band = np.maximum(0.,1-(v/max(.87,.71*step))**2)**1.5
            phase = 2*np.pi*(u+span/2)/(3.*step)
            dz = -.021*band*(.5+.5*np.cos(phase))*np.clip((span/2-np.abs(u))/step,0.,1.)
        elif k in (7,8):
            # Two low rail heads above the approach apron. A rubber insert has
            # less step than concrete. Coarser grids merge the two crests.
            rail = np.maximum(0.,1-((np.abs(u)-.76)/max(.78,.68*step))**2)
            apron = np.maximum(0.,1-(u/2.15)**2)
            dz = (.009*apron+(.028 if k==7 else .019)*rail)*np.clip((width/2-np.abs(v))/.65,0.,1.)
        else:
            continue
        area = grid[:,j:J,i:I]
        np.maximum(area[0],dz,out=area[0])
        np.minimum(area[1],dz,out=area[1])


def _patch(frame,cell_fn,x,y,step):
    import regionalpaint as rp
    plan = rp.region(frame,(x-10,y-10,x+SIDE+10,y+SIDE+10))
    if not plan:
        return None
    import blockworker, mapcells, lanesections, roads, regionalpavement as pv
    a,b,A,B = x-40,y-40,x+SIDE+40,y+SIDE+40
    keys = mapcells.cells_for_frame_box(frame,(a,b,A,B))
    try:
        cells = [f for f in map(cell_fn,keys) if f is not None and len(f)]
    except OSError:
        return None
    if not cells:
        return None
    st = blockworker._st()
    urban = getattr(getattr(st,'surface',None),'urban',None)
    widths = getattr(st,'widths',None)
    replaced = lanesections.replaced_roads(cells) if lanesections.ON else set()
    placement = roads.placement_context(cells,urban,widths,False)
    seen,network = {},[]
    for f in cells:
        specs = roads.road_specs(f,urban,widths,False)
        l,t,r,bottom = f.boxes(frame).T
        for i in np.flatnonzero((r>=a)&(l<=A)&(bottom>=b)&(t<=B)):
            fid,spec = str(f.ids[i]),specs[i]
            if spec is None or fid in seen or fid in replaced:
                continue
            seen[fid] = f,i,spec
            for ring in roads.ground_parts(f,i):
                if len(ring)<2:
                    continue
                ring = placement.ring(frame,f,i,ring,spec,fid)
                e,n,_ = frame.geodetic_to_enu(ring[:,1],ring[:,0],0.)
                network.append((fid,spec,np.column_stack((e,n,np.zeros_like(e))),0.))
    if not network:
        return None
    grid = np.zeros((2,int(SIDE/step),int(SIDE/step)),np.float32)
    tile = pv.Tile(frame,plan,seen,2)
    _damage(grid,x,y,step,network,tile)
    if plan.cc in ('TJ','UZ','TM','MD'):
        import tjpavement
        tjpavement.apply(grid,x,y,step,network,tile)
    _contacts(grid,x,y,step,network,tile,plan,cells,st,urban,widths)
    return np.where(-grid[1]>=grid[0],grid[1],grid[0]) if grid.any() else None


def apply(frame,cell_fn,la,lo,z):
    scale = strength()
    if not scale or not np.size(la):
        return z
    import heightmap
    step = heightmap.SQUARE
    e,n,_ = frame.geodetic_to_enu(np.asarray(la).ravel(),np.asarray(lo).ravel(),0.)
    i,j = (np.rint(np.asarray(a).ravel()/step).astype(np.int64) for a in (e,n))
    size = int(SIDE/step)
    ids = (j//size)*1000000 + i//size
    # Lifetime is the owning build's road reader. No process-wide cache of missing cells.
    cache = getattr(cell_fn,'__dict__',{}).setdefault('_relief60',{})
    order = np.argsort(ids,kind='stable')
    out = None
    for group in np.split(order,np.flatnonzero(np.diff(ids[order]))+1):
        k = group[0]
        x,y = i[k]//size*SIDE,j[k]//size*SIDE
        key = frame.lat0,frame.lon0,frame.h0,step,int(x),int(y)
        if key in cache:
            dz = cache[key]
        else:
            dz = _patch(frame,cell_fn,x,y,step)
            if len(cache)>=64:
                cache.pop(next(iter(cache)),None)
            cache[key] = dz
        if dz is not None:
            if out is None:
                out = np.array(z,dtype=float,copy=True,order='C')
            out.ravel()[group] += scale*dz[j[group]%size,i[group]%size]
    return z if out is None else out
