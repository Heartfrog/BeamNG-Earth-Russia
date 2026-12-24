"""Azerbaijani ground, canopy and cultivated-field profiles."""
import numpy as np
import russian
from amland import pixels,sample
from pathlib import Path
from functools import lru_cache
import json

@lru_cache(1)
def plots():
    rows=json.loads((Path(__file__).parent/'data/az_crops.json').read_bytes())['plots']
    return [(fid,kind,np.asarray(r),np.min(r,0),np.max(r,0)) for fid,kind,r in rows]

class Crops:
    def __init__(self,bounds,parcels=None):
        self.rows=[p for p in (plots() if parcels is None else parcels) if np.all(p[4]>=bounds[:2]) and np.all(p[3]<=bounds[2:])]
        self.ids=[str(p[0]) for p in self.rows]
        self.kind=np.full(len(self.rows),3)
        self.attrs={'class':np.full(len(self.rows),'farmland')}
        if not self.rows:return
        self.lonlat=np.vstack([p[2] for p in self.rows])
        self.coord_off=np.cumsum([0]+[len(p[2]) for p in self.rows])
        self.ring_off=self.part_off=np.arange(len(self.rows)+1)
    def __len__(self):return len(self.rows)
    def parts(self,i):return [[self.rows[i][2]]]


BAKU,ABSHERON,LOWLAND,NORTH,QUBA,LANKARAN,NAKHCHIVAN=range(1,8)

def profiles(lat,lon):
    y,x=np.broadcast_arrays(lat,lon)
    valid=np.array(russian.borders().codes_at(np.column_stack([y.ravel(),x.ravel()])))=='AZ'
    # The coastal urban strip is narrower than the surrounding semi-desert.
    city=((x-49.852)/.128)**2+((y-40.384)/.06)**2<1
    return np.where(valid.reshape(y.shape),np.select([
        city,(x>49.32)&(y>39.94)&(y<40.81),
        (y<39.82)&(x<46.18),
        (38.32<y)&(y<39.27)&(x>48.51),
        (41.12<y)&(y<41.75)&(x>48.12)&(x<48.97),
        (y>40.8)|((y>40.52)&(x>47.6)&(x<49.32))],
        [BAKU,ABSHERON,NAKHCHIVAN,LANKARAN,QUBA,NORTH],default=LOWLAND),0)

def verge(zone):
    import amland
    if zone in (ABSHERON,NAKHCHIVAN):return amland.SOUTH
    if zone in (NORTH,QUBA,LANKARAN):return amland.NORTH
    if zone==LOWLAND:return amland.VALLEY
    return 0

def paint(idx,lat,lon):
    """Before natural overrides and road paint. Never change water, forest, snow or mapped crops."""
    import surface as s
    if not np.size(lat) or np.max(lat)<38.3 or np.min(lat)>42 or np.max(lon)<44.6 or np.min(lon)>51:return idx
    y,x=np.broadcast_arrays(lat,lon)
    out=np.asarray(idx)
    ids=np.flatnonzero(np.isin(out,[s.GRASS,s.DRYGRASS,s.DUSTY,s.LOOSE,s.LAWN]))
    if not len(ids) or y.size!=out.size:return idx
    y,x=y.ravel()[ids],x.ravel()[ids]
    z=profiles(y,x)
    if not z.any():return idx
    # Patch boundaries follow the world grid, independent of the current tile.
    noise=np.sin(x*1781+y*894)+.65*np.sin(x*3187-y*4021)+.34*np.sin(x*9189+y*7718)
    mat=out.ravel()[ids]
    grass=np.isin(mat,[s.GRASS,s.DRYGRASS,s.DUSTY])
    bare=mat==s.LOOSE
    mat[(z==BAKU)&grass]=s.LAWN
    mat[np.isin(z,[NORTH,QUBA,LANKARAN])&grass]=s.GRASS
    mat[np.isin(z,[ABSHERON,NAKHCHIVAN])&grass]=s.DRYGRASS
    mat[(z==ABSHERON)&(bare|(grass&(noise>1.25)))]=s.SAND
    mat[(z==ABSHERON)&bare&(noise<-.96)]=s.ROCK
    mat[(z==NAKHCHIVAN)&bare&(noise<.65)]=s.ROCK
    out=out.copy()
    out.flat[ids]=mat
    return out

