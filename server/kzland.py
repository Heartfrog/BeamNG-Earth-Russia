"""Kazakhstan vegetation. Keep WorldCover, measured canopy and mapped land use authoritative."""
import numpy as np
import climate,fast,russian
from amland import pixels,sample

STEPPE,NORTH,DESERT,MOUNTAIN,FOOTHILL=range(1,6)

def inside(y,x):
    # Probe the cell plus a ~1 km apron. If a boundary is nearby use full per-point lookup.
    if y.size>1024 and np.ptp(y)<.12 and np.ptp(x)<.18:
        yy,xx=np.mgrid[y.min()-.012:y.max()+.012:15j,x.min()-.018:x.max()+.018:19j]
        probe=inside(yy,xx)
        if not probe.any() or probe.all():return np.full(y.shape,probe.all(),bool)

    # Same BandIndex as buildings, without constructing a list of strings per terrain pixel.
    borders=russian.borders()
    ids=fast._ef.country_index(borders.path,np.ascontiguousarray(y,np.float64).ravel(),
                               np.ascontiguousarray(x,np.float64).ravel())
    return (np.asarray(ids)==borders.codes.index('KZ')).reshape(y.shape)

def profiles(lat,lon):
    y,x=np.broadcast_arrays(lat,lon)
    valid=inside(y,x)
    if not valid.any():return np.zeros(y.shape,np.uint8)
    # Soften the coarse climate grid with a stable local warp. Never warp the border.
    a=y+.023*np.sin(11*x+7*y)+.009*np.sin(54*y-35*x)
    b=x+.028*np.sin(8*y-3*x)+.012*np.sin(49*x+41*y)
    kop=climate.koppen_many(a,b)
    humid=kop>=17
    # Mountain forest decisions also require tree cover. The city and irrigated foothills stay mixed.
    ridge=((a<43.22)&(b>75.2)&(b<79.8))|((b>79.5)&(a<46.1))|((b>82.2)&(a>48))
    south=(a<44.7)&(b>68.)
    desert=(kop==4)|(kop==5)
    north=(a>52.25+.24*np.sin(b*1.8))&humid
    return np.where(valid,np.select([ridge&humid,desert,north,south&humid],
                    [MOUNTAIN,DESERT,NORTH,FOOTHILL],default=STEPPE),0).astype(np.uint8)

def patches(y,x):
    # World-locked smooth noise at three scales, using the game's own terrain warp.
    dy,_=fast._ef.landcover_warp(np.ascontiguousarray(y,np.float64).ravel(),
                                np.ascontiguousarray(x,np.float64).ravel(),
                                ((185.,1.55),(66.,.96),(16.,.44)))
    return (dy.reshape(y.shape)-y)*111320.

def paint(idx,lat,lon):
    import surface as s
    if not np.size(lat) or np.max(lat)<40.5 or np.min(lat)>55.6 or np.max(lon)<46.4 or np.min(lon)>87.5:return idx
    y,x=np.broadcast_arrays(lat,lon)
    base=np.asarray(idx)
    ids=np.flatnonzero(np.isin(base,[s.GRASS,s.DRYGRASS,s.DUSTY,s.LOOSE]))
    if not len(ids) or base.size!=y.size:return idx
    y,x=y.ravel()[ids],x.ravel()[ids]
    z=profiles(y,x)
    if not z.any():return idx
    out=base.copy()
    m=base.ravel()[ids]
    n=patches(y,x)
    bare=m==s.LOOSE
    grass=(m==s.GRASS)|(m==s.DRYGRASS)
    plains=(z==STEPPE)&~bare
    m[plains]=s.DRYGRASS
    m[plains&grass&(n>1.16)]=s.GRASS
    m[plains&(n< -1.41)]=s.DUSTY
    north=(z==NORTH)&grass
    m[north]=np.where(n[north]<-.96,s.DRYGRASS,s.GRASS)
    m[((z==MOUNTAIN)|(z==FOOTHILL))&grass]=s.GRASS
    desert=z==DESERT
    m[desert&~bare]=s.DUSTY
    m[desert&grass&(n>.2)]=s.DRYGRASS
    m[desert&((bare&(n<.42))|(~bare&(n< -1.15)))]=s.SAND
    m[desert&bare&(n>1.4)]=s.ROCK
    out.flat[ids]=m
    return out

def chance(it,salt):
    import vegetation as v
    return v._hash01(np.floor(it.lon*1e6).astype(np.int64),np.floor(it.lat*1e6).astype(np.int64),salt)

