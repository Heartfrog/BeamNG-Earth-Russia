"""Turkmen road finishes. Mapped construction, surface and marking restrictions win."""
import numpy as np
import furniture as ft,regionalpavement as pv
import arkadag,ashgabat,karakum,turkmenistan as tm

def capital(y,x):
    return ashgabat.inside(y,x) and (ashgabat.ceremonial(y,x) or
           ((y-37.945)*111100)**2+((x-58.38)*87600)**2<4200**2)

def midpoint(frame,p):
    a,b=p[[0,-1],:2].mean(0)
    return frame.enu_to_geodetic(a,b,0.)[:2]

def select(frame,p,sp,source,key,quality,roll,raw):
    if sp.link or sp.cls in ('runway','taxiway','raceway'):return key
    y,x=midpoint(frame,p)
    if not tm.zone(y,x):return None
    desert=karakum.belt(y,x) and not sp.urban
    if sp.kind in ('gravel','dirt'):
        if desert and sp.cls in pv.LOCAL and (raw=='sand' or sp.surf=='sand' or key=='earth'):
            return 'sand'
        return key
    if not key or sp.kind!='paved' or key in pv.STONE.values():return key
    if key in pv.CONCRETE:return key
    if quality in pv.ROUGH:return key
    if quality=='excellent':return 'new'
    if quality=='intermediate':return 'repaired' if roll<.54 else 'weathered'
    if sp.cls=='motorway' or capital(y,x) or arkadag.inside(y,x):return 'new'
    if quality=='good':return 'standard'
    # Continuous variation over several km, rather than one random draw per short map edge.
    corridor=.5+.31*np.sin(x*29+y*11)+.19*np.cos(y*37-x*8)
    if sp.mountain or (37.35<y<37.88 and 56<x<59 and not sp.urban):
        return 'repaired' if corridor<.33 else 'weathered'
    if sp.cls in ('primary','trunk','secondary') and not sp.urban:
        return 'weathered' if corridor>(.11 if desert else .22) else 'repaired'
    if sp.urban:
        if sp.cls in pv.LOCAL:return 'repaired' if roll<.34 else 'weathered' if roll<.51 else 'standard'
        return 'standard' if corridor>.23 else 'repaired'
    if sp.cls in pv.LOCAL:
        if roll<.24:return 'poor' if ft._h01(source,'tm-pits')<.5 else 'poor2'
        return 'repaired' if roll<.68 else 'weathered'
    return 'weathered' if corridor>.23 else 'repaired'

def lanes(feats,out,cols):
    """Recover three-lane counts on mapped divided motorway carriageways only."""
    import tmroads,roads
    ll=np.asarray(feats.lonlat).reshape(-1,2)
    if not len(ll) or ll[:,0].max()<58.32 or ll[:,0].min()>63.6 or ll[:,1].max()<37.25 or ll[:,1].min()>39.06:return out
    offsets=np.asarray(feats.coord_off)[np.asarray(feats.ring_off)[np.asarray(feats.part_off,dtype=int)]]
    for i,sp in enumerate(out):
        if (not sp or sp.kind!='paved' or sp.cls!='motorway' or sp.link or not sp.oneway
            or sp.lanes or np.isfinite(cols['osm_lanes'][i])):continue
        a,b=map(int,offsets[i:i+2])
        if b-a<2:continue
        p=ll[a:b]
        if not tmroads.aligned(p):continue
        if (roads.lane_tags(feats,i) or {}).get('lanes'):continue
        measured=cols['has_w'][i] or np.isfinite(cols['osm_w'][i])
        width=sp.width if measured else max(sp.width,11.25)
        if width>=9.3:out[i]=sp._replace(width=width,lanes=3)
    return out

def drift(y,x):
    # World space keeps the crest in the same place in render and contact tiles.
    u,v=karakum.delta(y,x)
    d=(.79*u+.61*v+19*np.sin(v*.011)+183)%366-183
    return np.maximum(0,1-(d/5.8)**2)**2

def traction(idx,before,keep):
    """Use BeamNG's sand ground model only for freshly painted dirt-road pixels."""
    import surface as s,roadrelief
    if not roadrelief.strength():return idx
    y,x=keep['lat'],keep['lon']
    if not y.size or y.max()<38.6 or y.min()>41.7 or x.max()<53 or x.min()>63.4:return idx
    ids=np.flatnonzero((idx==s.DIRT)&(idx!=before))
    if not ids.size:return idx
    y,x=y.ravel()[ids],x.ravel()[ids]
    ok=karakum.mask(y,x)&((drift(y,x)>.1)|(before.ravel()[ids]==s.SAND))
    if not ok.any():return idx
    out=idx.copy()
    out.flat[ids[ok]]=s.SAND
    return out

def drift_height(frame,xy,s,v,half,length):
    y,x=frame.enu_to_geodetic(*xy.T,0.)[:2]
    fade=np.clip((np.minimum(s,length-s)-7.)/5.,0,1)*np.clip((half-np.abs(v))/.77,0,1)
    return .075*fade*drift(y,x)*karakum.mask(y,x)