def scatter_rates(lon,lat,cls,free,u,pb,pr):
    import vegetation as v
    ids=np.flatnonzero(free&(u<.64)&np.isin(cls,[10,20,30,60]))
    if not len(ids):return
    z=profiles(lat[ids],lon[ids])
    for regions,cover,bush,rock in [
        ((NORTH,QUBA,LANKARAN),'tree',.53,.006),((NORTH,QUBA,LANKARAN),'shrub',.39,.009),
        ((NORTH,LANKARAN),'grass',.092,.004),((ABSHERON,NAKHCHIVAN),'shrub',.104,.062),
        ((ABSHERON,NAKHCHIVAN),'grass',.028,.012),((ABSHERON,NAKHCHIVAN),'bare',.006,.114),
        ((BAKU,),'grass',.048,0.)]:
        j=ids[np.isin(z,regions)&(cls[ids]==v.WC[cover])]
        pb[j]=bush;pr[j]=rock

def style(items,lc):
    import vegetation as v
    if not len(items):return items
    z=profiles(items.lat,items.lon)
    if not z.any():return items
    cls=lc.sample(items.lon,items.lat) if lc is not None else np.zeros(len(z))
    u=v._hash01((items.lon*1e6).astype(int),(items.lat*1e6).astype(int),1147)
    forest=cls==v.WC['tree']
    dry=np.isin(z,[ABSHERON,NAKHCHIVAN])&np.isin(cls,[20,30,60])
    green=np.isin(z,[NORTH,QUBA,LANKARAN])
    tree=items.kind==v.KIND_TREE
    bush=items.kind==v.KIND_BUSH
    rock=items.kind==v.KIND_ROCK
    single=tree&np.isin(items.group,[v.G_DECIDUOUS,v.G_CONIFER,v.G_MEDITERRANEAN,v.G_OAK_WEST])
    items.group[green&single&(u<.9)]=v.G_DECIDUOUS
    items.group[green&(items.group==v.G_CONIFER_CLUMP)&(u<.9)]=v.G_DECIDUOUS_CLUMP
    items.group[(z==LANKARAN)&single&(u<.25)]=v.G_TROPICAL
    items.group[green&bush]=v.G_SHRUB
    items.rank[green&(forest|bush)]*=.54
    items.group[dry&bush]=v.G_DESERT_SHRUB
    items.group[dry&rock]=v.G_DESERT_ROCK
    items.scale[dry&rock]*=1.18
    items.rank[dry&rock]*=.66
    city=(z==BAKU)&~forest
    items.group[city&single&(items.height>5)&(u<.24)]=v.G_PALM
    items.group[city&bush]=v.G_SHRUB
    items.scale[city&bush]*=.78
    # Preserve measured woodland, mapped orchards and irrigated cropland.
    return items.take(~(dry&((tree&(u<.66))|(bush&(u<.28)))))

