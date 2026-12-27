"""Tajik valley floors, high desert and planted rows on BeamNG.Earth's native layers."""
from functools import lru_cache
from pathlib import Path
import gzip,json,base64
import numpy as np
import kgland,pamirland
from amland import pixels,sample
from kzland import patches,chance,shelterbelts


@lru_cache(1)
def data():
    d=json.loads(gzip.decompress((Path(__file__).parent/'data/tj_land.bin').read_bytes()))
    d['banks']=np.cumsum(np.frombuffer(base64.b64decode(d.pop('deltas')),dtype='<i4'),dtype=np.int32)
    d['crops']=[(tag,np.asarray(p),np.min(p,0),np.max(p,0)) for tag,p in d['crops']]
    return d


def banks(y,x):
    r=np.rint((y-36.5)*4000).astype(np.int32)
    c=np.rint((x-67)*3200).astype(np.int32)
    return (c>=0)&(c<26880)&(np.searchsorted(data()['banks'],r*30000+c,'right')%2!=0)


def inside(y,x):
    return kgland.inside(y,x,'TJ')


def paint(idx,keep,frame):
    import surface as s
    lat,lon=keep['lat'],keep['lon']
    if (not np.size(lat) or np.max(lat)<36.5 or np.min(lat)>41.2 or
            np.max(lon)<67.2 or np.min(lon)>75.3):return idx
    base=pamirland.paint(idx,keep)
    if 'u' not in keep or np.size(base)!=lat.size or keep['u'].size!=lat.size:return base
    ids=np.flatnonzero(np.isin(base,[s.GRASS,s.DRYGRASS,s.DUSTY,s.LOOSE]))
    if not len(ids):return base
    ids=ids[inside(lat.ravel()[ids],lon.ravel()[ids])]
    if not len(ids):return base
    y,x=lat.ravel()[ids],lon.ravel()[ids]
    a,a0=np.radians(y),np.radians(frame.lat0)
    tilt=np.sin(a)*np.sin(a0)+np.cos(a)*np.cos(a0)*np.cos(np.radians(x-frame.lon0))
    h=(keep['u'].ravel()[ids]-frame.geodetic_to_enu(y,x,0.)[2])/tilt
    m=np.asarray(base).ravel()[ids]
    n=patches(y,x)
    west,east=pamirland.masks(y,x)
    high=(h+105*n>3550)|east
    grass=(m==s.GRASS)|(m==s.DRYGRASS)
    # Keep western village pockets. Leave glaciers, mapped rocks, crops and urban surfaces alone.
    dry=grass&~west&~high&(h<1530+125*n)
    m[dry&(n<.94)]=s.DRYGRASS
    m[dry&(n< -1.52)]=s.DUSTY
    m[high&grass&(n<.84)]=s.DUSTY
    m[high&grass&(n>=.84)]=s.DRYGRASS
    m[high&((m==s.LOOSE)|(m==s.DUSTY))&(n<-.64)]=s.ROCK
    # Slightly feather the 28 m waterway lookup on the world grid.
    wet=~high&(h<3060+n*90)&banks(y+n*.000083,x+n*.000116)
    m[wet&(grass|((m==s.DUSTY)&(n>-.78)))]=s.GRASS
    out=np.array(base,copy=True)
    out.flat[ids]=m
    return out


def canopy(tree,cls,code,wet,heights):
    import vegetation as v
    if not len(tree):return
    free=np.isin(tree.group,[v.G_DECIDUOUS,v.G_OAK_WEST,v.G_SHRUB,v.G_DESERT_SHRUB])
    if code is not None:free&=~v._leaf_typed(code)
    i=np.flatnonzero(free&inside(tree.lat,tree.lon))
    if not len(i):return
    y,x=tree.lat[i],tree.lon[i]
    h=heights(y,x) if heights else None
    river=(wet[i]|banks(y,x))&~pamirland.masks(y,x)[1]
    if h is not None:river&=h<2950
    woods=river&(tree.kind[i]==v.KIND_TREE)
    tree.group[i[woods]]=v.G_DECIDUOUS
    tree.group[i[woods&(chance(tree,801)[i]<.48)]]=v.G_POPLAR
    tree.rank[i[woods]]*=.67
    scrub=i[~river&(tree.kind[i]==v.KIND_BUSH)&np.isin(cls[i],[20,30,60])]
    tree.group[scrub]=v.G_DESERT_SHRUB


