"""Fill gaps in native vineyard coverage and vary dry grass on open southern land."""
from functools import lru_cache
import zlib
import numpy as np
import mdnorth,mdsouth

@lru_cache(1)
def green():
    return np.frombuffer(zlib.decompress((mdnorth.ROOT/'south_green.bin').read_bytes()),np.uint8)

def exposed(y,x):
    i=((y-45.35)*6000).astype(np.int64)
    j=((x-27.65)*4400).astype(np.int64)
    k=i*11000+j
    return ((green()[k//8]>>(7-k%8))&1)==0

def paint(idx,keep):
    y,x=keep['lat'],keep['lon']
    if not y.size or y.min()>=46.78 or y.max()<=45.4 or x.max()<=27.65 or x.min()>=30.15 or idx.size!=y.size:return idx
    import surface as s,kgland
    from kzland import patches
    ids=np.flatnonzero((y.ravel()>45.4)&(y.ravel()<46.78)&(x.ravel()>27.65)&(x.ravel()<30.15)&
                       np.isin(idx.ravel(),[s.GRASS,s.BUSH]))
    if not len(ids):return idx
    a,b=y.ravel()[ids],x.ravel()[ids]
    mask=kgland.inside(a,b,'MD')&exposed(a,b)
    if not mask.any():return idx
    a,b=a[mask],b[mask]
    # Transition gradually toward the drier lowlands. Never change physics on roads.
    dry=patches(a,b)<np.clip((46.56-a)*1.22,-.7,.76)
    out=idx.copy()
    out.flat[ids[mask][dry]]=s.DRYGRASS
    return out

@lru_cache(1)
def index():
    tiles={}
    for fid,ring in mdnorth.read('south_vines'):
        p=np.array(ring)
        lo,hi=p.min(0),p.max(0)
        for i in range(int(lo[1]*100),int(hi[1]*100)+1):
            for j in range(int(lo[0]*100),int(hi[0]*100)+1):
                tiles.setdefault((i,j),[]).append((fid,p,lo,hi))
    return tiles

@lru_cache(2048)
def allowed(fid):
    # Whole plots only, including at the international border.
    return all(mdsouth.southern(y,x) for x,y in rings()[fid])

@lru_cache(1)
def rings():return {f[0]:f[1] for page in index().values() for f in page}

def plots(bounds):
    w,s,e,n=bounds
    seen=set()
    for i in range(int(s*100),int(n*100)+1):
        for j in range(int(w*100),int(e*100)+1):
            for f in index().get((i,j),()):
                fid,p,lo,hi=f
                if fid in seen or lo[0]>=e or lo[1]>=n or hi[0]<=w or hi[1]<=s:continue
                seen.add(fid)
                if allowed(fid):yield f

def supplement(bounds,chm,busy,vines,rows,tree,scatter,edge,bales,heights,fields=None):
    import vegetation as v,uzland,mapgeom
    from amland import pixels
    original=rows,tree,scatter,edge,bales
    if heights is None or len(rows)>=v.VINE_CELL_MAX:return original
    if fields is None:fields=list(plots(bounds))
    if not fields:return original
    pts=np.vstack([p[1] for p in fields])
    count=len(fields)
    off=np.arange(count+1,dtype=np.int64)
    feats=mapgeom.Features('land_use',np.array([str(f[0]) for f in fields]),np.full(count,mapgeom.POLYGON,np.uint8),
           off,off,np.cumsum([0]+[len(f[1]) for f in fields]),pts,attrs={'class':np.full(count,'vineyard')})
    field=np.zeros_like(busy)
    v._mask_polys(feats,field,chm,0.)
    field&=~(vines|busy)
    if not field.any():return original
    blocked=busy|vines
    for part in (tree,rows):
        if not len(part):continue
        keep=part.height>=v.VINE_TREE_M if part is tree else np.ones(len(part),bool)
        r,c=pixels(chm,*v._to3857(part.lon[keep],part.lat[keep]))
        valid=(r>=0)&(r<blocked.shape[0])&(c>=0)&(c<blocked.shape[1])
        blocked[r[valid],c[valid]]=True
    pad=max(1,int(np.ceil(2.6/(min(chm.dx,chm.dy)*np.cos(np.radians(bounds[1]))))))
    blocked=v._dilate(blocked,pad)
    # Native probes beyond the canopy grid cannot see obstacles on the next tile.
    blocked[:pad]=blocked[-pad:]=True
    blocked[:,:pad]=blocked[:,-pad:]=True
    added=v.vineyard_items(uzland.Vines(fields),chm,blocked,bounds,heights)
    if not len(added):return original
    # Some end-fill pieces can reach across a tile boundary. Probe the full
    # strip including its outer rows, where adjacent-tile masks are unavailable.
    x,y=v._to3857(added.lon,added.lat)
    ang=np.deg2rad(added.yaw)
    ux=np.cos(ang)/np.cos(np.radians(added.lat))
    uy=np.sin(ang)/np.cos(np.radians(added.lat))
    triple=added.group==v.G_VINE
    length=np.where(triple,v.VINE_ALONG_M,v.VINE_SEG_M)
    good=np.isfinite(added.height)
    for j in (-1,0,1):
        cross=triple*j*v.VINE_ROW_M
        for f in np.linspace(-.5,.5,7):
            r,c=pixels(chm,x+ux*length*f-uy*cross,y+uy*length*f+ux*cross)
            ok=(r>=0)&(c>=0)&(r<busy.shape[0])&(c<busy.shape[1])
            ok[ok]=~(busy[r[ok],c[ok]]|vines[r[ok],c[ok]])
            good&=ok
    z=heights(added.lat,added.lon)
    if z is None:return original
    good&=np.isfinite(z)
    good&=np.cumsum(good)<=v.VINE_CELL_MAX-len(rows)
    if not good.any():return original
    def remove(part):
        if not len(part):return part
        ok=v._keep_off_mask(part,field,chm)
        if part is tree:ok|=part.height>=v.VINE_TREE_M
        return part.take(ok)
    return (v._concat(rows,added.take(good)),*(remove(part) for part in (tree,scatter,edge,bales)))
