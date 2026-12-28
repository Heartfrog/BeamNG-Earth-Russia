"""Moldovan woodland, fruit and vineyard planting. Atlas pages use about 12 m per pixel."""
from functools import lru_cache
from pathlib import Path
import json,struct,zlib
import numpy as np
import kgland
from amland import pixels
from kzland import patches,chance

AVOID,WATER,WOOD,VINE,FRUIT,FARM,SUN,KNOWN,PARK,LAWN,CLIFF,ROCK,PRUT,NISTRU,RIVER,GAG=(1<<i for i in range(16))
FIELD=FARM|SUN|KNOWN
WET=PRUT|NISTRU|RIVER
NO_TREE=AVOID|WATER|ROCK|CLIFF|FRUIT|VINE

@lru_cache(1)
def index():
    raw=(Path(__file__).parent/'data/md_land.bin').read_bytes()
    end=4+struct.unpack_from('<I',raw)[0]
    return json.loads(raw[4:end]),memoryview(raw)[end:]

def chunk(name,key):
    idx,raw=index()
    span=idx[name].get(str(key))
    if span:return zlib.decompress(raw[slice(*span)])

@lru_cache(80)
def page(key):
    raw=chunk('pages',key)
    if raw:return np.frombuffer(raw,'<u2')

def flags(y,x):
    y,x=np.broadcast_arrays(y,x)
    out=np.zeros(y.shape,np.uint16)
    i=np.rint((y.ravel()-45)*9600).astype('i')
    j=np.rint((x.ravel()-26)*6600).astype('i')
    keys=np.where((i>=0)&(i<139*256)&(j>=0)&(j<113*256),i//256*120+j//256,-1)
    for key in np.unique(keys):
        block=page(int(key))
        if block is None:continue
        ids=np.flatnonzero(keys==key)
        out.flat[ids]=block[(i[ids]%256)*256+j[ids]%256]
    return out

def has(f,bits):return (f&bits)!=0
def inside(y,x):return kgland.inside(np.asarray(y),np.asarray(x),'MD')
def city(y,x):return ((y-47.018)/.098)**2+((x-28.845)/.145)**2<1
def codrii(y,x):return ((y-47.155)/.33)**2+((x-28.30)/.50)**2<1
def intersects(bounds):
    w,s,e,n=bounds
    return e>26.55 and w<30.22 and n>45.4 and s<48.55

@lru_cache(90)
def plots(key):
    raw=chunk('plots',key)
    result=[]
    for kind,fid,pts in json.loads(raw) if raw else ():
        p=np.asarray(pts)*1.e-6
        result.append((kind,fid,p,p.min(0),p.max(0)))
    return result

def fields(bounds,kind):
    w,s,e,n=bounds
    for row in range(int((s-45)*9600/256)-2,int((n-45)*9600/256)+3):
        for col in range(int((w-26)*6600/256)-2,int((e-26)*6600/256)+3):
            for k,fid,p,lo,hi in plots(row*120+col):
                if k!=kind or lo[0]>=e or lo[1]>=n or hi[0]<=w or hi[1]<=s:continue
                if inside(p[:,1],p[:,0]).all():yield fid,p,lo,hi

def paint(idx,keep):
    import surface as s,mdsteppe
    y,x=keep['lat'],keep['lon']
    if not y.size or idx.size!=y.size or not intersects((x.min(),y.min(),x.max(),y.max())):return idx
    out=mdsteppe.paint(idx,keep)
    ids=np.flatnonzero(np.isin(idx,[s.GRASS,s.BUSH,s.DRYGRASS,s.LOOSE]))
    if not len(ids):return out
    ids=ids[inside(y.ravel()[ids],x.ravel()[ids])]
    if not len(ids):return out
    a,b=y.ravel()[ids],x.ravel()[ids]
    f=flags(a,b)
    m=out.ravel()[ids].copy()
    m[has(f,GAG)&~has(f,WET)&(patches(a,b)<.64)]=s.DRYGRASS
    m[has(f,WET|FRUIT|VINE)]=s.GRASS
    m[has(f,FIELD)]=s.CROP
    m[has(f,WOOD)]=s.FOREST
    m[has(f,PARK|LAWN)]=s.LAWN
    m[has(f,ROCK|CLIFF)]=s.ROCK
    result=out.copy()
    result.flat[ids]=np.where(has(f,AVOID|WATER),idx.ravel()[ids],m)
    return result

def tint(rgb,frame,x0,y0,size):
    """Preserve image detail and apply light, spatially anchored colour to natural ground."""
    if not (45<frame.lat0<49 and 26<frame.lon0<31) or rgb.ndim!=3 or rgb.shape[2]!=3:return rgb
    from PIL import Image
    h,w=rgb.shape[:2]
    n=max(14,min(512,int(size/8)))
    u=(np.arange(n)+.5)*size/n
    y,x=frame.enu_to_geodetic(*np.meshgrid(x0+u,y0+size-u),0.)[:2]
    active=inside(y,x)
    if not active.any():return rgb
    f=flags(y,x)
    zone=np.select([~active|has(f,WATER|AVOID),has(f,CLIFF|ROCK),has(f,WOOD),has(f,PARK|LAWN),
                    has(f,VINE),has(f,FRUIT),has(f,KNOWN),has(f,SUN),has(f,FARM),has(f,WET),
                    has(f,GAG)|(y<46.7)],[0,1,2,3,4,5,6,7,6,8,9],default=0).astype('B')
    if not zone.any():return rgb
    lut=np.array([[0,0,0,0],[202,187,154,.46],[66,98,43,.39],[108,150,65,.29],
                  [126,145,56,.33],[91,131,51,.32],[179,164,73,.18],[225,182,32,.52],
                  [85,145,73,.38],[185,155,81,.24]],'f')
    labels=np.asarray(Image.fromarray(zone).resize((w,h),Image.Resampling.NEAREST))
    out=rgb.copy()
    for j in range(0,h,192):
        part=rgb[j:j+192]
        a=labels[j:j+192]
        r,g,b=part.astype('i').transpose(2,0,1)
        ok=(a>0)&(r>b+6)&(g>b+5)&(g>45)&(r<244)
        color=lut[a[ok]]
        # Carry the source relief shading through each field.
        tone=color[:,:3]*(.44+.004*g[ok,None])
        out[j:j+192][ok]=np.clip(part[ok]*(1-color[:,3:])+tone*color[:,3:],0,255)
    return out

def canopy(tree,code):
    import vegetation as v
    if not len(tree):return
    free=(tree.kind==v.KIND_TREE)&np.isin(tree.group,[v.G_DECIDUOUS,v.G_OAK_WEST,v.G_CONIFER,v.G_PINE_WEST])
    if code is not None:free&=~v._leaf_typed(code)
    ids=np.flatnonzero(free&inside(tree.lat,tree.lon))
    if not len(ids):return
    y,x=tree.lat[ids],tree.lon[ids]
    f=flags(y,x)
    u=chance(tree,1171)[ids]
    town=city(y,x)|has(f,PARK)
    wood=has(f,WOOD)
    oak=np.where(codrii(y,x),.71,np.where(y>47.57,.35,.46))
    selected=~has(f,NO_TREE|FIELD)&(town|wood|has(f,RIVER))
    group=np.where(u<oak,v.G_OAK_WEST,v.G_DECIDUOUS)
    group[has(f,RIVER)&~town&(u<.57)]=v.G_POPLAR
    tree.group[ids[selected]]=group[selected]
    taller=ids[selected&(town|wood)]
    tree.height[taller]=np.minimum(tree.height[taller]*1.09, np.maximum(21.,tree.height[taller]))

def groves(bounds,chm,blocked,lc,existing,heights,segments):
    """Use measured canopy gaps only. Keep plantings off masks, other trees and steep banks."""
    import vegetation as v,tjland
    if not heights or lc is None:return v._empty()
    w,s,e,n=bounds
    scale=np.cos(np.radians((s+n)/2))
    px=max(.1,min(chm.dx,chm.dy)*scale)
    road=tjland.avenues(segments,chm,px)
    X,Y=v._to3857(w,s);U,V=v._to3857(e,n)
    step=12.
    a,b=np.meshgrid(np.arange(np.floor(X/step),np.ceil(U/step)),np.arange(np.floor(Y/step),np.ceil(V/step)))
    a,b=a.ravel().astype(int),b.ravel().astype(int)
    pts=np.vstack((road,np.column_stack((step*a+8*v._hash01(a,b,1172),step*b+8*v._hash01(a,b,1173)))))
    x,y=v._to4326(*pts.T)
    r,c=pixels(chm,*pts.T)
    pad=max(1,int(np.ceil(4.3/px)))
    i=np.flatnonzero((x>=w)&(x<e)&(y>s)&(y<=n)&(r>=pad)&(c>=pad)&(r<blocked.shape[0]-pad)&(c<blocked.shape[1]-pad))
    if not len(i):return v._empty()
    i=i[~blocked[r[i],c[i]]&inside(y[i],x[i])]
    if not len(i):return v._empty()
    x,y=x[i],y[i]
    f=flags(y,x)
    cover=lc.sample(x,y)
    soil=np.isin(cover,[10,20,30])
    u=v._hash01((x*1e6).astype(int),(y*1e6).astype(int),1174).astype('f')
    street=(i<len(road))&(soil|(cover==40))
    town=city(y,x)
    # In open steppe keep whole stretches unplanted, rather than a series of isolated trees.
    street&=town|(patches(np.floor(y*310)/310,np.floor(x*240)/240)>np.where(has(f,GAG),.62,-.43))
    free=soil&~has(f,FIELD)
    forest=free&has(f,WOOD)&(u<np.where(codrii(y,x),.91,.54))
    park=free&has(f,PARK)&(u<np.where(town,.57,.32))
    bank=free&has(f,WET)&(u<np.where(has(f,RIVER),.63,.14))
    pick=np.flatnonzero(~has(f,NO_TREE)&(street|forest|park|bank))
    if not len(pick):return v._empty()
    yy,xx=y[pick],x[pick]
    h=heights(np.r_[yy,yy+.00004,yy,yy-.00004,yy],np.r_[xx,xx,xx+.00004/scale,xx,xx-.00004/scale])
    if h is None:return v._empty()
    h=np.asarray(h).reshape(5,-1)
    good=np.isfinite(h).all(0)&(np.ptp(h,0)<np.where(forest[pick],3.6,1.72))
    occupied=blocked.copy()
    for p in existing:
        if not len(p):continue
        a,b=pixels(chm,*v._to3857(p.lon,p.lat))
        valid=(a>=0)&(b>=0)&(a<len(blocked))&(b<blocked.shape[1])
        occupied[a[valid],b[valid]]=True
    chosen=[]
    rank=v._hash01((xx*1e6).astype(int),(yy*1e6).astype(int),1175)
    for j in np.argsort(rank-street[pick].astype(float)):
        if not good[j]:continue
        k=pick[j]
        R,C=r[i[k]],c[i[k]]
        if occupied[R-pad:R+pad+1,C-pad:C+pad+1].any():continue
        occupied[R,C]=True
        chosen.append(k)
        if len(chosen)>=260:break
    if not chosen:return v._empty()
    z=np.array(chosen)
    rand=v._hash01((x[z]*1e6).astype(int),(y[z]*1e6).astype(int),1176).astype('f')
    pop=~town[z]&~park[z]&(street[z]|(bank[z]&(rand<.54)))
    oak=rand<np.where(codrii(y[z],x[z]),.7,.41)
    group=np.select([pop,oak],[v.G_POPLAR,v.G_OAK_WEST],default=v.G_DECIDUOUS).astype('B')
    height=np.where(pop,12+6*rand,np.where(town[z]|forest[z],10+7*rand,7+6*rand))
    return v.Items(x[z],y[z],height.astype('f'),np.where(pop,1.64,2.54).astype('f'),
        np.full(len(z),v.KIND_TREE,'B'),group,rand*.24,360*rand,np.ones_like(rand))

def landscape(bounds,chm,busy,orchard,vines,lc,tree,scatter,edge,hedges,rows,bales,planted,extra,heights,segments):
    import vegetation as v
    if not heights or lc is None:return planted,hedges,bales
    def prune(part):
        if not len(part):return part
        y,x=part.lat,part.lon
        skip=inside(y,x)&has(flags(y,x),SUN|FRUIT|VINE|WATER|AVOID)
        return part.take(~skip) if skip.any() else part
    hedges,bales=prune(hedges),prune(bales)
    # Preserve full mapped vineyard/fruit footprints, even between row centres.
    new=groves(bounds,chm,busy|orchard|vines,lc,(tree,scatter,edge,hedges,rows,bales,planted,*extra),heights,segments)
    if len(new):planted=v._concat(planted,new)
    return planted,hedges,bales
