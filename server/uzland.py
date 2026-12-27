"""Uzbek terrain and vegetation on native terrain pixels and canopy cells."""
from functools import lru_cache
from pathlib import Path
import gzip,json,base64
import numpy as np
import aral,kgland
from amland import pixels,sample
from kzland import patches,chance,shelterbelts

@lru_cache(1)
def data():
    return json.loads(gzip.decompress((Path(__file__).parent/'data/uz_land.bin').read_bytes()))

@lru_cache(None)
def edges(key):
    packed=base64.b64decode(data()['layers'][key])
    return np.cumsum(np.frombuffer(packed,dtype='<u4'),dtype=np.uint64)

def mapped(key,y,x):
    # Each row contains sorted start and end transitions. Use unsigned keys to
    # avoid NumPy copying the entire index to a wider dtype for each lookup.
    r=np.rint((y-36)*6400).astype(np.int64)
    c=np.rint((x-55)*5000).astype(np.int64)
    q=(r*100000+c).astype(np.uint64)
    return (r>=0)&(r<64000)&(c>=0)&(c<96000)&(np.searchsorted(edges(key),q,'right')%2==1)

def inside(y,x):return kgland.inside(y,x,'UZ')

def capital(y,x):
    return ((y-41.303)/.173)**2+((x-69.275)/.244)**2<1

def highlands(y,x,h):
    return ((x>69.35)|((x>66.4)&(y<40.2)))&(h>1220)

def irrigated(y,x):
    return mapped('wet',y,x)|mapped('fruit',y,x)|mapped('grape',y,x)|mapped('cotton',y,x)|mapped('other',y,x)

def paint(idx,keep,frame):
    import surface as s
    y,x=keep['lat'],keep['lon']
    if not np.size(y) or y.max()<37 or y.min()>45.7 or x.max()<55.9 or x.min()>73.25:return idx
    base=aral.paint(idx,keep)
    if 'u' not in keep or base.size!=y.size or keep['u'].size!=y.size:return base
    ids=np.flatnonzero(np.isin(base,[s.GRASS,s.DRYGRASS,s.LOOSE,s.DUSTY,s.SAND,s.BUSH]))
    if not len(ids):return base
    y,x=y.ravel()[ids],x.ravel()[ids]
    mask=inside(y,x)
    if not mask.any():return base
    ids=ids[mask];y,x=y[mask],x[mask]
    # Recover altitude from the existing tangent plane rather than a second DEM sample.
    a,a0=np.radians(y),np.radians(frame.lat0)
    tilt=np.sin(a)*np.sin(a0)+np.cos(a)*np.cos(a0)*np.cos(np.radians(x-frame.lon0))
    h=(keep['u'].ravel()[ids]-frame.geodetic_to_enu(y,x,0.)[2])/tilt
    m=base.ravel()[ids].copy()
    n=patches(y,x)
    bed,sand=aral.masks(y,x)
    salt=bed|mapped('saline',y,x)
    wet=irrigated(y,x)&~salt
    mountains=highlands(y,x,h+82*n)
    dry=~(wet|salt|mountains|capital(y,x))
    # Leave the native forest, crop and urban classes alone. Only weather the
    # open ground between cultivated plots and the surrounding hills.
    grass=np.isin(m,[s.GRASS,s.DRYGRASS,s.BUSH])
    oasis=(x<65.45)&(y<40.73)&(y>38.85)
    hills=dry&~sand&((y<39.2)|((x>65.45)&(x<68.65)&(y<40.5))|(h>790))
    m[hills&grass&(n<1.12)]=s.DRYGRASS
    m[hills&(n< -1.34)]=s.DUSTY
    m[hills&(h>760)&(n>1.64)]=s.ROCK
    m[dry&oasis&(n<-.43)]=s.SAND
    m[dry&oasis&(n>=-.43)&(n<.21)]=s.DUSTY
    m[dry&oasis&grass&(n>=.21)&(n<1.34)]=s.DRYGRASS
    m[dry&sand&(n>1.63)]=s.ROCK
    m[salt]=np.where(n[salt]<.54,s.DUSTY,s.SAND)
    m[mountains]=np.where(n[mountains]<-.87,s.DRYGRASS,s.GRASS)
    crest=h+134*n
    m[mountains&((crest>3270)|(n>1.28))]=s.ROCK
    m[mountains&(crest>3080)&(crest<=3270)&(n<.48)]=s.LOOSE
    m[wet&(h<2910)]=s.GRASS
    m[mapped('park',y,x)&~salt]=s.LAWN
    m[mapped('rock',y,x)]=s.ROCK
    out=np.array(base,copy=True)
    valid=np.isfinite(h)&~mapped('works',y,x)
    out.flat[ids[valid]]=m[valid]
    return out

