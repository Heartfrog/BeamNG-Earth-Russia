"""Georgian apartment shells and small details, in tile-local metres."""
import math,random
import numpy as np

KINDS=('ribbon','screen','hillside','unfinished')
COLORS=['ffffff','eee5d5','393e43','97b2b7','955d40','a39580','62686b','c5c6ba',
        '364e5b','435d35','788d45','60763d','396079','b97151','ede9d9','9d4350']

def rectangle(r):
    if len(r)!=4:return False
    e=np.roll(r,-1,axis=0)-r
    u=e/np.linalg.norm(e,axis=1)[:,None]
    return max(abs((u*np.roll(u,1,axis=0)).sum(1)))<.045

def select(s,k,area,short,relief):
    if s.roof!='flat' or not 3<=s.floors<=25 or not 2.35<=s.height/s.floors<=4.35:return ''
    if short<7 or area<105 or not rectangle(s.ring):return ''
    if s.cls=='construction' and relief<2.2 and area<1200 and s.floors<=14:return 'unfinished'
    if s.cls not in ('residential','apartments') or s.plain or s.windows is False:return ''
    if relief>=2.2:return 'hillside'
    city=getattr(s,'ge_city',False)
    year=getattr(s,'ge_year',0) or 0
    if year and year<2000:return ''
    roll=(k//113)%100
    if not year and s.floors<=14 and area<1200 and 87<=roll<(90 if city else 88):return 'unfinished'
    if year>=2000 or (city and (s.floors>=12 or 20<=roll<60)):
        return 'screen' if (k//43)%2 else 'ribbon'
    return ''

def disk(a,c,r,z,col):
    for i in range(0,12,2):
        def p(j):return (c[0]+r*math.cos(j*math.pi/6),c[1]+r*math.sin(j*math.pi/6),z)
        a.q([(*c,z),p(i),p(i+1),p(i+2)],7,col)

def tank(a,c,r,z,h,col):
    for low,high,radius,color in ((0,h,r,col),(h,h+.09,r*.89,col),(h+.09,h+.16,r*.32,2)):
        for i in range(12):
            def pt(j,v):return (c[0]+radius*math.cos(j*math.pi/6),c[1]+radius*math.sin(j*math.pi/6),z+v)
            a.q([pt(i,low),pt(i+1,low),pt(i+1,high),pt(i,high)],7,color)
        disk(a,c,radius,z+high,color)

def rooftop(a,r,top,k,modern=False):
    if not rectangle(r):return
    L=np.linalg.norm(np.roll(r,-1,axis=0)-r,axis=1)
    if min(L)<6:return
    j=int(L.argmax());u=(r[(j+1)%4]-r[j])/L[j]
    a.wall(r.mean(0),u)
    rng=random.Random(k^0xade)
    if rng.random()<(.32 if modern else .76):
        x=L[j]*.26
        for i in range(1+int(L[j]>16 and rng.random()<.52)):
            c=a.pt(x-1.82*i,.55,0)[:2]
            tank(a,c,.58+rng.random()*.18,top,1.12+rng.random()*.47,rng.choice((2,8,12)))
    if a.lite:return
    x=-.28*L[j]
    if rng.random()<.82:
        # Shallow paraboloid with a short mast and a pitched rim.
        a.box(x-.054,x+.054,-.054,.054,top,top+.84,7,6,True)
        h=top+.81
        def rim(i):
            t=i*math.pi/5
            return a.pt(x+.49*math.cos(t),.15-.26*math.sin(t),h+.41*math.sin(t))
        for i in range(0,10,2):
            q=[a.pt(x,0,h),rim(i),rim(i+1),rim(i+2)]
            a.q(q,7,14);a.q(q[::-1],7,7)
    if modern or k%3:
        for i in range(2):
            xx=x+i*1.21
            a.box(xx,xx+1,-2.02,-1.28,top,top+.74,15,7,True)

def foliage(a,x,d,z,h,k):
    rng=random.Random(k)
    for j in range(2):
        dx=x
        for i in range(10):
            y=z+i*h/10
            end=dx+rng.uniform(-.085,.085)
            def p(b,t):return a.pt(b,d+j*.022,t)
            a.q([p(dx,y),p(dx+.026,y),p(end+.026,y+h*.102),p(end,y+h*.102)],7,9)
            w=rng.uniform(.14,.34)*(1 if (i+j)%2 else -1)
            v=y+rng.uniform(.04,.17)
            q=[p(dx,y),p(dx+w*.62,v-.10),p(dx+w,v+.1),p(dx+w*.26,v+.16)]
            a.q(q if w>0 else q[::-1],7,rng.choice((11,16,17)))
            dx=end

def slab(a,r,z,h,col,shade=None):
    a.q([(*p,z+h) for p in r],7,col if shade is None else shade)
    a.q([(*p,z) for p in r[::-1]],7,col if shade is None else shade)
    for x,y in zip(r,np.roll(r,-1,axis=0)):
        a.q([(*x,z),(*y,z),(*y,z+h),(*x,z+h)],7,col)

def facade(a,r,lo,hi,t,col):
    for x,y in zip(r,np.roll(r,-1,axis=0)):
        a.q([(*x,lo),(*y,lo),(*y,hi),(*x,hi)],t,col)

def frame(a,r,g,top,f,k,front):
    # Full concrete slabs and an enclosed core behind incomplete outer walls.
    center=r.mean(0);h=(top-g)/f
    core=center+(r-center)*.31
    facade(a,core,g,top,6,6)
    for b in range(f+1):slab(a,r,g+b*h-.19,.19,7,6 if b==f else 2)
    for j,(x,y) in enumerate(zip(r,np.roll(r,-1,axis=0))):
        L=np.linalg.norm(y-x);a.wall(x,(y-x)/L)
        n=max(2,round(L/4.1));w=L/n
        for i in range(n):
            l=i*w;v=l+w
            a.box(l,l+.32,-.32,0,g,top-.19,7,7,True)
            if not a.lite and (i+j)%2==0:
                for off in (.07,.22):a.box(l+off,l+off+.027,-.15,-.12,top,top+.7,7,2,True)
            for b in range(f):
                lo=g+h*b
                chance=(k//17+23*i+47*b+61*j)%100
                if b and chance>88-72*b/f:continue
                height=h-.20 if not b or chance<28 else .55+h*.34
                door=not b and j==front and i==n//2
                if a.lite and not door:
                    a.panel(l+.33,v-.03,-.06,lo,lo+height,0)
                    continue
                if door:
                    a.panel(l+.34,v-.03,-.11,lo,lo+height,6)
                    a.panel(l+w*.32,l+w*.75,-.07,lo,lo+2.25,11)
                elif not b or height<h-.21:
                    a.box(l+.33,v-.03,-.24,-.06,lo,lo+height,0,0,True)
                else:
                    a.box(l+.33,v-.03,-.24,-.06,lo,lo+.85,0,0,True)
                    a.box(l+.33,l+w*.43,-.24,-.06,lo+.85,lo+height,0,0,True)
                    a.box(v-.55,v-.03,-.24,-.06,lo+.85,lo+height,0,0,True)

def build(m,s,r,z0,top,lite,materials,kind,k,tok):
    from gehomes import Kit
    a=Kit(lite);f=s.floors;g=top-s.height
    colors=COLORS.copy()
    colors[1]=('f6f0dd','dadbd7','efe0cf','fff9f0')[k//73%4]
    colors[4]=('81543a','a86241','b7946c','506b67')[k//59%4]
    colors[3]=('adc6cc','72959f','839697','83a3bf')[k//29%4]
    center=r.mean(0)
    L=np.linalg.norm(np.roll(r,-1,axis=0)-r,axis=1)
    front=s.front if s.front in range(4) else int(L.argmax())
    if kind=='unfinished':
        if tok is not None:return False
        facade(a,r,z0,g,6,6)
        frame(a,r,g,top,f,k,front)
        a.flush(m,materials,colors,None)
        return True
    hill=kind=='hillside'
    if hill:
        # Three receding retaining courses follow the original lot, even on a rotated site.
        base=r
        setback=2.68/min(L)
        for level,(low,high) in enumerate(((z0,g-3.05),(g-3.05,g-1.52),(g-1.52,g))):
            if low>=high:continue
            for x,y in zip(base,np.roll(base,-1,axis=0)):
                span=np.linalg.norm(y-x);a.wall(x,(y-x)/span)
                n=max(1,round(span/3.5))
                for i in range(n):
                    a.panel(i*span/n,(i+1)*span/n,0,low,high-.14,2,0)
            slab(a,base,high-.14,.14,5)
            base=center+(r-center)*(1-(level+1)*setback/3)
        r=base
        if tok is not None:
            facade(a,r,g,top,7,0)
            a.q([(*p,top) for p in r],7,0)
            a.flush(m,materials,colors,tok)
            return True
    else:facade(a,r,z0,g,2,6)
    screen=kind=='screen'
    h=(top-g)/f
    for j,(x,y) in enumerate(zip(r,np.roll(r,-1,axis=0))):
        length=np.linalg.norm(y-x);a.wall(x,(y-x)/length)
        n=max(2,round(length/3.38));w=length/n
        for i in range(n):
            l=i*w;v=l+w;c=(l+v)/2
            stripe=screen and (i+k)%3==0
            if stripe:a.box(l,l+.25,0,.29,g,top,3,4)
            for b in range(f):
                lo=g+b*h;hi=lo+h
                balcony=b and (not screen or (not stripe and (i+b//2+k)%4!=0))
                if stripe and b:
                    a.panel(l,v,0,lo,hi,3,4)
                    a.panel(l+.56,v-.36,.045,lo+.37,hi-.36,9,0)
                    continue
                a.panel(l,v,0,lo,hi,1,2 if not b or balcony else 1)
                if not b and j==front and i==n//2:
                    a.panel(l+.18,v-.18,.04,g,g+h*.89,11)
                    a.box(l,v,0,1.18,g+h*.89,hi-.05,7,4)
                    continue
                if b and not balcony:
                    a.panel(l+.42,v-.42,.035,lo+.63,hi-.38,9,0)
                else:
                    a.panel(l+(.31 if stripe else .16),v-.16,.035,lo+.19,hi-.28,12 if balcony else 9,3)
                if balcony:
                    d=.82 if screen else .95 if hill else 1.05
                    if lite:
                        a.panel(l,v,d,lo-.10,lo+.09,7,1)
                        a.panel(l,v,d-.04,lo+.09,lo+1.06,12,3)
                        if screen:a.panel(l,l+.16,d+.01,lo+.09,hi-.10,3,4)
                        continue
                    a.box(l,v,0,d,lo-.10,lo+.09,7,1)
                    a.panel(l+.04,v-.04,d-.035,lo+.09,lo+1.02,12 if screen else 7,3)
                    if i==0 or screen:
                        a.q([a.pt(l,d,lo+.09),a.pt(l,0,lo+.09),a.pt(l,0,lo+1.05),a.pt(l,d,lo+1.05)],7,3)
                    if i==n-1 or screen:
                        a.q([a.pt(v,0,lo+.09),a.pt(v,d,lo+.09),a.pt(v,d,lo+1.05),a.pt(v,0,lo+1.05)],7,3)
                    a.panel(l,v,d,lo+1.02,lo+1.10,7,1 if not screen else 2)
                    if screen or hill and i%3==0:
                        a.box(l,l+.16,0,d,lo+.09,hi-.10,3,4,True)
                    elif not lite and (i+3*b+j+k)%9==0:
                        a.box(c-.64,c+.64,d-.22,d+.08,lo+1.08,lo+1.32,7,4,True)
                        a.box(c-.61,c+.61,d-.21,d+.06,lo+1.32,lo+1.58,7,9,True)
                elif b and not lite and (i+7*b+j)%6==0:
                    a.box(l+.42,l+1.12,.04,.34,lo+.15,lo+.68,15)
        a.box(0,length,0,.28 if screen else .99,top-.12,top+.14,7,1)
    slab(a,r,top-.05,.05,6)
    rooftop(a,r,top,k,True)
    a.flush(m,materials,colors,None)
    return True
