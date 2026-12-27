"""Kyrgyz grassland, woodland and farm edges on the native terrain and vegetation grids."""
import numpy as np
import climate, fast, russian
from kzland import patches, chance, shelterbelts
from amland import pixels, sample

VALLEY, DRY, UPLAND, ALPINE, WALNUT, HIGH = range(1,7)


def _country(y,x,code='KG'):
    borders=russian.borders()
    ids=fast._ef.country_index(borders.path,np.ascontiguousarray(y,np.float64).ravel(),
                               np.ascontiguousarray(x,np.float64).ravel())
    return (np.asarray(ids)==borders.codes.index(code)).reshape(y.shape)


def inside(y,x,code='KG'):
    # A native polygon lookup per metre takes seconds on a 1 km terrain block.
    # Probe a padded lattice, then resolve every individual point near mixed cells.
    if y.size<2048 or np.ptp(y)>.06 or np.ptp(x)>.09:return _country(y,x,code)
    y0,x0=float(y.min()),float(x.min())
    sy,sx=.0009,.0012
    ny,nx=int(np.ptp(y)/sy)+1,int(np.ptp(x)/sx)+1
    grid=_country(*np.meshgrid(y0+sy*np.arange(-2,ny+3),x0+sx*np.arange(-2,nx+3),indexing='ij'),code=code)
    if grid.all() or not grid.any():return np.full(y.shape,grid.all(),bool)
    cells=np.lib.stride_tricks.sliding_window_view(grid,(6,6))
    row=((y-y0)/sy).astype(int)
    col=((x-x0)/sx).astype(int)
    out=cells.all(axis=(-2,-1))[row,col]
    boundary=cells.any(axis=(-2,-1))[row,col]&~out
    if boundary.any():out[boundary]=_country(y[boundary],x[boundary],code)
    return out


def profiles(y,x,h=None,*,checked=False):
    """Overlapping elevation bands. A profile only changes suitable land cover within it."""
    y,x=np.broadcast_arrays(y,x)
    valid=np.ones(y.shape,bool) if checked else inside(y,x)
    if not valid.any():return np.zeros(y.shape,np.uint8)
    # Warp only climate, never the country or the location of an observed tree.
    a=y+.014*np.sin(43*x-17*y)+.006*np.sin(130*y)
    b=x+.019*np.sin(32*y+19*x)+.008*np.cos(138*x)
    kop=climate.koppen_many(a,b)
    nuts=((a-41.32)/.145)**2+((b-72.93)/.23)**2<1
    arid=((kop>=4)&(kop<=7))|((a>42.12)&(a<42.64)&(b>75.65)&(b<76.81))
    # With DEM disabled use climate priors, without interpreting a missing height as sea level.
    fallback=np.select([nuts,arid,kop>=29,kop>=17],[1650.,1200.,3030.,1470.],default=900.)
    elevation=fallback if h is None else np.where(np.isfinite(h),h,fallback)
    belt=elevation+78*np.sin(a*36+b*19)+43*np.cos(b*54-a*65)
    dry=arid&(belt<2620)
    walnut=nuts&(belt>950)&(belt<2260)
    return np.where(valid,np.select([walnut,belt>=3760,belt>=2780,dry,belt>=1660],
                    [WALNUT,HIGH,ALPINE,DRY,UPLAND],default=VALLEY),0).astype(np.uint8)


def paint(idx,keep,frame):
    import surface as s
    lat,lon=keep['lat'],keep['lon']
    if (not np.size(lat) or np.max(lat)<39.1 or np.min(lat)>43.3 or
            np.max(lon)<69.1 or np.min(lon)>80.4 or 'u' not in keep):return idx
    base=np.asarray(idx)
    ids=np.flatnonzero(np.isin(base,[s.GRASS,s.DRYGRASS,s.DUSTY,s.LOOSE]))
    if not len(ids) or base.size!=np.size(lat) or np.size(keep['u'])!=base.size:return idx
    y,x=lat.ravel()[ids],lon.ravel()[ids]
    # 'u' is relative to the anchor's tangent plane. Correct its offset and tilt,
    # using the existing height grid even on cached blocks. No second DEM fetch.
    zero=frame.geodetic_to_enu(y,x,0.)[2]
    a=np.radians(y)
    a0=np.radians(frame.lat0)
    tilt=np.sin(a)*np.sin(a0)+np.cos(a)*np.cos(a0)*np.cos(np.radians(x-frame.lon0))
    h=(keep['u'].ravel()[ids]-zero)/tilt
    z=profiles(y,x,h)
    if not z.any():return idx
    m=base.ravel()[ids]
    n=patches(y,x)
    grass=(m==s.GRASS)|(m==s.DRYGRASS)
    bare=m==s.LOOSE
    dry=z==DRY
    m[dry&grass]=np.where(n[dry&grass]<-.86,s.DUSTY,s.DRYGRASS)
    m[dry&grass&(n>1.6)]=s.GRASS
    m[dry&bare&(n>1.08)]=s.ROCK
    m[dry&bare&(n<-.74)]=s.DUSTY
    meadow=grass&((z==UPLAND)|(z==ALPINE)|(z==WALNUT))
    m[meadow]=np.where(n[meadow]<-.93,s.DRYGRASS,s.GRASS)
    m[(z==ALPINE)&grass&(n< -1.85)]=s.DUSTY
    m[bare&((z==ALPINE)|(z==HIGH))&(n>-.18)]=s.ROCK
    m[(z==HIGH)&grass&(n<.72)]=s.DRYGRASS
    out=base.copy()
    out.flat[ids]=m
    return out