def canopy(tree,cls,code,water,heights):
    import vegetation as v
    if not len(tree):return
    free=np.isin(tree.group,[v.G_DECIDUOUS,v.G_OAK_WEST,v.G_CONIFER,v.G_PINE_WEST,v.G_SHRUB,v.G_DESERT_SHRUB])
    if code is not None:free&=~v._leaf_typed(code)
    i=np.flatnonzero(free&inside(tree.lat,tree.lon))
    if not len(i):return
    y,x=tree.lat[i],tree.lon[i]
    h=heights(y,x) if heights else None
    if h is None:h=np.full(len(i),np.nan)
    u=chance(tree,911)[i]
    wet=water[i]|mapped('wet',y,x)
    town=capital(y,x)|mapped('park',y,x)
    tall=tree.kind[i]==v.KIND_TREE
    high=highlands(y,x,h)
    dry=~(wet|town|high)
    juniper=high&~wet&(h<3040)&np.isin(cls[i],[10,20,30])&(u<.69+.15*patches(y,x))
    juniper|=mapped('juniper',y,x)
    tree.group[i[juniper]]=v.G_JUNIPER
    tree.height[i[juniper]]=np.clip(tree.height[i[juniper]],1.6,9.5)
    tree.rank[i[juniper]]*=.71
    urban=i[town&tall&(u<.67)]
    tree.group[urban]=v.G_OAK_WEST
    tree.rank[urban]*=.61
    river=i[wet&~town&tall&~high&(u<.67)]
    tree.group[river]=v.G_POPLAR
    tree.rank[river]*=.6
    scrub=i[dry&~tall&np.isin(cls[i],[20,30,60])]
    tree.group[scrub]=v.G_DESERT_SHRUB
    tree.scale[scrub]*=.76

def scatter(part,lc,water,heights,seed):
    import vegetation as v
    if not len(part):return part
    ids=np.flatnonzero(inside(part.lat,part.lon))
    if not len(ids):return part
    y,x=part.lat[ids],part.lon[ids]
    bed,sand=aral.masks(y,x)
    wet=water[ids]|irrigated(y,x)
    salt=bed|mapped('saline',y,x)
    park=mapped('park',y,x)
    dry=(sand|((x<65.45)&(y<40.73))|(y<39.18))&~wet&~park
    u=chance(part,seed)[ids]
    rock=part.kind[ids]==v.KIND_ROCK
    if heights and np.any(x>66.4):
        h=heights(y,x)
        if h is not None:
            mountains=highlands(y,x,h)
            dry&=~mountains
            scrub=mountains&~rock&~wet&(h<2930)
            part.group[ids[scrub]]=v.G_JUNIPER
            part.group[ids[rock&mountains]]=v.G_ROCK
    part.group[ids[dry&rock]]=v.G_DESERT_ROCK
    bush=ids[(dry|salt)&~rock]
    part.kind[bush]=v.KIND_BUSH
    part.group[bush]=v.G_DESERT_SHRUB
    part.height[bush]=.38+.94*chance(part,seed+7)[bush]
    part.radius[bush]=part.height[bush]*.72
    keep=np.ones(len(part),bool)
    rate=np.where(salt,.034,np.where(dry&sand,.20,np.where(dry,.52,1.)))
    keep[ids]=(u<rate)&~mapped('works',y,x)&~mapped('channel',y,x)&~(park&(rock|(u>.16)))
    return part.take(keep)

class Vines:
    """Supply mapped vineyard outlines missing from the engine's land-use layer."""
    def __init__(self,plots):
        self.ids=[r[0] for r in plots];self.plots=plots
        self.kind=np.full(len(plots),3)
        self.attrs={'class':np.full(len(plots),'vineyard')}
    def parts(self,i):return [[self.plots[i][1]]]
    def __len__(self):return len(self.ids)

