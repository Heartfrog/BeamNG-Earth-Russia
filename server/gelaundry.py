"""Short runs of washing between facing apartment walls. No physics or ground props."""
import random
import numpy as np
import fast,russian,gehomes,geurban

def spans(items,scenery,box):
    lines,drives,rings,_,decks=scenery
    if not lines:return
    origin=np.array(box[:2])
    walls=[];bounds=[]
    for s,lo,hi in items:
        p=s.ring
        bounds.append((p.min(0)-.7,p.max(0)+.7,s))
        if s.ge_form or s.ru_zone not in gehomes.STYLES or not s.ru_site or s.roof!='flat' or not 3<=(s.floors or 0)<=12:continue
        if s.cls not in ('residential','apartments') or not geurban.rectangle(p):continue
        if russian.choose(s,lo,hi) not in ('gallery','extensions','ribbon','screen'):continue
        for x,y in zip(p,np.roll(p,-1,axis=0)):
            edge=y-x;L=np.linalg.norm(edge)
            if L<5:continue
            n=np.array([edge[1],-edge[0]])/L
            walls.append((s,(x+y)*.5,n,hi))
    if len(walls)<2:return
    for r in rings:
        points=np.asarray(r)[:,:2]-origin
        if len(points):bounds.append((points.min(0)-.35,points.max(0)+.35,None))
    starts=[];ends=[];widths=[]
    def path(line,radius):
        points=np.asarray(line)[:,:2]-origin
        starts.extend(points[:-1]);ends.extend(points[1:]);widths.extend([radius+1.4]*(len(points)-1))
    for row in lines:path(row[0],float(row[1]))
    for road in list(drives or ())+list(decks or ()):
        if 'n' in road:path(road['n'],float(road.get('w',4))/2)
    if not starts:return
    roads=[np.ascontiguousarray(x,float) for x in (starts,ends,widths)]
    blocked=set();made=0
    centers=np.array([w[1] for w in walls])
    for i,(s,p,n,g) in enumerate(walls):
        if id(s) in blocked:continue
        delta=centers-p
        distances=np.linalg.norm(delta,axis=1)
        eligible=np.flatnonzero((distances>5.5)&(distances<23)&(delta@n>.91*distances))
        for j in eligible[np.argsort(distances[eligible])]:
            other,q,v,z=walls[j]
            if j<=i or other is s or id(other) in blocked or n@v>-.94 or abs(g-z)>2.3:continue
            key=(russian.seed(s)^russian.seed(other))%1000003
            if key%100>=47:continue
            pts=np.linspace(p,q,43)
            if np.any(pts<1) or np.any(pts>np.subtract(box[2:],origin)-1):continue
            if np.any(fast._ef.points_near_segments(np.ascontiguousarray(pts),*roads)):continue
            clear=True
            left,right=pts.min(0),pts.max(0)
            for low,high,owner in bounds:
                if high[0]<left[0] or high[1]<left[1] or low[0]>right[0] or low[1]>right[1]:continue
                if owner is s or owner is other:continue
                # near_rings may repeat the two supporting footprints.
                if owner is None and any(np.allclose(low+.35,x.ring.min(0),atol=.15) and
                        np.allclose(high-.35,x.ring.max(0),atol=.15) for x in (s,other)):continue
                if ((pts>=low)&(pts<=high)).all(1).any():clear=False;break
            if not clear:continue
            h0=max(g,z)+5.7
            h1=min(g+s.height,z+other.height)-.75
            if h1<h0:continue
            level=h0+min(h1-h0,key%3*2.8)
            yield p,q,level,key
            blocked.update((id(s),id(other)));made+=1
            if made>=5:return
            break

def draw(a,p,q,h,key):
    rng=random.Random(key)
    L=np.linalg.norm(q-p);a.wall(p,(q-p)/L)
    def top(x):return h-4*(x/L)*(1-x/L)*min(.76,L*.047)
    def face(pts,col):
        a.q(pts,7,col);a.q(pts[::-1],7,col)
    for i in range(12):
        x=i*L/12;X=(i+1)*L/12
        face([a.pt(x,0,top(x)),a.pt(X,0,top(X)),a.pt(X,0,top(X)+.027),a.pt(x,0,top(x)+.027)],2)
    x=1.65
    while x<L-2.4:
        X=x+rng.uniform(.44,.76)
        depth=rng.uniform(.45,.97);wind=rng.uniform(.05,.25)
        col=rng.choice([3,4,7,8,12,13,14,14,15])
        def cloth(l,r,b):
            face([a.pt(l,wind*b,top(l)-b),a.pt(r,wind*b,top(r)-b),
                  a.pt(r,0,top(r)),a.pt(l,0,top(l))],col)
        cloth(x,X,depth)
        if rng.random()<.45:
            cloth(x-.13,x,.24);cloth(X,X+.13,.24)
        x=X+rng.uniform(.29,.66)

def mesh(items,scenery,box,Mesh,materials):
    a=gehomes.Kit()
    for row in spans(items,scenery,box):draw(a,*row)
    if not a.faces:return None
    m=Mesh();a.flush(m,materials,geurban.COLORS,None)
    p,u,t,ids,c=m.arrays()
    return p,u,t,ids,materials,c