def field_rows(lu,chm,bounds,avoid,road,metres,lc):
    """Poplars along a field edge and rows of orchard trees or clipped tea bushes."""
    import vegetation as v
    if not road.any():return v._empty()
    h,w=road.shape
    step=max(1,int(10/metres))
    rr,cc=np.nonzero(road)
    near=np.zeros((h//step+1,w//step+1),bool)
    near[rr//step,cc//step]=True
    near=v._dilate(near,9)
    west,south,east,north=bounds
    m=1/np.cos(np.radians((south+north)/2))
    seen=set();parts=[];count=0
    for i in np.flatnonzero((np.asarray(lu.kind)==3)&(np.asarray(lu.attrs['class'])=='farmland')):
        if count>=560:break
        key=v._fid_key(lu.ids[i] if getattr(lu,'ids',None) is not None else str(lu.parts(int(i))))
        if key in seen:continue
        seen.add(key)
        for part in lu.parts(int(i)):
            if not part or len(part[0])<3:continue
            ring=np.asarray(part[0],float)
            xy=np.column_stack(v._to3857(*ring[:,:2].T))
            if not np.isfinite(xy).all() or np.ptp(xy,axis=0).min()<18*m:continue
            region=int(profiles(ring[:,1].mean(),ring[:,0].mean()))
            if region not in (LOWLAND,NAKHCHIVAN,QUBA,LANKARAN):continue
            if key%100>={LOWLAND:48,NAKHCHIVAN:68,QUBA:69,LANKARAN:76}[region]:continue
            tea=region==LANKARAN and key//100%3!=0
            axis=v._edge_axis(xy)
            if not np.isfinite(axis).all():continue
            along,across=(1.65,3.4) if tea else (5.4,7.2)
            pts=v._lattice(xy,part[1:],axis,along*m,across*m,(key%11)*.12*m,(key%13)*.22*m)
            if pts is None or len(pts)<5:continue
            r,c=pixels(chm,*pts.T)
            ok=(r>=0)&(r<h)&(c>=0)&(c<w)
            ok[ok]&=~avoid[r[ok],c[ok]]&near[r[ok]//step,c[ok]//step]
            if not ok.any():continue
            pts=pts[ok]
            lon,lat=v._to4326(*pts.T)
            keep=(lon>=west)&(lon<east)&(lat>south)&(lat<=north)&(profiles(lat,lon)==region)
            if lc is not None:keep&=np.isin(lc.sample(lon,lat),[v.WC['crop'],v.WC['grass']])
            # Leave the productive interior of grain fields open.
            across_axis=np.array([-axis[1],axis[0]])
            spans=xy@across_axis
            edge=np.minimum(pts@across_axis-spans.min(),spans.max()-pts@across_axis)
            wind=(edge<11*m)&(region in (LOWLAND,NAKHCHIVAN))
            if region==LOWLAND or region==NAKHCHIVAN and key//100%2:keep&=wind
            ix=np.flatnonzero(keep)[:min(240 if tea else 106,560-count)]
            if len(ix)<4:continue
            lon,lat,wind=lon[ix],lat[ix],wind[ix]
            u=v._hash01((lon*1e6).astype(int),(lat*1e6).astype(int),249).astype(np.float32)
            size=np.where(wind,10+4*u,.94+.18*u if tea else (3.05 if region==LANKARAN else 3.9)+u).astype(np.float32)
            group=v.G_SHRUB if tea else v.G_MEDITERRANEAN if region==LANKARAN else v.G_DECIDUOUS
            parts.append(v.Items(lon,lat,size,np.where(wind,2.,.84 if tea else 1.55).astype(np.float32),
                np.full(len(ix),v.KIND_BUSH if tea else v.KIND_TREE,np.uint8),
                np.where(wind,v.G_POPLAR,group).astype(np.uint8),u*.14,360*u,np.ones_like(u)))
            count+=len(ix)
            avoid[r[ok][ix],c[ok][ix]]=True
    return v._concat_all(parts) if parts else v._empty()

def landscape(bounds,lu,chm,blocked,paved,road,orchard,vines,lc,tree,scatter,edge,planted,hedges,rows,bales):
    import vegetation as v
    tree,scatter,edge=(style(p,lc) for p in (tree,scatter,edge))
    metres=min(chm.dx,chm.dy)*np.cos(np.radians((bounds[1]+bounds[3])*.5))
    clear=v._dilate(blocked|paved|road,max(1,int(np.ceil(3.8/metres))))
    mapped=Crops(bounds)
    tea=np.zeros_like(clear)
    if len(mapped):
        v._mask_polys(mapped,tea,chm,0.,select=np.array([row[1]=='az_tea_row' for row in mapped.rows]))
        if tea.any():
            low=sample(chm,tea,tree)&(profiles(tree.lat,tree.lon)==LANKARAN)
            tree.kind[low]=v.KIND_BUSH
            tree.group[low]=v.G_SHRUB
            tree.height[low]=1.
            tree.radius[low]=.82
            tree.scale[low]=1.
    if len(planted):
        z=profiles(planted.lat,planted.lon)
        for zone,group,size in [(QUBA,v.G_DECIDUOUS,4.),(LANKARAN,v.G_MEDITERRANEAN,3.1),(NAKHCHIVAN,v.G_DECIDUOUS,3.6)]:
            j=z==zone
            planted.group[j]=group
            planted.height[j]=size+np.minimum(1.,planted.rank[j]*6)
            planted.radius[j]=1.55
        if tea.any():
            low=sample(chm,tea,planted)&(z==LANKARAN)
            planted.group[low]=v.G_SHRUB
            planted.kind[low]=v.KIND_BUSH
            planted.height[low]=.98
            planted.radius[low]=.82
        planted=planted.take((z==0)|~sample(chm,clear,planted,True))
    if lu is not None and len(lu) and lu.attrs.get('class') is not None and 'farmland' in lu.attrs['class'] and road.any():
        fields=np.zeros_like(clear)
        v._mask_polys(lu,fields,chm,0.,select=np.asarray(lu.attrs['class'])=='farmland')
        avoid=clear|v._dilate(~fields|orchard|vines|tea,max(1,int(np.ceil(2.4/metres))))
        occupied=np.zeros_like(clear)
        for p in (tree,bales,planted):
            r,c=pixels(chm,*v._to3857(p.lon,p.lat))
            ok=(r>=0)&(r<len(clear))&(c>=0)&(c<clear.shape[1])
            occupied[r[ok],c[ok]]=True
        avoid|=v._dilate(occupied,max(1,int(np.ceil(3/metres))))
        extra=field_rows(lu,chm,bounds,avoid,road,metres,lc)
        if len(extra):
            used=np.zeros_like(clear)
            r,c=pixels(chm,*v._to3857(extra.lon,extra.lat))
            used[r,c]=True
            used=v._dilate(used,max(1,int(np.ceil(1.9/metres))))
            hedges=hedges.take(~sample(chm,used,hedges))
            planted=v._concat(planted,extra)
    return tree,scatter,edge,planted,hedges,rows,bales