@lru_cache(1)
def vineyards():
    result=[]
    for fid,pts in data()['vineyards']:
        p=np.asarray(pts)
        if not inside(p[:,1],p[:,0]).all():continue
        result.append((fid,p,p.min(0),p.max(0)))
    return result

def add_vines(bounds,chm,busy,orchard,vines,heights,rows):
    import vegetation as v
    w,s,e,n=bounds
    fields=[r for r in vineyards() if r[2][0]<e and r[2][1]<n and r[3][0]>w and r[3][1]>s]
    if not fields:return rows
    extra=v.vineyard_items(Vines(fields),chm,busy|orchard|vines,bounds,heights)
    if not len(extra):return rows
    extra=extra.take(inside(extra.lat,extra.lon)&~mapped('works',extra.lat,extra.lon)&~mapped('channel',extra.lat,extra.lon))
    return v._concat(rows,extra) if len(extra) else rows

def groves(bounds,chm,blocked,lc,existing,heights,segments,water):
    """Sample avenue verges and a jittered world grid for parks, rivers and uplands."""
    import vegetation as v,tjland
    if not heights:return v._empty()
    west,south,east,north=bounds
    cos=np.cos(np.radians((north+south)/2))
    px=max(.1,min(chm.dx,chm.dy)*cos)
    avenue=tjland.avenues(segments,chm,px)
    X,Y=v._to3857(west,south);U,V=v._to3857(east,north)
    step=15.
    xx,yy=np.meshgrid(np.arange(np.floor(X/step),np.ceil(U/step)),
                      np.arange(np.floor(Y/step),np.ceil(V/step)))
    xx,yy=xx.ravel().astype(int),yy.ravel().astype(int)
    grid=np.column_stack((step*xx+10*v._hash01(xx,yy,917),step*yy+10*v._hash01(xx,yy,918)))
    pts=np.vstack((avenue,grid))
    if not len(pts):return v._empty()
    x,y=v._to4326(*pts.T)
    r,c=pixels(chm,*pts.T)
    pad=int(np.ceil(3.65/px))
    ok=(x>=west)&(x<east)&(y>south)&(y<=north)&(r>=pad)&(r<blocked.shape[0]-pad)&(c>=pad)&(c<blocked.shape[1]-pad)
    i=np.flatnonzero(ok&inside(y,x))
    if not len(i):return v._empty()
    i=i[~(blocked[r[i],c[i]]|mapped('channel',y[i],x[i])|mapped('works',y[i],x[i])|
          mapped('grape',y[i],x[i])|mapped('fruit',y[i],x[i])|mapped('saline',y[i],x[i])|
          mapped('rock',y[i],x[i]))]
    if not len(i):return v._empty()
    lat,lon=y[i],x[i]
    cover=lc.sample(lon,lat)
    soil=np.isin(cover,[10,20,30])
    street=i<len(avenue)
    wet=water[r[i],c[i]]|mapped('wet',lat,lon)
    park=mapped('park',lat,lon)&soil
    town=capital(lat,lon)
    valley=((lon>=70.47)&(lat<41.73))|((lat<40.4)&(lon>65.84)&(lon<68.35))|((lon<62.45)&(lat<43.25))
    n=patches(lat,lon)
    u=v._hash01((lon*1e6).astype(int),(lat*1e6).astype(int),919).astype('f')
    # Crop verges may take one poplar line. Avoid planting across the field itself.
    road=street&((cover==40)|((cover==30)&(wet|valley|town)))
    riparian=~street&wet&soil&(n>-.56)
    woods=~street&~wet&~park&soil&(lon>66.4)&(n>.11)&(u<.45)
    possible=road|park|riparian|woods
    if not possible.any():return v._empty()
    i=i[possible];lat,lon=y[i],x[i]
    h=heights(np.r_[lat,lat+.000045,lat],np.r_[lon,lon,lon+.000045/cos])
    if h is None:return v._empty()
    h=np.asarray(h).reshape(3,-1)
    upland=woods[possible]&highlands(lat,lon,h[0])&(h[0]<2860)
    park=park[possible]
    waterline=riparian[possible]&(h[0]<2130)
    street=road[possible]&(h[0]<1770)
    viable=(upland|waterline|street|park)&np.isfinite(h).all(0)&(np.ptp(h,0)<np.where(upland,2.5,1.38))
    if not viable.any():return v._empty()
    clear=blocked.copy()
    for p in existing:
        if not len(p):continue
        j,l=pixels(chm,*v._to3857(p.lon,p.lat))
        valid=(j>=0)&(l>=0)&(j<len(clear))&(l<clear.shape[1])
        clear[j[valid],l[valid]]=True
    selected=[]
    # Spread the budget around the cell before reaching the cap.
    score=np.where(street,0.,np.where(park,1.,2.))+u[possible]
    for j in np.argsort(score):
        if not viable[j]:continue
        R,C=r[i[j]],c[i[j]]
        if clear[R-pad:R+pad+1,C-pad:C+pad+1].any():continue
        clear[R,C]=True
        selected.append(j)
        if len(selected)>=190:break
    if not selected:return v._empty()
    z=np.asarray(selected)
    rand=u[possible][z]
    elm=park[z]|(street[z]&town[possible][z])
    poplar=~elm&(street[z]|(waterline[z]&(rand<.54)))
    group=np.select([upland[z],poplar,elm&(rand<.51)],
                    [v.G_JUNIPER,v.G_POPLAR,v.G_OAK_WEST],default=v.G_DECIDUOUS).astype('B')
    height=np.select([upland[z],poplar,elm],[3.8+7*rand,11+6*rand,9+6*rand],default=6+5*rand)
    return v.Items(lon[z],lat[z],height.astype('f'),np.where(poplar,1.62,2.48).astype('f'),
                   np.full(len(z),v.KIND_TREE,'B'),group,rand*.21,360*rand,np.ones_like(rand))