def canopy(tree,cls,code,wet,heights):
    """Restyle existing crowns in place before distant groups and orchard exclusions."""
    import vegetation as v
    if not len(tree):return
    free=np.isin(tree.group,[v.G_DECIDUOUS,v.G_CONIFER,v.G_PINE_WEST,v.G_OAK_WEST,v.G_SHRUB,v.G_DESERT_SHRUB])
    if code is not None:free&=~v._leaf_typed(code)
    use=np.flatnonzero(free&np.isin(cls,[10,20,30,60])&inside(tree.lat,tree.lon))
    if not len(use):return
    y,x=tree.lat[use],tree.lon[use]
    h=heights(y,x) if heights else None
    z=profiles(y,x,h,checked=True)
    n=patches(y,x)
    u=chance(tree,817)[use]
    single=tree.kind[use]==v.KIND_TREE
    woods=single&(cls[use]==v.WC['tree'])
    nuts=woods&(z==WALNUT)
    # The game's broad oak silhouette stands in for mature walnut among smaller fruit trees.
    mature=use[nuts&(u<.71+.13*n)]
    tree.group[use[nuts]]=v.G_DECIDUOUS
    tree.group[mature]=v.G_OAK_WEST
    tree.rank[use[nuts]]*=.62
    belt=woods&~wet[use]&np.isin(z,[UPLAND,ALPINE])
    elev=2180. if h is None else np.where(np.isfinite(h),h,2180.)
    share=np.clip(np.minimum((elev-1460)/430,(3120-elev)/450),0.,1.)
    # A stronger eastern spruce belt, broken up into stands rather than per-tree salt and pepper.
    fir=belt&(u<np.clip(share*(np.where((x>75.)|(y>42.),.92,.62)+.12*n),0.,.98))
    tree.group[use[fir]]=v.G_FIR
    tree.rank[use[fir]]*=.67
    river=single&wet[use]&np.isin(z,[VALLEY,DRY])&(u<.6)
    tree.group[use[river]]=v.G_POPLAR
    scrub=use[(tree.kind[use]==v.KIND_BUSH)&(z==DRY)&~wet[use]&(cls[use]!=v.WC['tree'])]
    tree.group[scrub]=v.G_DESERT_SHRUB
    tree.scale[scrub]*=.73


def scatter_rates(lon,lat,cls,free,u,pb,pr):
    # Preserve native blocking, sand, snow and slope tests. Rates sum to less than .48.
    i=np.flatnonzero(free&(u<.48)&np.isin(cls,[10,20,30,60]))
    if not len(i):return
    y,x=lat[i],lon[i]
    z=profiles(y,x)
    if not z.any():return
    n=patches(y,x)
    cover=cls[i]
    for where,bush,rock in (
            ((z==WALNUT)&(cover==10),.405,.008),
            ((z!=0)&(cover==30),.006,.004),
            ((z==DRY)&(cover==30),.011,.003),
            ((z==DRY)&(cover==20),.048,.013),
            ((z==DRY)&(cover==60),.003,.034),
            (((z==UPLAND)|(z==ALPINE))&(cover==10),.32,.022),
            ((z==ALPINE)&(cover==20),.056,.028)):
        factor=np.clip(.86+.49*n[where],.16,1.8) if bush<.1 else 1.
        pb[i[where]]=bush*factor
        pr[i[where]]=rock*factor


def landscape(bounds,lu,chm,blocked,paved,road,orchard,vines,lc,
              tree,scatter,edge,planted,hedges,rows,bales,heights,near_water):
    import vegetation as v
    for part in (scatter,edge):
        if not len(part) or lc is None:continue
        cover=lc.sample(part.lon,part.lat)
        i=np.flatnonzero(np.isin(cover,[20,30,60])&inside(part.lat,part.lon)&~sample(chm,near_water,part))
        if not len(i):continue
        y,x=part.lat[i],part.lon[i]
        z=profiles(y,x,heights(y,x) if heights else None,checked=True)
        bush=part.kind[i]==v.KIND_BUSH
        part.group[i[(z==DRY)&bush]]=v.G_DESERT_SHRUB
        part.group[i[(z==DRY)&~bush]]=v.G_DESERT_ROCK
        part.scale[i[z==DRY]]*=.68
        part.scale[i[bush&((z==ALPINE)|(z==HIGH))]]*=.45
    if len(planted):
        mask=inside(planted.lat,planted.lon)
        planted.group[mask]=v.G_DECIDUOUS
        planted.height[mask]=3.4+1.7*chance(planted,818)[mask]
        planted.radius[mask]=1.8
    if len(hedges):
        hedges.height[inside(hedges.lat,hedges.lon)]*=.66
    if lu is None or lc is None:return planted,hedges

    def irrigated(y,x,cover):
        crop=(cover==v.WC['crop'])&inside(y,x)
        if crop.any() and heights:
            h=heights(y[crop],x[crop])
            if h is not None:crop[crop]=np.isfinite(h)&(h<2150.)
        return crop

    # Add short poplar rows only where a farmland polygon and a crop raster agree.
    extra=shelterbelts(lu,chm,bounds,blocked|paved|road,orchard,vines,lc,
                       (tree,planted,rows,bales,scatter,edge),field_mask=irrigated)
    if len(extra):
        if len(hedges):
            occupied=np.zeros_like(road)
            occupied[pixels(chm,*v._to3857(extra.lon,extra.lat))]=True
            pad=int(np.ceil(2.5/(min(chm.dx,chm.dy)*np.cos(np.radians(bounds[3])))))
            hedges=hedges.take(~(inside(hedges.lat,hedges.lon)&sample(chm,v._dilate(occupied,pad),hedges)))
        planted=v._concat(planted,extra)
    return planted,hedges
