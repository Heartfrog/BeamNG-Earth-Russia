"""Modular cellars, wineries and farm halls on their input footprints."""
import numpy as np
import moldova,geurban,russian
from mdcentral import Kit,arch

def grape(a,x,z):
    a.block(x,.123,2.74,.21,z-.84,z+.88,16)
    a.block(x,.238,2.61,.036,z-.76,z+.8,7)
    a.rod((x-.16,.31,z+.21),(x+.18,.31,z+.69),.038,2)
    a.q([a.pt(x+u,.33,z+v) for u,v in [(-.54,.59),(-.26,.36),(.02,.4),(-.22,.67)]],7,8)
    for j in range(3):
        for i in range(3-j):
            a.ball(x+(i-1+j*.5)*.325,.299,z+.16-j*.307,.155,.152,6)

def cellar(a,L,z,Z,main,k,n):
    count=max(1,min(32,round(L/3.83)))
    w=L/count;h=(Z-z)/n
    for i in range(count):
        x=(i+.5)*w
        for f in range(n):
            base=z+f*h
            a.panel(i*w,(i+1)*w,0,base,base+h,28 if f==0 else 3,9 if f==0 else 1)
            if w<2 or h<2.1:continue
            gate=not f and main and i==count//2
            d=min(2.68 if gate else 1.47,w*.69,h*.75)
            sill=base+(.025 if gate else .81)
            height=min(h-.55-(sill-base),3.48 if gate else 2.56)
            if height<=d*.6:continue
            if a.lite:
                a.panel(x-d/2,x+d/2,.052,sill,sill+height,7,13 if gate else 4)
                continue
            arch(a,x,.052,sill,d,height,1,13 if gate else 4)
            if gate:
                for j in (-1,1):
                    a.panel(x+j*d*.24-d*.23,x+j*d*.24+d*.23,.076,sill,sill+height-d*.48,0,13)
                    for b in (.34,height-d*.54-.25):a.block(x+j*d*.256,.10,d*.38,.05,sill+b,sill+b+.078,11)
                a.block(x,.12,.061,.061,sill,sill+height,11)
                a.block(x,.17,.39,.22,sill+height-.06,sill+height+.38,2)
            else:
                a.block(x,.087,.075,.08,sill,sill+height,1)
                a.block(x,.088,d,.072,sill+height*.61,sill+height*.61+.073,1)
                a.block(x,.16,d+.46,.36,sill-.16,sill,1)
        if w>=2.2:a.block(i*w+.114,.085,.31,.26,z,Z-.19,1,28)
    a.block(L*.5,.084,L,.36,Z-.26,Z,1)
    if not main or L<6:return
    c=(count//2+.5)*w
    a.block(c,.035,3.23,.28,Z-.09,Z+1.89,9,28)
    a.block(c,.06,3.54,.45,Z+1.88,Z+2.08,1)
    a.block(c,.08,2.96,.43,Z+2.08,Z+2.23,16)
    if not a.lite:grape(a,c,Z+.95)
    if a.lite or w<3.25 or count<3:return
    for s in (-1,1):
        x=c+s*w*.63
        if not .6<x<L-.6:continue
        a.turn(x,.53,[(z,.33,13),(z+.27,.39,13),(z+.34,.40,11),(z+.73,.4,13),
            (z+.79,.39,11),(z+1.02,.33,13),(z+1.08,.34,2)],10)

def farm(a,L,z,Z,main,mode,k):
    count=max(1,min(45,round(L/5.52)))
    w=L/count;h=Z-z
    press=mode=='press'
    shade={'shed':14,'barn':7,'grain':9,'press':1}[mode]
    door=(3,5,16,15)[k//73%4]
    for i in range(count):
        x=i*w;c=x+w*.5
        a.panel(x,x+w,0,z,Z,29 if mode=='barn' else 28 if press else 11,shade)
        if w<2.15:continue
        load=main and (i==count//2 or mode=='shed' and i%2==0 or press and i%4==1)
        if load:
            d=min(w*.407,2.42)
            t=z+min(h*.79,4.39)
            for s in (-1,1):
                X=c+s*d*.5
                a.panel(X-d*.49,X+d*.49,.06,z+.01,t,0,door)
                if not a.lite:
                    a.rod((X-d*.46*s,.112,z+.16),(X+d*.46*s,.112,t-.13),.067,14)
                    a.block(X,.09,d,.065,t-.19,t-.09,11)
            a.block(c,.12,.094,.15,z,t,11)
            a.block(c,.19,d*2+.23,.46,t,t+.16,5)
        else:
            a.panel(x+w*.13,x+w*.87,.045,z+h*.54,z+h*.8,8 if press else 4,8 if press else 3)
            a.block(c,.11,w*.82,.31,z+h*.54-.09,z+h*.54,1)
        if not a.lite:a.block(x+.098,.093,.22,.19,z,Z,14)
    if L>.5:a.block(L*.5,.12,L,.32,Z-.21,Z,5 if not press else 16)

def tanks(a,r,e,L,top,k,mode):
    # Upper halves of integrated silos and fermentation vessels, wholly over
    # the mapped building. Keep the yard open for vehicles.
    j=int(L.argmax())
    a.wall(r.mean(0),e[j]/L[j])
    w,d=max(L),min(L)
    R=min(2.92,d*.214,w/9)
    if R<1.14:return
    n=min(5,int(w/(R*2.5)))
    h=R*(2.7 if mode=='grain' else 1.32)
    for i in range(n):
        x=(i-(n-1)*.5)*R*2.39
        H=top+h*(1 if mode=='grain' else 1-.16*(i%2))
        a.turn(x,0,[(top-.2,R,5),(H-.27,R,14),(H,R*1.026,5),(H+R*.37,.24,5 if mode=='grain' else 8)],16)
        if not a.lite:
            for b in np.arange(top+.29,H-.36,1.06):
                a.turn(x,0,[(b,R*1.012,5),(b+.071,R*1.012,5)],16)
            a.block(x,0,.43,.43,H+R*.36,H+R*.48,11)
    if mode=='grain':
        a.block(0,0,(n-1)*R*2.39+1.4,.69,top+h+R*.48,top+h+R*.48+.49,5)
        a.block(-w*.34,-R*1.17,1.8,1.64,top-.1,top+h+R*.6+1.,9,28)
        a.block(-w*.34,-R*1.17,2.12,1.95,top+h+R*.6+1.,top+h+R*.6+1.26,16)
    else:
        a.block(0,R+.34,(n-1)*R*2.39+.4,.21,top+.54,top+.74,5)
        for i in range(n):
            a.block((i-(n-1)*.5)*R*2.39,R,.23,.82,top+.53,top+.75,5)

def enclosed(s,r):
    if s.south_form not in ('press','grain') or s.roof!='flat' or len(r)!=4:return False
    L=np.linalg.norm(np.roll(r,-1,axis=0)-r,axis=1)
    return min(L)>9 and 21<max(L)<75 and min(L)<32 and geurban.rectangle(r)

def envelope(m,s,r,z0,z,mats,tok=None):
    e=np.roll(r,-1,axis=0)-r
    a=Kit(True)
    complex_yard(a,r,e,np.linalg.norm(e,axis=1),z+s.height,z0,z,moldova.shared.seed(s),s.south_form,True)
    a.flush(m,mats,tok)

def complex_yard(a,r,e,L,top,z0,z,k,mode,simple=False):
    # Divide the rectangle into two wings and a lower service court.
    # The retaining wall follows the collision footprint on all four sides.
    j=int(L.argmax())
    u=e[j]/L[j];o=r.mean(0)
    w,d=max(L),min(L)
    span=w*.58
    wing=(w-span)/2
    h=max(3.,top-z)
    grain=mode=='grain'
    for sign in (-1,1):
        a.wall(o,u)
        cx=sign*(w-wing)*.5
        a.block(cx,0,wing,d,z0,z,14,28)
        if simple:
            a.block(cx,0,wing,d,z,top+.21,9,28)
            continue
        for face,width in enumerate(a.sides(cx,0,wing,d)):
            origin,axis=a.a,a.u
            a.wall(origin-axis*width*.5,axis)
            farm(a,width,z,top,face==0,'grain' if grain else 'press',k)
            a.wall(origin,axis)
        a.block(cx,0,wing+.21,d+.36,top,top+.21,5 if grain else 16)
    a.wall(o,u)
    a.block(0,0,span,d,z0,z+.87,9,28)
    a.block(0,0,span,d+.11,z+.87,z+1.04,14)
    # A covered rear manifold and separate tanks with access paths between them.
    a.block(0,-d*.39,span,d*.22,z+.98,z+h*.81,14,11)
    a.block(0,-d*.39,span,d*.23,z+h*.81,z+h*.81+.24,5)
    R=min(2.85,d*.29,span/5.26)
    n=min(5,max(2,int(span/(R*2.21))))
    step=(span-.65)/n
    H=top+(R*2.26 if grain else R*.89)
    y=d*.089
    for i in range(n):
        x=(i-(n-1)*.5)*step
        Z=H if grain else H-R*.39*(i%2)
        a.turn(x,y,[(z+1.03,R,5),(z+1.32,R,5),(Z-.38,R,14),(Z,R*1.02,5),
                    (Z+R*.39,.31,5 if grain else 8)],16)
        a.block(x,y,.49,.49,Z+R*.38,Z+R*.52,11)
        if a.lite:continue
        for b in np.arange(z+1.67,Z-.36,1.22):
            a.turn(x,y,[(b,R*1.012,5),(b+.074,R*1.012,5)],16)
        a.block(x,y+R+.04,.094,.096,z+1.13,Z-.19,5)
        a.block(x,y+R-.05,.11,.36,Z-.21,Z-.11,5)
        a.block(x,y+R+.24,.17,.68,z+1.6,z+1.77,5)
    a.block(0,y+R+.49,span,.20,z+1.61,z+1.8,5)
    if grain:
        a.block(0,y,span+.85,.7,H+R*.49,H+R*.49+.59,5)
        a.block(span*.5+.96,y,2.2,2.12,top+.17,H+R*.56+1.16,9,28)
        a.block(span*.5+.96,y,2.5,2.46,H+R*.56+1.16,H+R*.56+1.42,16)
        a.panel(span*.5+.12,span*.5+1.81,y+1.073,H-.52,H+.93,8)
    elif not a.lite:
        for x in np.arange(-span*.5+.25,span*.5,.97):
            a.block(x,d*.5,.06,.065,z+1,z+1.72,15)
        a.block(0,d*.5,span,.081,z+1.69,z+1.77,15)

def draw(m,s,r,z0,top,lite,mats):
    a=Kit(lite)
    mode=s.south_form;k=moldova.shared.seed(s)
    e=np.roll(r,-1,axis=0)-r
    L=np.linalg.norm(e,axis=1)
    front=s.front if s.front in range(len(r)) and L[s.front]>=6 else int(L.argmax())
    z=top-s.height
    if enclosed(s,r):
        complex_yard(a,r,e,L,top,z0,z,k,mode)
        a.flush(m,mats)
        return True
    for j,(p,u,w) in enumerate(zip(r,e,L)):
        if w<.05:continue
        a.wall(p,u/w)
        a.panel(0,w,0,z0,z,28,14)
        if mode=='cellar':cellar(a,w,z,top,j==front,k,s.floors)
        else:farm(a,w,z,top,j==front,mode,k)
    regular=min(L)>4 and geurban.rectangle(r)
    pitch=regular and (mode in ('cellar','barn','shed') or s.roof in ('gabled','hipped'))
    if pitch:
        russian.pitched(a,r,top,s.roof=='hipped',27 if mode=='cellar' else 11,28,9,False,
                        roof_col=16 if mode=='cellar' else (3,5,16,14)[k//29%4])
    elif mode in ('grain','press') and s.roof=='flat':
        if regular:tanks(a,r,e,L,top,k,mode)
        elif 4<len(r)<=30:
            # A short line of vats can still fit on a stepped hall. Inscribe
            # a rectangle in a roof strip without bridging reentrant corners.
            from polygon import Path
            j=int(L.argmax())
            u=e[j]/L[j];v=np.array([-u[1],u[0]])
            width=min(L[j]*.78,23.)
            if width>11:
                origin=r[j]+e[j]/2
                ring=np.array([origin+u*dx+v*dy for dx,dy in
                    [(-width/2,.6),(width/2,.6),(width/2,8.),(-width/2,8.)]])
                edge=np.roll(ring,-1,axis=0)-ring
                probes=ring[:,None,:]+edge[:,None,:]*np.linspace(0,1,26)[None,:,None]
                if np.all(Path(r).contains_points(probes.reshape(-1,2))):
                    tanks(a,ring,edge,np.linalg.norm(edge,axis=1),top,k,mode)
    a.flush(m,mats)
    return pitch
