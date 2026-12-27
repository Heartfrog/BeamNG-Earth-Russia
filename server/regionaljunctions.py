"""Map-backed pedestrian crossings and signal approaches on regional road tiles."""
import numpy as np


def inputs(md, frame, keys, box, drive, nodes=None):
    import regionalpaint
    import secrossings
    if not regionalpaint.region(frame,box):
        return drive
    found = (drive or {}).get('marks') or nodes or secrossings.read(md,frame,keys)
    if not found:
        return drive
    x,y,X,Y = box

    def near(a,b):
        return x-35 <= a <= X+35 and y-35 <= b <= Y+35

    # Never mutate a native tile's node lists. A mapped crossing alone
    # doesn't establish that it is painted.
    stripes = []
    lights = []
    for a,b,tag in found.get('regional_nodes',()):
        if not near(a,b):
            continue
        kind = tag.get('crossing')
        mark = str(tag.get('crossing:markings','')).lower()
        if kind in ('no','unmarked','informal') or (mark and mark not in secrossings.STRIPED):
            continue
        signal = kind=='traffic_signals' or tag.get('crossing:signals')=='yes'
        if signal or kind=='marked' or secrossings.marked(tag):
            stripes.append((a,b))
            if signal:
                lights.append((a,b))
    signals = [p for p in found.get('regional_signals',()) if near(*p)]
    marks = dict(found,striped=stripes,regional_projected=True)
    return dict(drive or {},marks=marks,regional_lights=lights,regional_signals=signals)


def distinct(new,existing):
    def axis(c):
        a,b = np.array([c['a'],c['b']])[:,:2]
        return (a+b)/2,(b-a)/max(np.linalg.norm(b-a),.01)
    bands = [axis(c) for c in existing if not c.get('stop')]
    out = []
    for c in new:
        mid,n = axis(c)
        if not any(abs(n@v)>.96 and abs((mid-p)@n)<1.8 and np.linalg.norm(mid-p)<10.
                   for p,v in bands):
            out.append(c)
    return out


def controls(roads,drive,crosswalks,zebras):
    """Reserve the signal box and paint the incoming half before a zebra.
    Only a signal paired with a mapped signal crossing gives a direction.
    The base crossing projector orders endpoints left to right along the way.
    """
    import secrossings
    lights = (drive or {}).get('regional_lights')
    if not lights or not drive.get('regional_signals'):
        return
    signals = np.asarray(drive['regional_signals'])
    owners = []
    bands,_,_ = secrossings.place(roads,{'crossings':[(x,y,secrossings.M15) for x,y in lights]},owners)

    def middle(c):
        return (np.asarray(c['a'])+c['b'])/2

    for band,(_,spec) in zip(bands,owners):
        mid = middle(band)
        if not any(not c.get('stop') and c.get('paint',True)
                   and np.linalg.norm(middle(c)[:2]-mid[:2])<1. for c in crosswalks):
            continue
        right = (band['b']-band['a'])[:2]/spec.width
        forward = np.array([-right[1],right[0]])
        delta = signals-mid[:2]
        along = delta@forward
        hits = np.flatnonzero((abs(along)>=3.) & (abs(along)<=20.) & (abs(delta@right)<2.5))
        if not len(hits):
            continue
        pos = along[hits[np.argmin(abs(along[hits]))]]
        sign = np.sign(pos)
        if spec.oneway and spec.dir!=sign:
            continue
        u = np.r_[sign*forward,0.]
        n = np.r_[sign*right,0.]
        # Reserve just the stretch between this band and the signal so
        # small fragments of lane lines cannot reappear inside the junction.
        centre = mid+u*abs(pos)/2
        zebras.append((np.array([centre-n*spec.width/2,centre+n*spec.width/2])[:,:2],abs(pos)/2))
        origin = mid-u*(band['w']/2+1.5)
        half = spec.width/2
        a = origin+n*(-half+.2 if spec.oneway else .12)
        b = origin+n*(half-.2)
        if any(c.get('stop') and np.linalg.norm(middle(c)[:2]-(a+b)[:2]/2)<6. for c in crosswalks):
            continue
        crosswalks.append(dict(a=a,b=b,w=.45,stop=True))
        # Cut the lane lines through the gap from the bar to the zebra too.
        offset = u[:2]*.75
        zebras.append((np.array([a[:2],b[:2]])+offset,1.15))