def landscape(bounds,lu,chm,blocked,paved,road,orchard,vines,lc,
              tree,scatter0,edge,planted,hedges,rows,bales,heights,water,segments,extra):
    import vegetation as v
    if lc is None:return planted,rows,scatter0,edge,bales
    busy=blocked|road|paved
    scatter0=scatter(scatter0,lc,sample(chm,water,scatter0),heights,921)
    edge=scatter(edge,lc,sample(chm,water,edge),heights,922)
    if len(bales):
        y,x=bales.lat,bales.lon
        bales=bales.take(~(inside(y,x)&(mapped('grape',y,x)|mapped('cotton',y,x)|mapped('fruit',y,x))))
    if not heights:return planted,rows,scatter0,edge,bales
    rows=add_vines(bounds,chm,busy,orchard,vines,heights,rows)
    def fields(y,x,cover):
        ok=inside(y,x)&np.isin(cover,[30,40])&~(mapped('works',y,x)|mapped('channel',y,x)|mapped('grape',y,x))
        if ok.any():
            h=heights(y[ok],x[ok])
            ok[ok]=False if h is None else np.isfinite(h)&(h<1890)
        return ok
    existing=(tree,scatter0,edge,planted,hedges,rows,bales,*extra)
    belts=shelterbelts(lu,chm,bounds,busy,orchard,vines,lc,existing,field_mask=fields)
    new=groves(bounds,chm,busy|orchard|vines,lc,(*existing,belts),heights,segments,water)
    for p in (belts,new):
        if len(p):planted=v._concat(planted,p)
    return planted,rows,scatter0,edge,bales

def field_edges(part):
    # Remove generic field meshes that would interleave with vine trellises,
    # known cotton or a mapped industrial yard.
    if not len(part):return part
    y,x=part.lat,part.lon
    omit=inside(y,x)&(mapped('grape',y,x)|mapped('cotton',y,x)|mapped('works',y,x)|mapped('channel',y,x))
    return part.take(~omit) if omit.any() else part

def scatter_rates(lon,lat,cls,free,u,pb,pr):
    # Use the native scatter candidates, retaining its road, deck and town masks.
    i=np.flatnonzero(free&(u<.11)&np.isin(cls,[30,60]))
    if not len(i):return
    y,x=lat[i],lon[i]
    bed,sand=aral.masks(y,x)
    desert=i[(sand|bed)&~mapped('wet',y,x)]
    pb[desert]=.074
    pr[desert]=.019