def fruit(part):
    import vegetation as v,rusigns
    if not len(part):return
    i=np.flatnonzero(inside(part.lat,part.lon))
    if not len(i):return
    y,x=part.lat[i],part.lon[i]
    # Keep the engine's orchard spacing. Short stone fruit, taller pome fruit, broad nut trees.
    base=np.where(patches(y,x)>.15,4.35,3.38)
    part.group[i]=v.G_DECIDUOUS
    for tag,ring,lo,hi in data()['crops']:
        hit=np.flatnonzero((x>=lo[0])&(x<=hi[0])&(y>=lo[1])&(y<=hi[1]))
        if not len(hit):continue
        hit=hit[[rusigns.in_ring((x[j],y[j]),ring) for j in hit]]
        if tag=='walnut_trees':
            part.group[i[hit]]=v.G_OAK_WEST
            base[hit]=5.9
        elif tag.endswith('_trees'):base[hit]=4.45 if tag=='apple_trees' else 3.3
    part.height[i]=base+1.05*(chance(part,802)[i]-.5)
    part.radius[i]=np.minimum(2.45,base*.47)


def avenues(segments,chm,k):
    """Road segments from the engine in canopy pixels, already padded for drawn lane widths."""
    out=[]
    for lines,widths in segments:
        lines=np.asarray(lines).reshape(-1,4)
        a=lines[:,:2]
        delta=lines[:,2:]-a
        length=np.linalg.norm(delta,axis=1)
        for i in np.flatnonzero(length*k>44):
            u=delta[i]/length[i]
            p=a[i]
            # Seed on the mapped segment, not on the requesting tile.
            seed=round(chm.x0+p[0]*chm.dx)*31+round(chm.y0-p[1]*chm.dy)*17
            if seed%11>=6:continue
            side=1 if seed%2 else -1
            offsets=np.arange(10,min(length[i]*k-7,12000),8.5+seed%3)/k
            out.append(p+offsets[:,None]*u+side*np.array([-u[1],u[0]])*(widths[i]+5.1/k))
    if not out:return np.empty((0,2))
    c,r=np.vstack(out).T
    return np.column_stack((chm.x0+c*chm.dx,chm.y0-r*chm.dy))


def groves(bounds,chm,blocked,lc,existing,heights,segments,water):
    """Mixed riverbank stands and single-file poplars. Never plant on the high plateau."""
    import vegetation as v
    if not heights:return v._empty()
    west,south,east,north=bounds
    cos=np.cos(np.radians((north+south)/2))
    px=min(chm.dx,chm.dy)*cos
    a=avenues(segments,chm,px)
    X,Y=v._to3857(west,south)
    U,V=v._to3857(east,north)
    # Thin a fixed world lattice into groups along the river. Stable across map cells.
    xx,yy=np.meshgrid(np.arange(np.ceil(X/13),np.ceil(U/13)),np.arange(np.ceil(Y/13),np.ceil(V/13)))
    xx,yy=xx.ravel().astype(int),yy.ravel().astype(int)
    b=np.column_stack((13*xx+6*v._hash01(xx,yy,808),13*yy+6*v._hash01(xx,yy,809)))
    pts=np.vstack((a,b))
    if not len(pts):return v._empty()
    x,y=v._to4326(*pts.T)
    r,c=pixels(chm,*pts.T)
    pad=int(np.ceil(3.15/px))
    take=np.flatnonzero((x>=west)&(x<east)&(y>south)&(y<=north)&
        (r>=pad)&(r<blocked.shape[0]-pad)&(c>=pad)&(c<blocked.shape[1]-pad))
    if not len(take):return v._empty()
    wet=banks(y[take],x[take])|water[r[take],c[take]]
    cover=lc.sample(x[take],y[take])
    ok=np.where(take<len(a),(cover==v.WC['crop'])|((cover==30)&wet),
                wet&np.isin(cover,[20,30])&(patches(y[take],x[take])>-.3))
    take=take[ok]
    if not len(take):return v._empty()
    take=take[inside(y[take],x[take])&~pamirland.masks(y[take],x[take])[1]]
    if not len(take):return v._empty()
    # Reject steep banks, cuts and large changes of elevation across a crown.
    lat,lon=y[take],x[take]
    h=heights(np.r_[lat,lat+.000045,lat],np.r_[lon,lon,lon+.000045/cos])
    if h is None:return v._empty()
    h=np.asarray(h).reshape(3,-1)
    take=take[(np.ptp(h,0)<1.65)&(h[0]<np.where(take<len(a),2150,2800))]
    if not len(take):return v._empty()
    clear=blocked.copy()
    for p in existing:
        if not len(p):continue
        j,i=pixels(chm,*v._to3857(p.lon,p.lat))
        use=(j>=0)&(i>=0)&(j<len(clear))&(i<clear.shape[1])
        clear[j[use],i[use]]=True
    selected=[]
    for i in take:
        j,l=r[i],c[i]
        if clear[j-pad:j+pad+1,l-pad:l+pad+1].any():continue
        clear[j,l]=True
        selected.append(i)
        if len(selected)>=170:break
    if not selected:return v._empty()
    x,y=x[selected],y[selected]
    u=v._hash01((x*1e6).astype(int),(y*1e6).astype(int),803).astype('f')
    tall=(np.asarray(selected)<len(a))|(u<.48)
    group=np.where(tall,v.G_POPLAR,v.G_DECIDUOUS).astype('B')
    return v.Items(x,y,np.where(tall,11+6*u,6+4*u),np.where(tall,1.72,2.4).astype('f'),
                   np.full(len(x),v.KIND_TREE,'B'),group,u*.18,360*u,np.ones_like(u))

