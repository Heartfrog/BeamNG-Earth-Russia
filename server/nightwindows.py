"""Select occupied facade quads for the stock time-of-day lighting controller."""
from functools import lru_cache
from pathlib import Path
import json
import numpy as np


@lru_cache(1)
def profiles():
    return json.loads((Path(__file__).parent/'ps_assets/night.json').read_bytes())


def select(mesh):
    if mesh is None:
        return None
    if isinstance(mesh,list):
        return [select(part) for part in mesh]
    p,uv,tri,ids,names,colors=mesh[:6]
    rest=tuple(select(part) for part in mesh[6:])
    if len(tri)<2:
        return (*mesh[:6],*rest) if rest else mesh
    configs=profiles()
    lookup=np.array([name in configs for name in names],bool)
    if not lookup.any():
        return (*mesh[:6],*rest) if rest else mesh
    ids,tri,p,uv=map(np.asarray,(ids,tri,p,uv))
    faces=np.flatnonzero(lookup[ids[:-1]])
    if not len(faces):
        return mesh if not rest else (*mesh[:6],*rest)
    # A BldMesh quad is (a,b,c), (a,c,d). Decide once on its diagonal so a
    # triangle never lights on its own and LOD changes don't reshuffle rooms.
    a,b,c=tri[faces].T
    aa,cc,d=tri[faces+1].T
    valid=((a==aa)&(c==cc)&(b==a+1)&(c==a+2)&(d==a+3)
           &(ids[faces]==ids[faces+1])&(np.abs(p[c,2]-p[a,2])>.34))
    faces=faces[valid]
    if not len(faces):
        return (*mesh[:6],*rest)
    a,c=a[valid],c[valid]
    mid=(uv[a]+uv[c])*.5
    # A stable spatial hash, independent of mesh ordering and how many props
    # survive simplification. No extra vertices or collision surfaces.
    x,y,z=np.rint((p[a]+p[c])*5).astype(np.int64).T
    seed=(x*73856093)^(y*19349663)^(z*83492791)
    chance=((seed^(seed>>13))*2654435761 & 0xffffff)/16777216.
    out=ids.copy()
    slots=list(names)
    midids=ids[faces]
    for i in np.unique(midids):
        cfg=configs[names[i]]
        ix=np.flatnonzero((midids==i)&(chance<cfg['rate']))
        grid=cfg['grid']
        u,v=mid[ix].T
        cell=(u*grid).astype(int)+grid*((1-v)*grid).astype(int)
        chosen=faces[ix[np.isin(cell,cfg['cells'])]]
        if len(chosen):
            out[chosen]=out[chosen+1]=len(slots)
            slots.append(names[i]+'_lit')
    return (p,uv,tri,out,tuple(slots),colors,*rest)