def canopy(tree,cls,code,wet,heights):
    """Run before grouping distant crowns, so near and far forests agree."""
    import vegetation as v
    if not len(tree):return tree,cls
    z=profiles(tree.lat,tree.lon)
    if not z.any():return tree,cls
    forest=cls==v.WC['tree']
    open_land=np.isin(cls,[v.WC['grass'],v.WC['shrub'],v.WC['bare']])
    dry=((z==STEPPE)|(z==DESERT))&open_land&~wet
    broad=tree.group==v.G_DECIDUOUS
    single=(tree.kind==v.KIND_TREE)&(broad|(tree.group==v.G_CONIFER))
    if code is not None:single&=~v._leaf_typed(code)
    u=chance(tree,713)
    n=patches(tree.lat,tree.lon)
    # Keep the trees along watercourses and occasional mature trees out on the plain.
    river=single&wet&(z!=0)&(z!=MOUNTAIN)&(forest|open_land)
    tree.group[river&(u<.52)]=v.G_POPLAR
    north=single&forest&~wet&(z==NORTH)
    tree.group[north]=v.G_DECIDUOUS
    tree.group[north&(u<.69+.13*n)]=v.G_BIRCH
    tree.group[north&(n<-.8)&(u>.7)]=v.G_PINE
    tree.group[single&forest&(z==FOOTHILL)&~wet&(u<.86)]=v.G_DECIDUOUS
    ix=np.flatnonzero(single&forest&(z==MOUNTAIN))
    if len(ix):
        elev=heights(tree.lat[ix],tree.lon[ix]) if heights else None
        share=.72 if elev is None else np.where(np.isfinite(elev),np.clip((elev-900.)/1000,.15,.94),.72)
        fir=u[ix]<share+.05*n[ix]
        tree.group[ix]=np.where(fir,v.G_FIR,v.G_DECIDUOUS)
    tree.rank[(north|((z==MOUNTAIN)&forest))&single]*=.68
    bush=dry&(tree.kind==v.KIND_BUSH)
    tree.group[bush&(z==DESERT)]=v.G_DESERT_SHRUB
    tree.scale[bush]*=.72
    thin=dry&single&(tree.height<10)&(u<np.where(z==DESERT,.86,.68))
    thin|=bush&(u<np.where(cls==v.WC['shrub'],.18,.57))
    return tree.take(~thin),cls[~thin]

def scatter_rates(lon,lat,cls,free,u,pb,pr):
    import vegetation as v
    # Thresholds must stay below this ceiling, including native scatter.
    i=np.flatnonzero(free&(u<.52)&np.isin(cls,[10,20,30,60]))
    if not len(i):return
    z=profiles(lat[i],lon[i])
    if not z.any():return
    n=patches(lat[i],lon[i])
    for zone,cover,bush,rock in (
        (STEPPE,'grass',.002,.00065),(STEPPE,'shrub',.036,.009),(STEPPE,'bare',.002,.035),
        (NORTH,'tree',.39,.004),(NORTH,'grass',.017,.002),
        (DESERT,'bare',.003,.023),(DESERT,'grass',.009,.004),(DESERT,'shrub',.058,.016),
        (MOUNTAIN,'tree',.34,.026),(MOUNTAIN,'shrub',.155,.042),(MOUNTAIN,'grass',.026,.016)):
        q=(z==zone)&(cls[i]==v.WC[cover])
        patch=np.clip(.8+.54*n[q],.1,1.85) if zone in (STEPPE,DESERT) else 1.
        pb[i[q]]=bush*patch
        pr[i[q]]=rock*patch

def undergrowth(part,lc):
    import vegetation as v
    if not len(part) or lc is None:return
    z=profiles(part.lat,part.lon)
    dry=((z==STEPPE)|(z==DESERT))&np.isin(lc.sample(part.lon,part.lat),[20,30,60])
    scrub=dry&(part.kind==v.KIND_BUSH)
    rock=dry&(part.kind==v.KIND_ROCK)
    part.group[scrub&(z==DESERT)]=v.G_DESERT_SHRUB
    part.group[rock&(z==DESERT)]=v.G_DESERT_ROCK
    part.scale[scrub]*=.62
    part.scale[rock]*=.74
    part.rank[(z==NORTH)|(z==MOUNTAIN)]*=.81

