"""Pale residential towers. A texture patch covers up to three bays by three levels."""
import random
import numpy as np
import ps_flats as ps
MAT='bne_pale'
NAMES=('Pearl','Ivory')

def choose(s,lo,hi):
    if not s.floors or not 20<=s.floors<=90 or s.roof!='flat':return None
    tagged=s.cls in ('residential','apartments')
    if not tagged and (s.cls not in ('','building',None) or ps.MODE!='russia'):return None
    if s.holes or s.fr_house or s.deck or s.portal or s.steeple or s.plain or s.windows is False or hi-lo>6:return None
    if not 2.48<=s.height/s.floors<=4.25 or not 4<=len(s.ring)<=72:return None
    r=s.ring
    e=np.roll(r,-1,axis=0)-r
    lengths=np.linalg.norm(e,axis=1)
    area=abs(r[:,0]@e[:,1]-r[:,1]@e[:,0])*.5
    if not 120<=area<=6500 or min(lengths)<.23 or sum(lengths)>550 or max(lengths)<6:return None
    if not tagged:
        if s.min_h or s.floors>45 or s.height/s.floors>3.48 or not 210<=area<=1650 or sum(lengths)>195:return None
    seed=int(s.seed*1000000007)
    if ps.eligible(s,lo,hi):
        if seed%100<40:return None
        if getattr(s,'ru_older',False) and s.floors<=24 and len(s.ring)<=16 and (seed//10000)%100>=35:return None
    return (seed//100)%2

def draw(m,s,r,z0,top,lite,materials,style):
    rng=random.Random(int(s.seed*1000000007))
    pale=rng.choice(['ffffff','f3f7ff','f6faf8','faf9f5'] if style==0 else ['fff7ea','fffaf1','f8f5ef','f8f6ec'])
    trim=rng.choice(['adbcc6','95aabc','c0cace','b6c2c5'] if style==0 else ['c8bfb1','c0b8a8','b7bfc2','c9c7bd'])
    tokens=[(materials.index(MAT),tuple(bytes.fromhex(x))+(255,)) for x in [pale,trim,'ffffff','53626d','d5dfe4']]
    base=top-s.height
    f=int(s.floors);h=s.height/f
    elevated=(s.min_h or 0)>.5
    edges=np.roll(r,-1,axis=0)-r
    lens=np.linalg.norm(edges,axis=1)
    front=s.front if s.front is not None and 0<=s.front<len(r) and lens[s.front]>8 else int(lens.argmax())
    faces=[];tex=[];ids=[]
    for i,(a,e,L) in enumerate(zip(r,edges,lens)):
        dx,dy=e/L
        def pt(x,y,z):return (a[0]+dx*x+dy*y,a[1]+dy*x-dx*y,z)
        def quad(p,t,c,w=3,rows=3):
            faces.append(p);ids.append(c)
            u=(t%4*512+16.5)/2048;v=1-(t//4*512+495.5)/2048
            U=u+(160*w-1)/2048;V=v+(160*rows-1)/2048
            tex.append(((u,v),(U,v),(U,V),(u,V)))
        def wall(x,X,y,z,Z,t,c,w=3,rows=3):
            quad([pt(x,y,z),pt(X,y,z),pt(X,y,Z),pt(x,y,Z)],t,c,w,rows)
        def ledge(x,X,y,z,Z,c):
            wall(x,X,y,z,Z,15,c)
            for xx,near,far in ((x,0,y),(X,y,0)):
                quad([pt(xx,near,z),pt(xx,far,z),pt(xx,far,Z),pt(xx,near,Z)],15,c)
            for zz,p,q in [(Z,y,0),(z,0,y)]:
                quad([pt(x,p,zz),pt(X,p,zz),pt(X,q,zz),pt(x,q,zz)],15,c)
        if z0<base:wall(0,L,0,z0,base,14,3)
        if L<1.9:
            wall(0,L,0,base,top,15,0)
            continue
        n=max(1,round(L/(3.1 if not style else 3.38)))
        w=L/n
        if not elevated:
            for j in range(n):
                door=i==front and j==n//2
                wall(j*w,(j+1)*w,0,base,base+h,12 if not door else 6,4 if not door else 2,1,1)
                if door:
                    x=(j+.5)*w
                    wall(x-.33*w,x+.33*w,.04,base,base+.79*h,13,2,1,1)
                    if not lite:ledge(x-.56*w,x+.56*w,1.04,base+.83*h,base+.89*h,3)
        # Project only on broad straight walls, clear of the wall ends.
        bays=set()
        if n>=4:
            if not style:bays={1,n-2} if n>=6 else {n//2}
            elif n>=6:bays={n//2}
        cuts=sorted({0,n,*bays,*(j+1 for j in bays)})
        for left,right in zip(cuts,cuts[1:]):
            for j in range(left,right,3):
                span=min(3,right-j);x=j*w;X=(j+span)*w
                bay=j in bays
                depth=(.79 if not style else .42) if bay else 0.
                bottom=base if elevated else base+h
                for k in range(0 if elevated else 1,f,3):
                    rows=min(3,f-k)
                    t=(rng.choice([8,9,10,11]) if not style else 12) if bay else style*4+rng.randrange(4)
                    wall(x,X,depth,base+k*h,base+(k+rows)*h,t,2 if bay else 0,span,rows)
                if bay:
                    for xx,p,q in [(x,0,depth),(X,depth,0)]:
                        quad([pt(xx,p,bottom),pt(xx,q,bottom),pt(xx,q,top),pt(xx,p,top)],15,1)
                    for zz,p,q in [(top,depth,0),(bottom,0,depth)]:
                        quad([pt(x,p,zz),pt(X,p,zz),pt(X,q,zz),pt(x,q,zz)],15,1)
                    if not lite:
                        for xx in (x,X-.095):wall(xx,xx+.095,depth+.035,bottom,top,15,0)
                elif not style and not lite:
                    wall(x,x+.085,.028,bottom,top,15,1)
        if style and not lite:
            for k in range(5,f,5):
                for left,right in zip(cuts,cuts[1:]):
                    if left not in bays:ledge(left*w+.025,right*w-.025,.18,base+k*h-.085,base+k*h+.07,2)
        if L>=5:
            ledge(.02,L-.02,.14,top,top+.32,0)
            if not elevated and not lite:ledge(.015,L-.015,.125,base+h-.17,base+h,1)
    m.quads(np.asarray(faces,float),np.asarray(tex,float),np.asarray(ids,np.int64),tokens)
