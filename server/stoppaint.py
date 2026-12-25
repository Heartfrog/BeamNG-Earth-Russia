"""Mapped curbside bus stops. Only the paint is inferred, never the existence of a stop."""
import logging
import numpy as np

import furniture
import regionalpaint
import roads
import shelters


def stops(frame, box, layers):
    x,y,X,Y = box
    found = {}
    for layer in layers:
        if layer is None or not len(layer):
            continue
        bounds = np.asarray(layer.boxes(frame))
        nearby = ((bounds[:,0]<X+22)&(bounds[:,2]>x-22)&(bounds[:,1]<Y+22)&(bounds[:,3]>y-22))
        for i in np.flatnonzero(nearby):
            tags = shelters._tags(layer,i)
            if shelters._cls(layer,i)!='bus_stop' and tags.get('highway')!='bus_stop':
                continue
            if (tags.get('public_transport')=='stop_position' or tags.get('bus')=='no'
                    or tags.get('tram')=='yes' or tags.get('bus_bay') in ('yes','both','left','right')
                    or tags.get('markings')=='no' or tags.get('disused')=='yes'):
                continue
            point = shelters._spot(layer,frame,i)
            if point is not None:
                found[str(layer.ids[i])] = point
    return [np.asarray(found[k]) for k in sorted(found)]


def road_at(point, network):
    """Choose by curb distance. Reject ambiguous frontage, junctions, wrong-way curbs and medians."""
    candidates = []
    for fid,spec,line,_ in network:
        if (not spec.urban or spec.kind!='paved' or spec.link or spec.cls not in regionalpaint.STREETS
                or spec.width<6 or (spec.kmh or 0)>70 or len(line)<2):
            continue
        half = spec.width/2
        if np.any((point<line[:,:2].min(0)-half-6)|(point>line[:,:2].max(0)+half+6)):
            continue
        s = furniture._project(line,point[None])
        centre,d = furniture._at(line,s)
        v = point-centre[0,:2]
        lateral = v @ np.array([-d[0,1],d[0,0]])
        side = 1 if lateral>0 else -1
        if abs(v@d[0])>1. or not -.65<=abs(lateral)-half<=5.:
            continue
        if spec.oneway and side==(spec.dir or 1):
            continue
        candidates.append((abs(abs(lateral)-half),fid,spec,line,side,s[0]))
    candidates.sort(key=lambda item:item[0])
    if not candidates or (len(candidates)>1 and candidates[1][0]-candidates[0][0]<1.5):
        return None
    _,fid,spec,line,side,s = candidates[0]
    if min(s,roads._length(line)-s)<13.:
        return None
    c,t = furniture._at(line,s+np.linspace(-9.,9.,11))
    if np.min(t@t[5])<.985:
        return None
    normal = np.column_stack((-t[:,1],t[:,0]))*side
    curb = c[:,:2]+normal*(spec.width*.5)
    # Keep a margin for gutter geometry and a narrow edge line.
    zig = c.copy()
    zig[:,:2] = curb-normal*np.where(np.arange(11)%2==0,.52,2.32)[:,None]
    return fid,curb,normal,zig


def busy(fid,curb,normal,network,chunks,drives):
    """Reserve a narrow strip on one side. Reject intersecting roads and other markings."""
    centre = curb[5]-normal[5]*1.42
    out = normal[5]
    along = np.array([-out[1],out[0]])
    for other,sp,line,_ in network:
        if other==fid or len(line)<2:
            continue
        if np.any((centre<line[:,:2].min(0)-sp.width/2-12)|(centre>line[:,:2].max(0)+sp.width/2+12)):
            continue
        points = curb-normal*1.42
        near,_ = furniture._at(line,furniture._project(line,points))
        if np.min(np.linalg.norm(points-near[:,:2],axis=1))<sp.width/2+2:
            return True
    for ch in list(chunks)+list(drives or ()):
        material = ch.get('m','')
        if not (material.startswith(('line_','crossing','bne_rp_','roadmarkings')) or ch.get('layer')=='mark'
                or ch.get('driveway')):
            continue
        nodes = ch.get('poly') if 'poly' in ch else ch.get('n')
        if nodes is None or not len(nodes):
            continue
        delta = np.asarray(nodes)[:,:2]-centre
        a,b = delta@along,delta@out
        reach = 9.6+float(ch.get('w',0))/2
        # Test each segment, not a road's entire bounding box on curved streets.
        if 'poly' in ch:
            if a.min()<reach and a.max()>-reach and b.min()<1.1 and b.max()>-1.1:
                return True
        elif np.any((np.minimum(a[:-1],a[1:])<reach)&(np.maximum(a[:-1],a[1:])>-reach)&
                    (np.minimum(b[:-1],b[1:])<1.07)&(np.maximum(b[:-1],b[1:])>-1.07)):
            return True
    for d in drives or ():
        if d.get('n'):
            v = np.asarray(d['n'][-1])[:2]-centre
            if abs(v@along)<12 and abs(v@out)<3:
                return True
    return False


def place(frame,box,network,chunks,park,drives,layers):
    plan = regionalpaint.region(frame,box)
    if not plan or not plan.profile.stop:
        return
    accepted = []
    for point in stops(frame,box,layers):
        site = road_at(point,network)
        if site is None:
            continue
        fid,curb,normal,zig = site
        if any(np.linalg.norm(curb[5]-old)<18 and np.dot(normal[5],direction)>.8 for old,direction in accepted):
            continue
        if busy(fid,curb,normal,network,chunks,drives):
            continue
        accepted.append((curb[5],normal[5]))
        for piece in roads.clip_polyline(zig,*box):
            if len(piece)>1 and roads._length(piece)>.05:
                chunks.append(roads._chunk(dict(m='line_yellow',tl=6.4,p=6,layer='mark'),.12,piece))
        if park:
            n = normal[5]
            u = np.array([-n[1],n[0]])
            def keep(spot):
                v = np.asarray(spot[:2])-curb[5]
                return len(spot)>4 or abs(v@u)>12.5 or not -.5<=-v@n<=3.1
            park[:] = [p for p in park if keep(p)]


def tile(frame,box,network,chunks,park,drives,md,keys):
    if not network or md is None:
        return
    def layers():
        for key in keys:
            try:
                yield md.cell(key,layers=('infrastructure',),kind='demand').layers.get('infrastructure')
            except (OSError,RuntimeError) as exc:
                logging.getLogger(__name__).debug('Stop markings unavailable for %s: %s',key,exc)
    place(frame,box,network,chunks,park,drives,layers())
