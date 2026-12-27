"""Uzbek road materials and paint. Keep mapped road widths and routing intact."""
import numpy as np
import regionalpavement as pv
import furniture as ft

def historic(y,x):
    from silkroad import CENTRES
    return any(((y-a)*111100/h)**2+((x-b)*84100/w)**2<1 for a,b,w,h in CENTRES.values())

def central(y,x):return ((y-41.311)*111100)**2+((x-69.276)*83800)**2<5100**2

def desert(y,x):
    if x>67 or y<40:return False
    # The national desert mask deliberately excludes the irrigated Amu Darya.
    # Include the dry A380 approaches west of Gazli and north of Qoʻngʻirot.
    if (40.10<y<41.20 and 61.85<x<63.55) or (y>42.81 and x<59.05):return True
    import aral
    return bool(aral.masks(np.array([y]),np.array([x]))[1][0])

def pass_area(y,x):return 40.94<y<41.21 and 70.25<x<70.84

def alignment(y,x,u):
    from uzhighways import data
    candidates=data()['segments'].get(f'{int(y*100)}:{int(x*100)}',())
    if not candidates:return ''
    scale=111100*np.cos(np.radians(y))
    best=16**2;match=''
    for a,b,c,d,way in candidates:
        dx,dy=(d-b)*scale,(c-a)*111100
        length=dx*dx+dy*dy
        if length<.1 or (dx*u[0]+dy*u[1])**2<.78*length:continue
        X,Y=(x-b)*scale,(y-a)*111100
        t=min(1,max(0,(dx*X+dy*Y)/length))
        dist=(X-t*dx)**2+(Y-t*dy)**2
        if dist<best:best,match=dist,way
    return match

def select(frame,pts,sp,source,key,quality,roll,raw):
    if not key or sp.kind!='paved' or len(pts)<2:return key
    from uzhighways import data
    i=len(pts)//2
    a,b=pts[i-1,:2],pts[i,:2]
    y,x,_=frame.enu_to_geodetic(*((a+b)*.5),0.)
    ways=data()['ways']
    way=str(source)
    if way not in ways and sp.cls in pv.MAJOR and (pass_area(y,x) or x<64.65):
        way=alignment(y,x,(b-a)/max(.01,np.linalg.norm(b-a)))
    ref,surf,smooth=ways.get(way,('','',''))
    quality=quality or smooth
    local=sp.cls in pv.LOCAL
    poor='poor2' if ft._h01(source,'uz-patch')<.5 else 'poor'
    if key in pv.CONCRETE or surf in ('concrete','concrete:plates') and raw in ('','paved',surf,None):
        if quality in pv.ROUGH or (local and key.startswith('broken')):return 'broken2' if roll<.5 else 'broken'
        return 'slabs' if surf=='concrete:plates' or key=='slabs' else 'concrete'
    if quality in pv.ROUGH:return poor
    if quality=='excellent':return 'new'
    if central(y,x) and (not local or sp.width>=7):return 'repaired' if quality=='intermediate' else 'new'
    if quality=='good':return 'new' if sp.cls in pv.MAJOR else 'standard'
    if local:
        if historic(y,x) and sp.width<=8 and (raw or surf) not in ('asphalt','bituminous','chipseal'):
            return 'setts' if roll<.64 else 'pavers'
        if sp.urban:
            if sp.width>7 or (sp.lanes or 0)>2:return 'standard'
            return 'repaired' if roll<.62 else 'weathered' if roll<.89 else poor
        if not (raw or surf or sp.surf) and sp.width<=5.5 and not quality:
            if roll<.15:return 'earth'
            if roll<.37:return 'gravel'
        return poor if roll<.38 else 'repaired' if roll<.79 else 'weathered'
    if quality=='intermediate':return 'repaired'
    # Map splits often come only metres apart. Give parallel lanes and neighboring
    # ways one repair pattern across several kilometres of continuous highway.
    worn='repaired' if np.sin(y*59+x*33)+.65*np.sin(x*47-y*19)>.52 else 'weathered'
    if sp.mountain or pass_area(y,x) and (ref=='A373' or sp.cls in pv.MAJOR):
        return worn
    if ref=='A380' and not sp.urban:
        if (x<58.3 and y>43.12) and (surf or raw or sp.surf) in ('','paved',None):return 'concrete'
        return 'weathered' if desert(y,x) else 'standard'
    if sp.cls=='motorway' or sp.cls in pv.MAJOR and (sp.oneway or (sp.lanes or 0)>=4):
        return 'new'
    if sp.urban:return 'standard'
    if sp.cls in pv.MAJOR or sp.cls in ('secondary','tertiary'):
        return worn
    return key

def paint(ex,sp,tags):
    # Only suppress inferred markings on narrow neighborhood roads.
    if (sp.cls in ('residential','service','living_street','unclassified','track')
        and sp.width<=5.8 and (sp.lanes or 0)<2 and not sp.link and not sp.median
        and not any(k.startswith(('lane_markings','turn:lanes','cycleway','lanes','bus:lanes')) for k in tags)):
        return [r for r in ex if r[0].get('kind') not in ('centre','lane','edge')]
    return ex

def walks(frame,rows):
    for w in rows or ():
        pts=w.get('pts')
        if pts is None or len(pts)<2 or w.get('surface') or w.get('mat'):continue
        y,x,_=frame.enu_to_geodetic(*pts[len(pts)//2][:2],0.)
        if historic(y,x):
            w['brick']=True
            if w.get('town_mat')==1:w.pop('town_mat')

def neighborhood(feats,out,cols):
    """Shrink only the engine's inferred widths. Later measured widths retain priority."""
    import roads,russian
    ll=np.asarray(feats.lonlat).reshape(-1,2)
    if not len(ll) or ll[:,0].max()<55.9 or ll[:,0].min()>73.3 or ll[:,1].max()<37 or ll[:,1].min()>45.7:return out
    offsets=np.asarray(feats.coord_off)[np.asarray(feats.ring_off)[np.asarray(feats.part_off,dtype=int)]]
    ids=[];points=[]
    for i,s in enumerate(out):
        if (not s or s.cls not in ('residential','living_street') or s.link or s.oneway
            or s.lanes or s.median or (s.kmh or 0)>40 or s.kind not in ('paved','cobble')
            or cols['has_w'][i] or np.isfinite(cols['osm_w'][i]) or np.isfinite(cols['osm_lanes'][i])):continue
        if any(k.startswith(('lane','parking','cycleway','turn','bus','width')) for k in roads.lane_tags(feats,i) or ()):continue
        a,b=map(int,offsets[i:i+2])
        if b-a<2:continue
        ids.append(i);points.extend(ll[[a,(a+b)//2,b-1],::-1])
    if not ids:return out
    codes=np.asarray(russian.borders().codes_at(np.asarray(points))).reshape(-1,3)
    for j,i in enumerate(ids):
        if not np.all(codes[j]=='UZ'):continue
        s=out[i];y,x=points[3*j+1]
        old=historic(y,x)
        if central(y,x) and s.cls!='living_street':continue
        if old or s.cls=='living_street':width=4.8
        elif s.urban:width=5.6
        else:width=5.45
        out[i]=s._replace(width=min(width,s.width),parking=False)
    return out
