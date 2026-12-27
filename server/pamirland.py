"""Regional lookup, native terrain and vegetation. No new synthetic greenery on the high plateau."""
from functools import lru_cache
from pathlib import Path
import bisect,gzip,json
import numpy as np

@lru_cache(1)
def data():
    d=json.loads(gzip.decompress((Path(__file__).parent/'data/tj_pamir.bin').read_bytes()))
    for k in ('region','east'):d[k]=np.asarray(d[k],np.int64)
    for k in ('trees','villages','bridges','market'):d[k]=np.asarray(d[k],float)
    d['industry']=[np.asarray(p,float) for p in d['industry']]
    d['ys']=np.array([s[0] for s in d['trade']])
    d['stops_y']=np.array([s[0] for s in d['stops']])
    return d

def district(y,x):
    if not (36.65<y<39.49 and 70.24<x<75.18):return ''
    k=int((y-36)*5000)*10000000+round((x-70)*1e6)
    d=data()
    if bisect.bisect_right(d['region'],k)%2:
        return 'East Pamir' if bisect.bisect_right(d['east'],k)%2 else 'West Pamir'
    return ''

def masks(y,x):
    import kgland
    d=data()
    k=np.floor((y-36)*5000).astype(np.int64)*10000000+np.rint((x-70)*1e6).astype(np.int64)
    valid=(x>70.24)&(x<75.18)&(y>36.65)&(y<39.49)&(np.searchsorted(d['region'],k,'right')%2!=0)
    if valid.any():valid&=kgland.inside(y,x,'TJ')
    high=valid&(np.searchsorted(d['east'],k,'right')%2!=0)
    return valid&~high,high

def paint(idx,keep):
    import surface as s
    y,x=keep['lat'],keep['lon']
    if (not np.size(y) or np.max(y)<36.65 or np.min(y)>39.49 or np.max(x)<70.24 or np.min(x)>75.18
        or np.size(idx)!=np.size(y)):return idx
    ids=np.flatnonzero(np.isin(idx,[s.GRASS,s.DRYGRASS,s.DUSTY,s.LOOSE]))
    if not len(ids):return idx
    y,x=y.ravel()[ids],x.ravel()[ids]
    west,east=masks(y,x)
    if not (west.any() or east.any()):return idx
    cols=np.asarray(idx).ravel()[ids]
    a=np.sin(x*645+y*451)+np.sin(x*108-y*78)+.5*np.cos(y*1445)
    grass=(cols==s.GRASS)|(cols==s.DRYGRASS)
    cols[east&grass]=np.where(a[east&grass]>.73,s.DRYGRASS,s.DUSTY)
    cols[east&(cols==s.LOOSE)&(a<-.98)]=s.ROCK
    if west.any():
        towns=data()['villages']
        towns=towns[(towns[:,0]>x.min()-.013)&(towns[:,0]<x.max()+.013)&
                    (towns[:,1]>y.min()-.01)&(towns[:,1]<y.max()+.01)]
        near=np.zeros(len(y),bool)
        for lon,lat in towns:
            near|=((x-lon)*87600)**2+((y-lat)*111000)**2<(485+75*a)**2
        cols[west&near&grass]=s.GRASS
        cols[west&~near&grass&(a<.93)]=s.DRYGRASS
        cols[west&~near&(cols==s.LOOSE)&(a<.19)]=s.ROCK
    out=np.array(idx,copy=True)
    out.flat[ids]=cols
    return out

def sparse(part,salt):
    if not len(part):return part
    import vegetation as v
    from kzland import chance
    east=masks(part.lat,part.lon)[1]
    if not east.any():return part
    # Preserve measured canopy and mapped specimens. Only reduce inferred growth.
    woody=(part.kind==v.KIND_BUSH)|(part.kind==v.KIND_TREE)
    return part.take(~(east&woody&(chance(part,salt)<.965)))
