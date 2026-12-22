"""Street-scale apartment replacements. Coordinates along wall, outward, elevation."""
import math, random
import numpy as np
import ps_flats as ps
MAT='bne_metro'
NAMES=('Prism','Crescent','Avenue','Mosaic')
SCHEMES=(
 ('eeeae3 58616c e26628 343e49','f4f3ed 566270 137da7 263846','e1e4e3 64686b b98435 243542'),
 ('b55940 f1dbb7 943d2b c9aa85','a64c38 e8d6b7 78382e b69275','cc7556 f4e3c7 954838 d5b39a'),
 ('deccad c5ae8f f3e6ce 877767','d9c8b4 b8967f f8ead8 817168','e5d6be c5b492 f6eed8 82807d'),
 ('e25c42 f4ebdc 423e46 cf8e48','efb44f 423f46 efeadd c66c42','f1eee0 d47544 4d535e aac45b'))
UV=np.array([[((t%4+(17+478*x)/512)/4,1-(t//4+(495-478*z)/512)/4) for x,z in [(0,0),(1,0),(1,1),(0,1)]] for t in range(16)])
def choose(s):
    # Called after the existing apartment eligibility check.
    if s.floors<5:return None
    if s.floors>24 or len(s.ring)>16:return (int(s.seed*1000000007)//100)%4
    k=int(s.seed*1000000007)
    if getattr(s,'ru_older',False) and (k//10000)%100>=35:return None
    if k%100 >= (18 if s.floors==5 else 42 if s.floors<8 else 65 if s.floors<13 else 83):return None
    return (k//100)%4

import copy
EXTRA=(
 ('eee7d9 37545c b14237 253844','d9dce0 404864 e1a038 353548','e3e9e0 4b665c 489982 263d3d','f8ede1 7d6656 a65335 433a38'),
 ('923f32 ffe8ca 864a33 bfa38c','c48a56 f9e7cd 864137 c1a484','874f48 ebdccf 613435 bca395','cd6644 f6d9b0 863e31 c69572'),
 ('e1c9af c29375 f9eedb 766254','d2d1c9 a5a9a7 f4f3e9 596568','e3c4af bb9485 f7e2cb 755951','dfd9c1 bcb298 f6f0dd 786858'),
 ('32847f e9e5d7 243f51 d78e43','f4e7cd 9c4746 343b4c d5894b','c95c33 3b536e e3d9c4 f2b442','5c7285 ebd99d 384050 c4553b'))
def palette(seed,style):
    rng=random.Random(seed^0x526c)
    scheme=rng.choice(SCHEMES[style]+EXTRA[style]).split()
    warmth=rng.uniform(-.07,.07)
    colors=[]
    for code in scheme:
        gain=rng.uniform(.91,1.08)
        colors.append(tuple(min(255,round(c*(gain+shift))) for c,shift in zip(bytes.fromhex(code),(warmth,0,-warmth)))+(255,))
    return colors+[(255,255,255,255),ps.finishes.colors(seed)[2],(115,126,135,255),(69,73,83,255),(236,218,186,255)]

def split(r,u,level):
    """Accept a single chord only. Both child outlines share its exact endpoints."""
    dist=r@u-level
    if min(abs(dist))<.08 or np.count_nonzero(dist*np.roll(dist,-1)<0)!=2:return
    halves=[[],[]]
    for i,p in enumerate(r):
        j=i-1
        if dist[i]*dist[j]<0:
            q=p+(r[j]-p)*(dist[i]/(dist[i]-dist[j]))
            for out in halves:out.append(q)
        halves[int(dist[i]>0)].append(p)
    result=[]
    for out in halves:
        a=np.array(out);e=np.roll(a,-1,axis=0)-a
        if min(np.linalg.norm(e,axis=1))<1.27 or (a[:,0]@e[:,1]-a[:,1]@e[:,0])<132:return
        result.append(a)
    return result

def wings(s,box):
    r=s.ring
    f=int(s.floors)
    c,u,a,b=box
    seed=int(s.seed*1000000007)
    rng=random.Random(seed^0x8919)
    single=[(s,{},0)]
    if f<6 or a<9 or b<3.4:return single
    if u[0]<0:u=-u
    if abs(a-b)<1.5 and rng.randrange(2):u=np.array([-u[1],u[0]]);a,b=b,a
    span=2*a
    start=c@u-a
    step=rng.randint(2,min(4,f-4))
    for parts in ([3,2] if span>=33 else [2]):
        for attempt in range(7):
            fractions=[rng.uniform(.27,.36),rng.uniform(.63,.73)] if parts==3 else [rng.uniform(.41,.59)]
            cuts=[start+span*t for t in fractions]
            outlines=[];rest=r
            for cut in cuts:
                pair=split(rest,u,cut)
                if not pair:break
                left,rest=pair
                outlines.append(left)
            if len(outlines)!=parts-1:continue
            outlines.append(rest)
            if parts==2:drops=[0,step]
            else:
                mid=max(1,step//2)
                drops=rng.choice([[step,0,step],[step,mid,0],[0,step,mid],[mid,0,step]])
            if rng.getrandbits(1):drops=drops[::-1]
            res=[]
            edges=np.roll(r,-1,axis=0)-r
            lens=np.linalg.norm(edges,axis=1)
            front=next((i for i in [s.front,s.sign,*list(s.street or ())] if i is not None and 0<=i<len(r) and lens[i]>=9),int(lens.argmax()))
            for index,outline in enumerate(outlines):
                child=copy.copy(s)
                child.ring=outline
                child.floors=f-drops[index]
                child.height=.46+(s.height-.46)*child.floors/f
                child.front=-1
                seams={}
                for j,p in enumerate(outline):
                    q=outline[(j+1)%len(outline)]
                    for k,cut in enumerate(cuts):
                        if max(abs(p@u-cut),abs(q@u-cut))<1e-5:
                            seams[j]=f-drops[k if index>k else k+1]
                    if j in seams:continue
                    if np.linalg.norm(q-p)>4.5 and abs(np.dot((q-p)/np.linalg.norm(q-p),edges[front]/lens[front])-1)<1e-6:
                        if np.linalg.norm((p+q-r[front]*2)*.5-edges[front]*.5)<lens[front]*.5+.001:
                            child.front=j
                res.append((child,seams,index))
            return res
    return single

def draw(m,s,r,z0,top,lite,materials,style,seams=None,wing=0):
    seed=int(s.seed*1000000007)
    rng=random.Random(seed)
    colors=palette(seed,style)
    if wing==1 and style==3:colors[:4]=[colors[1],colors[3],colors[2],colors[0]]
    if wing and style==0:colors[2]=palette(seed+wing*67,style)[2]
    tokens=[(materials.index(MAT),col) for col in colors]
    edges=np.roll(r,-1,axis=0)-r
    lens=np.linalg.norm(edges,axis=1)
    front=next((i for i in [s.front,s.sign,*list(s.street or ())] if i is not None and 0<=i<len(r) and lens[i]>=9),int(lens.argmax()))
    if seams is not None:front=s.front
    f=int(s.floors)
    base=top-s.height+.46
    h=(top-base)/f
    period=rng.choice([4,5,6])
    for idx,(a,e,L) in enumerate(zip(r,edges,lens)):
        dx,dy=e/L
        axis=np.array([[dx,dy,0],[dy,-dx,0],[0,0,1]])
        origin=(*a,0.)
        n=max(1,round(L/(3.25 if style!=1 else 3.62)))
        w=L/n
        points=[];tiles=[];ids=[]
        def q(A,B,C,D,t,col):
            points.append((A,B,C,D));tiles.append(t);ids.append(col)
        def panel(x,X,y,z,Z,t,col):
            q((x,y,z),(X,y,z),(X,y,Z),(x,y,Z),t,col)
        def block(x,X,y,Y,z,Z,t,col):
            panel(x,X,Y,z,Z,t,col)
            panel(X,x,y,z,Z,t,col)
            for xx,lo,hi in [(x,y,Y),(X,Y,y)]:
                q((xx,lo,z),(xx,hi,z),(xx,hi,Z),(xx,lo,Z),t,col)
            for zz,lo,hi in [(Z,Y,y),(z,y,Y)]:
                q((x,lo,zz),(X,lo,zz),(X,hi,zz),(x,hi,zz),t,col)
        def stack(x,X,start,end,shape):
            # A continuous swept profile with genuine side returns, soffit and cap.
            if shape=='bow':
                steps=4 if lite or (sum(lens)*f>2250 and seams) or f>=21 or len(r)>10 else 8
                path=[(x+(X-x)*(.5-.5*math.cos(i*math.pi/steps)),.075+1.24*math.sin(i*math.pi/steps)) for i in range(steps+1)]
            elif shape=='bevel':
                path=[(x,.065),(x+.47,.94),(X-.47,.94),(X,.065)]
            else:path=[(x,.06),(x,1.03),(X,1.03),(X,.06)]
            floor=start*h+base
            ceiling=end*h+base
            for i,((l,d),(u,D)) in enumerate(zip(path,path[1:])):
                def strip(z,Z,t,col):
                    q((l,d,z),(u,D,z),(u,D,Z),(l,d,Z),t,col)
                for k in range(start,end):
                    z=base+h*k
                    band=.18 if style!=1 else .36
                    t=(12 if shape=='box' and i==1 else 8)+((seed+k*3+idx+i)%4)
                    if style==0:t=t|1
                    if style==1:t=t&~1
                    strip(z,z+h if lite else z+h-band,t,4 if (k+i+seed)%7 else 5)
                    if not lite:strip(z+h-band,z+h,2 if style==1 else 0,1 if style==1 else 3)
                if u-l>.001:
                    q((l,d,ceiling),(u,D,ceiling),(u,0,ceiling),(l,0,ceiling),3,6)
                    q((l,0,floor),(u,0,floor),(u,D,floor),(l,d,floor),0,3)
        if seams and idx in seams:
            # Expose only the wall above the roof of the lower neighbour.
            for k in range(seams[idx],f):
                z=base+k*h
                panel(0,L,0,z,z+h,1 if style in (1,2) else 0,1 if style==1 else 0)
                for j in range(n):
                    x=(j+.5)*w
                    panel(x-.24*w,x+.24*w,.04,z+.28*h,z+.81*h,4,5)
            if points:m.quads(np.asarray(points,float)@axis+origin,UV[tiles],np.asarray(ids,np.int64),tokens)
            continue
        panel(0,L,0,z0,base,2,3)
        if idx==front:
            # Existing ground floor modules keep shops, signage and entry doors.
            P,U,I=ps.pattern(ps.STYLES[0],n,1,(seed+wing*13)%53,True,bool(s.shop or seed%3),lite,False)
            xyz=P*np.array([w/3.2,-1,h/3])
            xyz[:,2]+=base
            m.quads(xyz@axis+origin,U,I,[(materials.index(name),(255,255,255,255)) for name in ps.MATS])
        central=n//2
        classic=style in (1,2)
        for j in range(n):
            x=j*w;X=x+w
            main=idx==front or L>=max(lens)*.72
            bay=(n>=3 and main and (j in (0,n-1) if style==1 else (j+1)%period==2))
            if style==1 and n>=9 and j in (central-2,central+2):bay=True
            if style==2:bay=main and n>=6 and j in (2,n-3)
            if style==3:bay=n>=5 and main and j==central
            start=2 if style in (1,3) and f>8 else 1
            end=f-(2 if style==3 and f>4 else 1 if classic else 0)
            if bay and end>start:
                shape=('box','bow','bevel','bevel')[style]
                stack(x+.18,X-.18,start,end,shape)
            for k in range(int(idx==front),f):
                z=base+k*h
                if style==0:col=2 if (j+idx)%period==2 and (k<3 or k>=f-3) else int(k<f*.34)
                elif style==1:col=1 if (abs(j-central)<=1 and n>=6) or (wing==1 and j==central) or k<2 or k==f-1 else 0
                elif style==2:col=1 if k<2 or j%5==0 else 0
                else:col=2 if k==f//2 else (int(k>f*.62)+int(j>=n*.68)*2)%4
                tile=1 if classic and k>1 else 2 if classic else 0
                panel(x,X,0,z,z+h,tile,col)
                if bay and start<=k<end:continue
                if L<2.3:continue
                half=min(w*.30,1.06 if style!=3 else .85)
                cx=(x+X)/2
                t=(6 if style==3 else 4+(seed+j+k*7)%2)
                bottom=z+h*(.17 if style==3 else .27)
                panel(cx-half,cx+half,.042,bottom,z+h*.83,t,4 if (seed+j+3*k)%5 else 5)
                if not lite and classic:
                    panel(cx-half-.075,cx+half+.075,.068,bottom-.095,bottom,2,3)
            if classic and main and not lite and j>0:
                block(x-.105,x+.105,.008,.16,base+h,top,2,1 if style==1 else 2)
        if classic:
            for z in [base+h,top-1.04*h,top-.22]:
                block(.025,L-.025,.002,.23,z,z+.16,2,1 if style==1 else 2)
        if L>8 and (idx==front or (not seams and L>=max(lens)*.88)) and (not seams or (style!=2 or wing!=1)):
            width=min(L*.44,2.25*w)
            center=(central+.5)*w if n%2 else L/2
            l=center-width/2;u=center+width/2
            if style==2 and seams and n<6:
                # Tapered zinc roof over the taller end wings.
                inset=min(1.,L*.09)
                foot=[(.07,.18,top),(L-.07,.18,top),(L-.07,-3.4,top),(.07,-3.4,top)]
                peak=[(inset,-.7,top+1.8),(L-inset,-.7,top+1.8),(L-inset,-2.6,top+1.8),(inset,-2.6,top+1.8)]
                for k in range(4):q(foot[k-1],foot[k],peak[k],peak[k-1],3,5)
                q(*peak,3,6)
                if not lite:
                    for j in range(n):
                        x=(j+.5)*w
                        q((x-.49,.048,top+.34),(x+.49,.048,top+.34),(x+.44,-.42,top+1.3),(x-.44,-.42,top+1.3),7,6)
            elif classic:
                # Bays stand forward of the cornice. Keep the ground floor on the map outline.
                if style==2 and n>=6:
                    for j in (0,n-2):
                        left=j*w+.11;right=(j+2)*w-.11
                        height=top+h*(.72 if (seed+j)%3 else 1.08)
                        block(left,right,.012,.75,base+h,top,1,0)
                        block(left-.075,right+.075,-1.65,.755,top,height,1,0)
                        for k in range(1,f+1):
                            z=base+k*h
                            for x in (left+w*.53,right-w*.53):
                                panel(x-.77,x+.77,.79,z+.2*h,z+.65*h,4,4)
                            if k in (2,f-2,f):block(left,right,.66,.84,z,z+.14,2,1)
                        for x in (left,right-.18):block(x,x+.18,.68,.85,top,height,2,2)
                        # Four slopes of a zinc-clad truncated hip roof.
                        foot=[(left-.16,.93,height),(right+.16,.93,height),(right+.16,-1.85,height),(left-.16,-1.85,height)]
                        peak=[(left+.66,.21,height+1.61),(right-.66,.21,height+1.61),(right-.66,-1.13,height+1.61),(left+.66,-1.13,height+1.61)]
                        for k in range(4):q(foot[k-1],foot[k],peak[k],peak[k-1],3,5)
                        q(*peak,3,6)
                levels=1+seed%2 if style==1 and n>=5 else 0
                if levels:
                    # Same centred portal for even and odd numbers of bays.
                    l=(central-1)*w+.13;u=(central+2)*w-.13
                    center=(l+u)/2;width=u-l
                    block(l,u,.019,.70,base+h,top,1,1)
                    block(l,u,-2.25,.70,top,top+levels*h,1,1)
                    for k in range(1,f+levels):
                        z=base+k*h
                        for x in (center-w,center,center+w):
                            panel(x-.88,x+.88,.762,z+h*.24,z+h*.81,4 if k%3 else 5,4)
                            if k>=f-3:panel(x-.88,x+.88,.741,z,z+.22*h,1,0)
                        if k in (1,2,f-3,f):block(l-.06,u+.06,.71,.97,z,z+.14,2,3)
                    for x in (l,u-.24,center-.53*w,center+.53*w-.24):
                        block(x,x+.24,.708,.86,base+h,top+levels*h,2,3)
                crown=top+levels*h
                high=crown+min(2.5,h*.78)
                block(l,u,-1.45,.90,crown-.02,high,1,1 if style==1 else 0)
                block(l+.32,u-.32,-1.33,.76,high,high+.36,2,2)
                for x in (l-.035,u-.305):block(x,x+.34,.025,.99,crown,high+.08,2,1 if style==1 else 2)
                # Arched glazed transom in a stone archivolt.
                for i in range(8):
                    def at(j,radius):
                        t=math.pi*(1-j/8)
                        return (center+width*.35*radius*math.cos(t),.93,crown+.19+radius*(high-crown-.29)*math.sin(t))
                    q(at(i,.81),at(i+1,.81),at(i+1,1),at(i,1),2,3)
                    A=at(i,.81);B=at(i+1,.81)
                    q((A[0],.93,crown+.09),(B[0],.93,crown+.09),B,A,7,5)
            else:
                block(l,u,-1.85,-.25,top,top+(.85 if style==0 else 1.65),3,3)
        P=np.asarray(points,float)@axis+origin
        m.quads(P,UV[tiles],np.asarray(ids,np.int64),tokens)