def shelterbelts(lu,chm,bounds,blocked,orchard,vines,lc,existing,*,field_mask=None):
    """One inset line on selected long field boundaries. Never fill a field with trees."""
    import vegetation as v
    if lc is None or lu is None or not len(lu) or lu.attrs.get('class') is None:return v._empty()
    field=np.asarray(lu.attrs['class'])=='farmland'
    if not field.any():return v._empty()
    west,south,east,north=bounds
    k=np.cos(np.radians((south+north)/2))
    fields=np.zeros_like(blocked)
    v._mask_polys(lu,fields,chm,0.,select=field)
    candidates=[]
    for fid,xy,holes,area in v._field_rings(lu,'farmland',4800/(k*k)):
        seed=v._fid_key(fid)
        if seed%100>=42:continue
        edges=np.roll(xy,-1,axis=0)-xy
        lengths=np.linalg.norm(edges,axis=1)
        i=lengths.argmax()
        length=lengths[i]*k
        if length<65:continue
        axis=edges[i]*k/length
        normal=np.array([-axis[1],axis[0]])
        rel=xy-xy[0]
        if np.sum(rel[:,0]*edges[:,1]-rel[:,1]*edges[:,0])<0:normal=-normal
        # Anchor spacing to the original polygon, including across cell boundaries.
        t=np.arange(9.,length-7.,8.5+(seed//100)%3)
        pts=xy[i]+(t[:,None]*axis+normal*6.25)/k
        r,c=pixels(chm,*pts.T)
        valid=(r>=0)&(c>=0)&(r<fields.shape[0])&(c<fields.shape[1])
        if not valid.any():continue
        candidates.append(pts[valid])
    if not candidates:return v._empty()
    pts=np.vstack(candidates)
    lon,lat=v._to4326(*pts.T)
    keep=(lon>=west)&(lon<east)&(lat>south)&(lat<=north)
    cover=lc.sample(lon,lat)
    if field_mask is None:
        keep&=np.isin(cover,[v.WC['crop'],v.WC['grass']])
        z=profiles(lat,lon)
        keep&=(z!=0)&(z!=MOUNTAIN)
    else:
        # Shared parcel geometry and clearance. Poplars only outside Kazakhstan.
        keep&=field_mask(lat,lon,cover)
        z=np.zeros_like(lat,dtype=np.uint8)
    m=max(.1,min(chm.dx,chm.dy)*k)
    # Retain a bare strip around roads, water, buildings, holes, vineyards and mature crowns.
    clear=blocked|~fields|orchard|vines
    for p in existing:
        if not len(p):continue
        r,c=pixels(chm,*v._to3857(p.lon,p.lat))
        ok=(r>=0)&(c>=0)&(r<len(clear))&(c<clear.shape[1])
        clear[r[ok],c[ok]]=True
    r,c=pixels(chm,*pts.T)
    pad=int(np.ceil(3.8/m))
    selected=[]
    for i in np.flatnonzero(keep):
        y,x=r[i],c[i]
        if y<pad or x<pad or y+pad>=len(clear) or x+pad>=clear.shape[1]:continue
        if clear[y-pad:y+pad+1,x-pad:x+pad+1].any():continue
        clear[y,x]=True
        selected.append(i)
        if len(selected)>=180:break
    if len(selected)<4:return v._empty()
    lon,lat,z=lon[selected],lat[selected],z[selected]
    u=v._hash01((lon*1e6).astype(int),(lat*1e6).astype(int),663).astype(np.float32)
    group=np.where((z==NORTH)&(u<.64),v.G_BIRCH,v.G_POPLAR).astype(np.uint8)
    return v.Items(lon,lat,8+5*u,np.full_like(u,1.86),np.full(len(u),v.KIND_TREE,np.uint8),
                   group,u*.16,360*u,np.ones_like(u))

def harvest(chm,bounds,lc,blocked,existing):
    """Small harvest groups on continuous WorldCover crops where field polygons are absent."""
    import vegetation as v
    if lc is None or not np.any(lc.data==v.WC['crop']):return v._empty()
    west,south,east,north=bounds
    left,bottom=v._to3857(west,south)
    right,top=v._to3857(east,north)
    # World-fixed 295 m Mercator lattice. Keep only some clusters, with five staggered bales each.
    size=295.
    x,y=np.meshgrid(np.arange(np.floor(left/size)-1,np.ceil(right/size)+1),
                    np.arange(np.floor(bottom/size)-1,np.ceil(top/size)+1))
    gx,gy=x.ravel().astype(int),y.ravel().astype(int)
    live=v._hash01(gx,gy,136)<.28
    gx,gy=gx[live],gy[live]
    if not len(gx):return v._empty()
    x=(gx+.2+.6*v._hash01(gx,gy,137))*size
    y=(gy+.2+.6*v._hash01(gx,gy,138))*size
    angle=v._hash01(gx//5,gy//5,139)*np.pi
    h=np.arange(-2,3)
    along=h*45.
    across=(h%2)*29.
    px=(x[:,None]+np.outer(np.cos(angle),along)-np.outer(np.sin(angle),across)).ravel()
    py=(y[:,None]+np.outer(np.sin(angle),along)+np.outer(np.cos(angle),across)).ravel()
    lon,lat=v._to4326(px,py)
    keep=(lon>=west)&(lon<east)&(lat>south)&(lat<=north)
    keep&=np.isin(profiles(lat,lon),[NORTH,STEPPE])
    for dx,dy in ((0,0),(19,0),(-19,0),(0,19),(0,-19)):
        keep&=lc.sample(*v._to4326(px+dx,py+dy))==v.WC['crop']
    if not keep.any():return v._empty()
    avoid=blocked.copy()
    for it in existing:
        if not len(it):continue
        r,c=pixels(chm,*v._to3857(it.lon,it.lat))
        ok=(r>=0)&(c>=0)&(r<len(avoid))&(c<avoid.shape[1])
        avoid[r[ok],c[ok]]=True
    r,c=pixels(chm,px,py)
    pad=int(np.ceil(6./(min(chm.dx,chm.dy)*np.cos(np.radians(north)))))
    for i in np.flatnonzero(keep):
        y,x=r[i],c[i]
        if (x<pad or y<pad or y+pad>=len(avoid) or x+pad>=avoid.shape[1] or
                avoid[y-pad:y+pad+1,x-pad:x+pad+1].any()):keep[i]=False
    keep&=np.repeat(keep.reshape(-1,5).sum(1)>=3,5)
    ids=np.flatnonzero(keep)[:90]
    n=len(ids)
    if not n:return v._empty()
    u=v._hash01(px[ids].astype(int),py[ids].astype(int),140).astype(np.float32)
    yaw=np.degrees(np.repeat(angle,5)[ids]).astype(np.float32)+u*9
    return v.Items(lon[ids],lat[ids],v.BALE_H_M*(.95+.2*u),np.full(n,.8,np.float32),
                   np.full(n,v.KIND_BUSH,np.uint8),np.full(n,v.G_STRAW_N,np.uint8),u*.16,yaw,np.ones_like(u))

def landscape(bounds,lu,chm,blocked,paved,road,orchard,vines,lc,tree,scatter,edge,planted,hedges,rows,bales):
    import vegetation as v
    undergrowth(scatter,lc)
    undergrowth(edge,lc)
    # Keep native furrows and seasonal bale placement. Lower the shrub rows on open grain fields.
    if len(hedges):
        z=profiles(hedges.lat,hedges.lon)
        grain=np.isin(z,[STEPPE,NORTH])
        hedges.height[grain]*=.57
        hedges.scale[grain]*=.78
        hedges.rank[grain]*=.72
    if len(planted):
        z=profiles(planted.lat,planted.lon)
        south=(z==FOOTHILL)|(z==DESERT)
        planted.group[south]=v.G_DECIDUOUS
        planted.height[south]=3.6+1.35*chance(planted,714)[south]
        planted.radius[south]=1.75
    if lu is not None and road.any():
        classes=getattr(lu,'attrs',{}).get('class')
        if lc is not None and hasattr(lc,'data') and (classes is None or not np.any(np.asarray(classes)=='farmland')):
            harvest_rows=harvest(chm,bounds,lc,blocked|paved|road|orchard|vines,(tree,planted,bales,rows))
            if len(harvest_rows):bales=v._concat(bales,harvest_rows)
        extra=shelterbelts(lu,chm,bounds,blocked|paved|road,orchard,vines,lc,(tree,planted,bales,rows))
        if len(extra):
            used=np.zeros_like(road)
            r,c=pixels(chm,*v._to3857(extra.lon,extra.lat))
            used[r,c]=True
            if len(hedges):
                radius=2./(min(chm.dx,chm.dy)*np.cos(np.radians((bounds[1]+bounds[3])/2)))
                hedges=hedges.take(~sample(chm,v._dilate(used,int(np.ceil(radius))),hedges))
            planted=v._concat(planted,extra)
    return tree,scatter,edge,planted,hedges,rows,bales
