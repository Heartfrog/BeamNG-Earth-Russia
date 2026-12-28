"""Turkmen landscape masks, canal banks, irrigated plots and mountain vegetation."""
from pathlib import Path
from functools import lru_cache
import zlib,struct,json,sys
import numpy as np
import kgland,karakum
from amland import sample,pixels
from kzland import patches,chance,shelterbelts
CHANNEL,MAIN,RIVER,BANK,WORKS,SALT,ROCK,PARK,LAWN,FRUIT,FIELD,COTTON,ROTATE,OTHER,WOOD=(1<<i for i in range(15))
WET=MAIN|RIVER|BANK
NO_PLANT=CHANNEL|WORKS|ROCK|SALT

@lru_cache(1)
def index():
    raw=(Path(__file__).parent/'data/tm_land.bin').read_bytes()
    end=4+struct.unpack_from('<I',raw)[0]
    return json.loads(raw[4:end]),memoryview(raw)[end:]
def data():return index()[0]

@lru_cache(48)
def page(k):
    item=data()['pages'].get(str(k))
    if item is None:return None
    a,b=item
    return np.frombuffer(zlib.decompress(index()[1][a:b]),'<u2')

def flags(y,x):
    y,x=np.broadcast_arrays(y,x)
    out=np.zeros(y.shape,np.uint16)
    i=np.rint((y.ravel()-35)*12800).astype(np.int32)
    j=np.rint((x.ravel()-52)*10000).astype(np.int32)
    key=np.where((i>=0)&(i<102400)&(j>=0)&(j<149000),i//256*600+j//256,-1)
    for code in np.unique(key):
        tile=page(int(code))
        if tile is None:continue
        ids=np.flatnonzero(key==code)
        out.flat[ids]=tile[(i[ids]%256)*256+j[ids]%256]
    return out

def has(a,mask):return (a&mask)!=0
def inside(y,x):return kgland.inside(y,x,'TM')

def capital(y,x):
    return ((y-37.954)/.122)**2+((x-58.355)/.201)**2<1

def resort(y,x):
    return (x>52.77)&(x<52.914)&(y>39.923)&(y<40.017)

def mary(y,x):
    return ((x-61.97)/.84)**2+((y-37.66)/.84)**2<1

def kopet(y,x,h):
    return (x>55.33)&(x<61.)&(y<38.54+.28*(58.25-x))&(h>530)

def balkan(y,x,h):
    return (x>53.55)&(x<55.96)&(y>38.9)&(y<40.32)&(h>320)

def paint(idx,keep,frame):
    import surface as s
    y,x=keep['lat'],keep['lon']
    if not y.size or y.max()<35.1 or y.min()>43 or x.max()<52 or x.min()>66.9:return idx
    base=karakum.paint(idx,keep)
    if 'u' not in keep or keep['u'].size!=y.size or idx.size!=y.size:return base
    ids=np.flatnonzero(np.isin(idx,[s.SAND,s.GRASS,s.DRYGRASS,s.DUSTY,s.LOOSE,s.BUSH]))
    ids=ids[inside(y.ravel()[ids],x.ravel()[ids])]
    if not len(ids):return base
    y,x=y.ravel()[ids],x.ravel()[ids]
    a,a0=np.radians(y),np.radians(frame.lat0)
    tilt=np.sin(a)*np.sin(a0)+np.cos(a)*np.cos(a0)*np.cos(np.radians(x-frame.lon0))
    h=(keep['u'].ravel()[ids]-frame.geodetic_to_enu(y,x,0.)[2])/tilt
    f=flags(y,x);n=patches(y,x)
    m=base.ravel()[ids].copy()
    mountain=kopet(y,x,h+55*n)
    rocky=balkan(y,x,h+44*n)
    town=capital(y,x)|resort(y,x)
    coast=(x<53.47)&(h<240)
    salt=has(f,SALT)
    dry=~(karakum.belt(y,x)|town|mountain|rocky|has(f,WET|FIELD|FRUIT|WOOD|PARK|LAWN))
    # Open ground beyond the canals stays arid even inside an oasis district.
    m[dry]=np.where(n[dry]<-.68,s.SAND,np.where(n[dry]<.54,s.DUSTY,s.DRYGRASS))
    m[coast&~town]=np.where(n[coast&~town]<.2,s.SAND,s.DUSTY)
    m[mountain]=np.where(n[mountain]>.54,s.GRASS,s.DRYGRASS)
    m[mountain&((n<-.96)|(h+170*n>2460))]=s.ROCK
    m[rocky]=np.where(n[rocky]>.98,s.LOOSE,s.ROCK)
    m[has(f,FIELD)]=s.CROP
    m[has(f,FRUIT|WOOD)]=s.GRASS
    banks=has(f,WET)&~has(f,FIELD)
    m[banks]=np.where(n[banks]< -1.65,s.DRYGRASS,s.GRASS)
    m[has(f,PARK|LAWN)]=s.LAWN
    m[salt]=np.where(n[salt]<.7,s.DUSTY,s.SAND)
    m[has(f,ROCK)]=s.ROCK
    out=base.copy()
    allowed=~has(f,CHANNEL|WORKS)&np.isfinite(h)&(np.hypot(*karakum.delta(y,x))>65)
    out.flat[ids]=np.where(allowed,m,idx.ravel()[ids])
    return out

def canopy(tree,cls,code,heights):
    import vegetation as v
    if not len(tree):return
    free=np.isin(tree.group,[v.G_OAK_WEST,v.G_DECIDUOUS,v.G_PINE_WEST,v.G_CONIFER,v.G_SHRUB,v.G_DESERT_SHRUB])
    if code is not None:free&=~v._leaf_typed(code)
    i=np.flatnonzero(free&inside(tree.lat,tree.lon))
    if not len(i):return
    y,x=tree.lat[i],tree.lon[i]
    f=flags(y,x)
    tall=(tree.kind[i]==v.KIND_TREE)&~has(f,NO_PLANT)
    u=chance(tree,1031)[i]
    h=heights(y,x) if heights else None
    if h is not None:
        jun=i[tall&kopet(y,x,h)&(h>970)&(h<2590)&~has(f,WET|PARK|FIELD|FRUIT)&(u<.74)]
        tree.group[jun]=v.G_JUNIPER
        tree.height[jun]=np.clip(tree.height[jun],2.,8.7)
    town=capital(y,x)|has(f,PARK)|resort(y,x)
    tree.group[i[town&tall&(u<.61)]]=v.G_OAK_WEST
    tree.group[i[resort(y,x)&has(f,PARK|LAWN)&tall&(u<.32)]]=v.G_PALM
    pop=i[~town&tall&has(f,WET)&(u<.70)]
    tree.group[pop]=v.G_POPLAR
    tree.rank[pop]*=.68
    shrub=i[~tall&~town&~has(f,WET|FRUIT|FIELD|WOOD)&(tree.kind[i]==v.KIND_BUSH)]
    tree.group[shrub]=v.G_DESERT_SHRUB

def scatter(part,heights,seed):
    import vegetation as v
    if not len(part):return part
    ids=np.flatnonzero(inside(part.lat,part.lon))
    if not len(ids):return part
    y,x=part.lat[ids],part.lon[ids]
    f=flags(y,x)
    dry=~has(f,WET|WOOD|LAWN|PARK|FRUIT|FIELD)
    rock=part.kind[ids]==v.KIND_ROCK
    h=heights(y,x) if heights else None
    if h is None:h=np.full(len(y),np.nan)
    hill=kopet(y,x,h);ridge=balkan(y,x,h)
    coast=(x<53.47)&~resort(y,x)
    salt=has(f,SALT)
    part.group[ids[dry&rock&~hill]]=v.G_DESERT_ROCK
    part.group[ids[hill&rock]]=v.G_ROCK
    short=(dry|salt)&~hill&~rock
    bush=ids[short]
    part.kind[bush]=v.KIND_BUSH
    part.group[bush]=v.G_DESERT_SHRUB
    part.height[bush]=(.34+.86*chance(part,seed+31)[bush])*np.where(salt[short]|(part.lon[bush]<53.47),.62,1.)
    part.radius[bush]=part.height[bush]*.77
    rate=np.select([has(f,WORKS|CHANNEL|PARK|LAWN|FRUIT|FIELD),salt,ridge,coast,hill,dry&karakum.belt(y,x),dry],
                   [0.,.048,np.where(rock,.94,.16),.37,.79,.62,.32],default=.86)
    keep=np.ones(len(part),bool)
    keep[ids]=(chance(part,seed)[ids]<rate)&(np.hypot(*karakum.delta(y,x))>70)
    return part.take(keep)

def groves(bounds,chm,blocked,lc,existing,heights,segments):
    """Plant in a fixed world grid with denser, narrow ribbons beside mapped channels."""
    import vegetation as v,tjland
    if not heights:return v._empty()
    west,south,east,north=bounds
    cos=np.cos(np.radians((north+south)/2))
    px=max(.1,min(chm.dx,chm.dy)*cos)
    avenue=tjland.avenues(segments,chm,px)
    X,Y=v._to3857(west,south);U,V=v._to3857(east,north)
    step=13.
    xx,yy=np.meshgrid(np.arange(np.floor(X/step),np.ceil(U/step)),np.arange(np.floor(Y/step),np.ceil(V/step)))
    xx,yy=xx.ravel().astype(int),yy.ravel().astype(int)
    pts=np.vstack((avenue,np.column_stack((step*xx+9*v._hash01(xx,yy,1034),step*yy+9*v._hash01(xx,yy,1035)))))
    x,y=v._to4326(*pts.T)
    r,c=pixels(chm,*pts.T)
    pad=int(np.ceil(4.1/px))
    ok=(x>=west)&(x<east)&(y>south)&(y<=north)&(r>=pad)&(r<blocked.shape[0]-pad)&(c>=pad)&(c<blocked.shape[1]-pad)
    i=np.flatnonzero(ok&inside(y,x))
    if not len(i):return v._empty()
    i=i[~blocked[r[i],c[i]]]
    if not len(i):return v._empty()
    y,x=y[i],x[i]
    f=flags(y,x);n=patches(y,x)
    u=v._hash01((x*1e6).astype(int),(y*1e6).astype(int),1036).astype('f')
    cover=lc.sample(x,y)
    soil=np.isin(cover,[10,20,30,60])
    urban=capital(y,x)|resort(y,x)
    clear=~has(f,NO_PLANT|FRUIT)&(np.hypot(*karakum.delta(y,x))>85)
    street=(i<len(avenue))&((soil&urban)|((cover==40)&(has(f,WET|FIELD)|mary(y,x)|(x>63.)|(y>41.))))
    park=soil&(has(f,PARK)|(urban&has(f,LAWN)))&(u<.51)
    # A coarse crop cell may straddle the bank. Keep these trees sparse and
    # outside known cultivated polygons, including mapped cotton rotations.
    bank=(soil|(cover==40))&has(f,WET)&~has(f,FIELD)&(u<np.where(cover==40,.24,np.where(has(f,RIVER),.72,.54))+.12*n)
    wood=soil&~has(f,WET|FIELD|PARK|LAWN)&(x>55.33)&(x<61)&(y<39.2)&(n>.09)&(u<.38)
    take=np.flatnonzero(clear&(park|bank|street|wood))
    if not len(take):return v._empty()
    lat,lon=y[take],x[take]
    h=heights(np.r_[lat,lat+.000045,lat],np.r_[lon,lon,lon+.000045/cos])
    if h is None:return v._empty()
    h=np.asarray(h).reshape(3,-1)
    jun=wood[take]&kopet(lat,lon,h[0])&(h[0]>960)&(h[0]<2600)
    good=(jun|bank[take]|park[take]|street[take])&np.isfinite(h).all(0)&(np.ptp(h,0)<np.where(jun,2.6,1.32))
    if not good.any():return v._empty()
    occupied=blocked.copy()
    for p in existing:
        if not len(p):continue
        a,b=pixels(chm,*v._to3857(p.lon,p.lat))
        valid=(a>=0)&(b>=0)&(a<len(blocked))&(b<blocked.shape[1])
        occupied[a[valid],b[valid]]=True
    chosen=[]
    for j in np.argsort(u[take]-street[take].astype(float)):
        if not good[j]:continue
        R,C=r[i[take[j]]],c[i[take[j]]]
        if occupied[R-pad:R+pad+1,C-pad:C+pad+1].any():continue
        occupied[R,C]=True
        chosen.append(j)
        if len(chosen)>=172:break
    if not chosen:return v._empty()
    z=np.array(chosen);ix=take[z]
    rand=u[ix]
    poplar=~urban[ix]&~park[ix]&(street[ix]|(bank[ix]&(rand<.37)))
    palm=resort(y[ix],x[ix])&park[ix]&(rand<.16)
    group=np.select([jun[z],palm,poplar,park[ix]|urban[ix]],[v.G_JUNIPER,v.G_PALM,v.G_POPLAR,v.G_OAK_WEST],default=v.G_DECIDUOUS).astype('B')
    height=np.select([jun[z],palm,poplar,park[ix]],[3.7+7*rand,6+9*rand,11+8*rand,7+7*rand],default=5.+6*rand)
    return v.Items(x[ix],y[ix],height.astype('f'),np.where(poplar,1.6,2.24).astype('f'),
                   np.full(len(z),v.KIND_TREE,'B'),group,rand*.23,360*rand,np.ones_like(rand))

@lru_cache(1)
def orchards():
    result=[]
    for fid,points in data()['orchards']:
        p=np.asarray(points)
        result.append((fid,p,p.min(0),p.max(0)))
    return result

def add_fruit(bounds,chm,busy,planted,existing,lc,heights):
    import vegetation as v,uzland
    w,s,e,n=bounds
    fields=[r for r in orchards() if r[2][0]<e and r[2][1]<n and r[3][0]>w and r[3][1]>s]
    if not fields:return planted
    plots=uzland.Vines(fields)
    plots.attrs['class']=np.full(len(plots),'orchard')
    clear=busy.copy()
    for part in existing:
        if not len(part):continue
        a,b=pixels(chm,*v._to3857(part.lon,part.lat))
        valid=(a>=0)&(b>=0)&(a<len(clear))&(b<clear.shape[1])
        clear[a[valid],b[valid]]=True
    px=min(chm.dx,chm.dy)*np.cos(np.radians((n+s)/2))
    extra=v.orchard_items(plots,chm,v._dilate(clear,int(np.ceil(3.2/max(.1,px)))),bounds)
    if not len(extra):return planted
    y,x=extra.lat,extra.lon
    h=heights(y,x)
    if h is None:return planted
    mask=inside(y,x)&np.isin(lc.sample(x,y),[10,20,30,40,60])&np.isfinite(h)&(h<1800)
    f=flags(y,x)
    ids=np.flatnonzero(mask&has(f,FRUIT)&~has(f,NO_PLANT))
    if not len(ids):return planted
    # Native orchard spacing can be tighter than the visible crown. Thin rows
    # across the entire plot before emitting trees and check the local slope.
    pad=int(np.ceil(3.7/max(.1,px)))
    a,b=pixels(chm,*v._to3857(x,y))
    selected=[]
    for j in ids:
        r,c=a[j],b[j]
        if min(r,c)<pad or r+pad>=len(clear) or c+pad>=clear.shape[1]:continue
        if clear[r-pad:r+pad+1,c-pad:c+pad+1].any():continue
        clear[r,c]=True
        selected.append(j)
    if not selected:return planted
    i=np.asarray(selected)
    slope=heights(np.r_[y[i]+.00004,y[i]],np.r_[x[i],x[i]+.00005])
    if slope is None:return planted
    ok=np.max(abs(np.asarray(slope).reshape(2,-1)-np.asarray(h)[i]),0)<1.25
    mask[:]=False
    mask[i[ok]]=True
    extra=extra.take(mask)
    return v._concat(planted,extra) if len(extra) else planted

def landscape(bounds,lu,chm,blocked,paved,road,orchard,vines,lc,
              tree,scatter0,edge,planted,hedges,rows,bales,heights,segments,extra):
    import vegetation as v
    if lc is None:return planted,scatter0,edge,hedges,bales
    busy=blocked|road|paved
    scatter0=scatter(scatter0,heights,1037)
    edge=scatter(edge,heights,1038)
    def prune(part,mask):
        if not len(part):return part
        y,x=part.lat,part.lon
        bad=inside(y,x)&has(flags(y,x),mask)
        return part.take(~bad) if bad.any() else part
    hedges=prune(hedges,WORKS|CHANNEL|FRUIT|COTTON)
    bales=prune(bales,WORKS|CHANNEL|FRUIT|COTTON|ROTATE)
    if not heights:return planted,scatter0,edge,hedges,bales
    def fields(y,x,cover):
        f=flags(y,x)
        ok=inside(y,x)&np.isin(cover,[30,40])&~has(f,NO_PLANT|FRUIT)
        ok&=has(f,WET|FIELD)|mary(y,x)|(x>63.)|(y>41.)
        if ok.any():
            h=heights(y[ok],x[ok])
            ok[ok]=False if h is None else np.isfinite(h)&(h<1500)
        return ok
    others=(tree,scatter0,edge,hedges,rows,bales,*extra)
    planted=add_fruit(bounds,chm,busy|orchard|vines,planted,(*others,planted),lc,heights)
    if len(planted):
        y,x=planted.lat,planted.lon
        j=np.flatnonzero(inside(y,x)&has(flags(y,x),FRUIT)&(planted.kind==v.KIND_TREE))
        planted.height[j]=3.7+.86*np.sin(x[j]*23050+y[j]*37001)
        planted.radius[j]=planted.height[j]*.46
        planted.group[j]=v.G_DECIDUOUS
    existing=(tree,scatter0,edge,rows,bales,*extra,planted)
    belts=shelterbelts(lu,chm,bounds,busy,orchard,vines,lc,existing,field_mask=fields)
    # A generic low field hedge can occupy an entire windbreak. Replace only
    # the pieces under selected poplars and keep the remainder of the hedge.
    if len(belts) and len(hedges):
        margin=np.zeros_like(busy)
        r,c=pixels(chm,*v._to3857(belts.lon,belts.lat))
        margin[r,c]=True
        touch=sample(chm,v._dilate(margin,4),hedges)
        hedges=hedges.take(~(touch&inside(hedges.lat,hedges.lon)))
    new=groves(bounds,chm,busy|orchard|vines,lc,(*existing,belts,hedges),heights,segments)
    for part in (belts,new):
        if len(part):planted=v._concat(planted,part)
    return planted,scatter0,edge,hedges,bales

def lowlands(frame,points):
    import turkmenistan
    y,x,_=frame.enu_to_geodetic(*np.asarray(points).T,0.)
    return turkmenistan.inside(y,x)

def approaches(items,origin):
    # osh.plan tests field strips against yard geometry directly.
    return ()

def crops(frame,jobs,fields):
    import vegetation as v,fergana,rusigns
    if not jobs:return []
    tags={};avoid=[]
    for f in fields:
        if f is None or not len(f) or 'class' not in f.attrs:continue
        for i in np.flatnonzero(f.kind==3):
            cls=f.attrs['class'][i]
            if cls in ('orchard','vineyard'):
                for part in f.parts(int(i)):
                    if part and len(part[0])>=3:
                        p=np.asarray(part[0])[:,:2]
                        avoid.append((p,p.min(0),p.max(0)))
            elif cls=='farmland':
                k=int(v._fid_key(f.ids[i]))
                if fergana.tag(f,i):tags[k]=fergana.tag(f,i)
    y,x,h=frame.enu_to_geodetic(*np.array([[*j.c,j.z] for j in jobs]).T)
    f=flags(y,x)
    valid=inside(y,x)&~has(f,NO_PLANT|FRUIT|PARK|WOOD|OTHER)&(h<1500)
    result=[]
    for i in np.flatnonzero(valid):
        j=jobs[i]
        known=tags.get(j.seed)
        if known and known!='cotton':continue
        pt=np.array([x[i],y[i]])
        if any(np.all(pt>=a)&np.all(pt<=b) and rusigns.in_ring(pt,p) for p,a,b in avoid):continue
        # Choose once per parcel. Do not mix crops along a field or tile seam.
        chance=62 if mary(y[i],x[i]) else 54 if x[i]>63 or y[i]>41 else 28
        if has(f[i],ROTATE):chance=55
        if known=='cotton' or has(f[i],COTTON) or j.seed%100<chance:
            result.append(j._replace(kind='cotton'))
        else:result.append(j)
    return result

def apply(bld,frame,box,roads,walks,props,park,access,decks,rings,walls,rails,bands,ground,items,sea,fields):
    import osh,sughdart
    if not roads:return bld
    fields=list(fields)
    if not any(f is not None and len(f) and 'class' in f.attrs and np.any(np.asarray(f.attrs['class'])=='farmland') for f in fields):return bld
    limits=list(rings)
    if bld:limits.extend(np.array([[r[0],r[1]],[r[3],r[4]]]) for r in bld[1] if len(r)>=6)
    paths=[dict(n=r['pts'],w=r['w']) for r in walks or () if len(r.get('pts',()))>1]
    _,_,jobs=osh.plan(frame,box,roads,walks,props,park,access+paths,decks,limits,walls,rails,bands,ground,
                       items,sea,fields,region=sys.modules[__name__],fields_only=True)
    return sughdart.attach(bld,crops(frame,jobs,fields),box)

def intersects(bounds):
    w,s,e,n=bounds
    return inside(*np.meshgrid(np.linspace(s,n,5),np.linspace(w,e,5))).any()

def tint(rgb,frame,x0,y0,size):
    # Match the natural ground overlay to the map before the client paints roads.
    base=karakum.tint(rgb,frame,x0,y0,size)
    if not (34.5<frame.lat0<43.6 and 51.5<frame.lon0<67.5) or rgb.ndim!=3 or rgb.shape[2]!=3:return base
    h,w=rgb.shape[:2]
    n=max(12,min(512,int(size/7)))
    u=(np.arange(n)+.5)*size/n
    y,x=frame.enu_to_geodetic(*np.meshgrid(x0+u,y0+size-u),0.)[:2]
    ok=inside(y,x)
    if not ok.any():return base
    f=flags(y,x)
    green=ok&has(f,WET|FIELD|FRUIT|LAWN|PARK)&~has(f,NO_PLANT)
    if not green.any():return base
    from PIL import Image
    alpha=np.select([has(f,FRUIT|PARK|LAWN),has(f,WET)],[.36,.33],default=.17)*green
    alpha=np.asarray(Image.fromarray(alpha.astype('f')).resize((w,h),Image.Resampling.BILINEAR))
    valid=np.asarray(Image.fromarray(green).resize((w,h),Image.Resampling.NEAREST))
    out=base.copy()
    for j in range(0,h,256):
        src=rgb[j:j+256]
        r,g,b=src.astype(np.int16).transpose(2,0,1)
        mask=valid[j:j+256]&(g>b+5)&(r-b>8)&(r<242)&(g>55)
        a=alpha[j:j+256][mask,None]
        tone=(g[mask].astype('f')*.59+33)[:,None]*np.array([.7,1.,.45])
        out[j:j+256][mask]=np.clip((1-a)*src[mask]+a*tone,0,255).astype('B')
    return out