def landscape(bounds,lu,chm,blocked,paved,road,orchard,vines,lc,
              tree,scatter,edge,planted,hedges,rows,bales,heights,water,segments,extra):
    import vegetation as v
    fruit(planted)
    if lc is None:return planted
    for p in (scatter,edge):
        if not len(p):continue
        cover=lc.sample(p.lon,p.lat)
        i=np.flatnonzero(np.isin(cover,[20,30,60])&inside(p.lat,p.lon)&~sample(chm,water,p))
        if not len(i):continue
        y,x=p.lat[i],p.lon[i]
        dry=i[~banks(y,x)|pamirland.masks(y,x)[1]]
        scrub=dry[p.kind[dry]==v.KIND_BUSH]
        p.group[scrub]=v.G_DESERT_SHRUB
        p.scale[scrub]*=.69
        p.group[dry[p.kind[dry]==v.KIND_ROCK]]=v.G_DESERT_ROCK
    if not heights:return planted
    def fields(y,x,cover):
        ok=inside(y,x)&(cover==v.WC['crop'])&~pamirland.masks(y,x)[1]
        if ok.any():
            h=heights(y[ok],x[ok])
            ok[ok]=False if h is None else np.isfinite(h)&(h<2100)
        return ok

    busy=blocked|road|paved
    existing=(tree,scatter,edge,planted,rows,bales,*extra)
    belts=v._empty() if lu is None else shelterbelts(lu,chm,bounds,busy,orchard,vines,lc,existing,field_mask=fields)
    if len(belts):planted=v._concat(planted,belts)
    new=groves(bounds,chm,busy|orchard|vines,lc,(*existing,belts,hedges),heights,segments,water)
    return v._concat(planted,new) if len(new) else planted

def cotton(frame,jobs,features,south):
    """Select once per farm. Known other crops take priority, including overlapping orchard polygons."""
    import rusigns,tajikistan,vegetation as v
    if not any(j.kind=='crop' for j in jobs):return jobs
    ignore=set()
    avoid=list(data()['crops'])
    for f in features:
        if f is None or not len(f) or 'class' not in f.attrs:continue
        for i in np.flatnonzero(f.kind==3):
            if f.attrs['class'][i] in ('orchard','vineyard'):
                for part in f.parts(int(i)):
                    if not part or len(part[0])<3:continue
                    p=np.asarray(part[0])[:,:2]
                    avoid.append(('',p,p.min(0),p.max(0)))
            if 'crop' in f.attrs and str(f.attrs['crop'][i]).lower() not in ('none','','nan','cotton'):
                ignore.add(int(v._fid_key(f.ids[i])))
    result=[]
    for j in jobs:
        if j.kind!='crop':
            result.append(j)
            continue
        y,x,h=frame.enu_to_geodetic(*j.c,j.z)
        region=tajikistan.zone(float(y),float(x))
        rate={'Khatlon':58,'Hisor':29,'Sughd':39}.get(region,0)
        known=j.seed in ignore
        if not known:
            for _,ring,lo,hi in avoid:
                if x<lo[0]-.00006 or x>hi[0]+.00006 or y<lo[1]-.00005 or y>hi[1]+.00005:continue
                # Also exclude a strip around the boundary so a row cannot straddle the other crop.
                p=(ring-[x,y])*[84000,111000]
                d=np.roll(p,-1,axis=0)-p
                t=np.clip(-np.sum(p*d,1)/np.maximum(np.sum(d*d,1),1e-10),0,1)
                if rusigns.in_ring((x,y),ring) or np.min(np.linalg.norm(p+t[:,None]*d,axis=1))<4.3:
                    known=True
                    break
        if known:continue
        if 150<h<1000 and j.seed%100<rate:
            result.append(j._replace(kind='cotton'))
        elif not south:result.append(j)
    return result
