"""Additional north Moldovan orchards, on the native vegetation grid."""
from functools import lru_cache
import numpy as np
import mdnorth,moldova
from amland import pixels

@lru_cache(1)
def plots():
    fields=[]
    for fid,points,crop in mdnorth.read('north_plots'):
        xy=np.asarray(points)
        if not mdnorth.inside(*xy.mean(0)[::-1]):continue
        fields.append((fid,xy,xy.min(0),xy.max(0),crop))
    return fields

def region(y,x):
    y,x=np.asarray(y),np.asarray(x)
    ok=(y>=47.57)&(y<48.55)&(x>26.55)&(x<29.24)
    pos=np.flatnonzero(ok)
    if len(pos):
        ok[pos]=np.asarray(moldova.russian.borders().codes_at(np.column_stack((y[pos],x[pos]))))=='MD'
        for i in np.flatnonzero(ok&(x>28.48)):
            if not mdnorth.inside(float(y[i]),float(x[i])):ok[i]=False
    return ok

def landscape(bounds,chm,busy,lc,planted,existing,heights,fields=None):
    import vegetation as v,uzland
    w,s,e,n=bounds
    if lc is None or heights is None:return planted
    import mdland
    area=region if fields is None else mdland.inside
    if fields is None:fields=[f for f in plots() if f[2][0]<e and f[2][1]<n and f[3][0]>w and f[3][1]>s]
    if fields and len(planted)<v.ORCHARD_CELL_MAX:
        grid=uzland.Vines(fields)
        grid.attrs['class']=np.full(len(grid),'orchard')
        blocked=busy.copy()
        for patch in (*existing,planted):
            if not len(patch):continue
            r,c=pixels(chm,*v._to3857(patch.lon,patch.lat))
            valid=(r>=0)&(c>=0)&(r<blocked.shape[0])&(c<blocked.shape[1])
            blocked[r[valid],c[valid]]=True
        resolution=max(.1,min(chm.dx,chm.dy)*np.cos(np.radians((n+s)/2)))
        pad=max(1,int(np.ceil(3.5/resolution)))
        trees=v.orchard_items(grid,chm,v._dilate(blocked,pad),bounds)
        if len(trees):
            x,y=trees.lon,trees.lat
            ok=area(y,x)&np.isin(lc.sample(x,y),[10,20,30,40])
            r,c=pixels(chm,*v._to3857(x,y))
            ok&=(r>=pad)&(r<blocked.shape[0]-pad)&(c>=pad)&(c<blocked.shape[1]-pad)
            ids=np.flatnonzero(ok)
            if len(ids):
                z=heights(np.r_[y[ids],y[ids]+.00004,y[ids]],np.r_[x[ids],x[ids],x[ids]+.00006])
                if z is not None:
                    z=np.asarray(z).reshape(3,-1)
                    good=np.isfinite(z).all(0)&(np.ptp(z,axis=0)<1.5)
                    ok[:]=False
                    budget=min(1600,v.ORCHARD_CELL_MAX-len(planted))
                    for j in ids[good]:
                        i,k=r[j],c[j]
                        if blocked[i-pad:i+pad+1,k-pad:k+pad+1].any():continue
                        blocked[i,k]=ok[j]=True
                        budget-=1
                        if budget<=0:break
                    if ok.any():planted=v._concat(planted,trees.take(ok))
    # Keep native row positions and species, varying maturity in bands.
    if len(planted):
        use=area(planted.lat,planted.lon)&(planted.kind==v.KIND_TREE)
        h=np.clip(planted.height[use]*.85,2.7,4.6)
        planted.height[use]=h
        planted.radius[use]=1.+.12*h
    return planted
