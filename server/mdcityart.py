"""Chișinău architecture. Shared Moldovan windows, stone and Romanian fascias."""
import math
import numpy as np
import moldova,tashart,gehomes
MAT=moldova.MAT
COLORS='ffffff f4eee1 bca272 567b81 263641 767573 f6cb67 b87e6d 92aba1 d6c4a7 649fc3 343d45 faf7e9 976749 b3afa0 3d555d 8e5948 a9c1b1 a5b9cb e7cb92 dcaa98 c0b0bd b26e51'.split()

class Kit(tashart.Kit):
    def flush(self,m,mats,tok=None):
        if not self.faces:return
        p,t,k=zip(*self.faces)
        if tok is not None:
            m.quads(np.array(p),np.broadcast_to(gehomes.UV[7],(len(p),4,2)).copy(),np.zeros(len(p),np.int64),[tok])
        else:
            m.quads(np.array(p),moldova.tj.UV[np.where(np.asarray(t)==51,7,t)],np.asarray(k,np.int64),
                    [(mats.index(MAT),tuple(bytes.fromhex(j))+(255,)) for j in COLORS])

    def sides(self,x,y,w,d):
        o,u=self.a,self.u
        c=np.array(self.pt(x,y,0)[:2]);v=np.array([-u[1],u[0]])
        for axis,L,off in [(u,w,-v*d/2),(-u,w,v*d/2),(v,d,u*w/2),(-v,d,-u*w/2)]:
            self.wall(c+off,axis)
            yield L
        self.wall(o,u)

    def colonnade(self,w,z,Z,n,r):
        for x in np.linspace(-w/2+r,w/2-r,n):
            self.turn(x,0,[(z,r*1.33,1),(z+.34,r*1.33,1),(z+.52,r,1),
                (Z-.6,r*.82,0),(Z-.3,r*1.38,1),(Z,r*1.38,1)],8)

def roof_letters(a,h):
    strokes={'C':[(4,6,0,6),(0,6,0,0),(0,0,4,0)],
             'O':[(0,0,4,0),(4,0,4,6),(4,6,0,6),(0,6,0,0)],
             'S':[(4,6,0,6),(0,6,0,3),(0,3,4,3),(4,3,4,0),(4,0,0,0)],
             'M':[(0,0,0,6),(0,6,2,3),(2,3,4,6),(4,6,4,0)]}
    a.block(0,0,27.5,.6,h+.12,h+4.6,1)
    for side in (-1,1):
        for i,letter in enumerate('COSMOS'):
            x=(i-2.5)*4.5-1.44
            for l,z,r,Z in strokes[letter]:
                X,Y=side*(x+l*.72),side*.57
                if z!=Z:
                    a.beam(X,Y,h+.24+z*.62,side*(x+r*.72),Y,h+.24+Z*.62,.20,16)
                else:
                    a.block(side*(x+(l+r)*.36),Y,abs(l-r)*.72+.36,.36,h+.05+z*.62,h+.43+z*.62,16)

def slab(a,x,y,w,d,g,h,n,solid,hotel=False):
    a.block(x,y,w,d,g,h,1)
    if solid:return
    a.block(x,y,w+.38,d+.38,h-.54,h+.13,14)
    if not hotel:a.block(x,y,w*.45,d*.57,h+.1,h+1.4,1,28)
    if hotel:roof_letters(a,h)
    for j,L in enumerate(a.sides(x,y,w,d)):
        if j>1 and not hotel:
            a.panel(-L*.4,L*.4,.04,.6,h-.8,3,1)
            for i in (-1,1):
                X=i*L*.31
                a.block(X,.11,1.8,.17,1,h-.6,14)
                for f in range(1,n):
                    z=.6+f*(h-1.2)/n
                    a.panel(X-.67,X+.67,.22,z+.48,z+1.92,4)
            continue
        bays=max(2,round(L/(3.4 if hotel else 3.05)));b=(L-.8)/bays
        if a.lite:
            for f in range(n):
                z=.42+f*(h-.99)/n
                for i in range(0,bays,3):
                    a.panel(-L/2+.4+i*b,-L/2+.4+min(bays,i+3)*b,.05,z+.68,z+2.36,8)
            continue
        for f in range(n):
            z=.42+f*(h-.99)/n;H=(h-.99)/n
            for i in range(bays):
                X=-L/2+.4+i*b
                t=10 if f==0 and i==bays//2 else 8 if (i+f*3)%7 else 6
                if hotel or i%3:
                    a.panel(X+.1,X+b-.1,.045,z+.41,z+H-.32,t)
                else:
                    a.panel(X+.47,X+b-.47,.045,z+.77,z+H-.42,4)
                    a.block(X+.16,.16,.28,.32,z,z+H,9)
            if f:
                if hotel:
                    if j<2:
                        a.block(0,.49,L,.96,z-.09,z+.57,1)
                        if not a.lite:
                            for i in range(bays):
                                X=-L/2+.4+b*i
                                a.beam(X,.88,z+.48,X+.7,.04,z+H-.08,.105,1)
                else:
                    a.block(0,.34,L,.67,z-.09,z+.67,1 if f%4 else 9)
        if not hotel:
            for i in range(0,bays+1,2):
                a.block(-L/2+.4+b*i,.36,.26,.74,.15,h-.27,0)
        elif j>=2:a.block(0,.16,2.15,.31,1,h-.6,9,28)

def roundhouse(a,g,solid):
    if solid:
        a.turn(0,0,[(g,8,1),(10,8,1),(14,13,1),(75,13,1)],24)
        return
    a.turn(0,0,[(g,8.4,1),(3,8.4,14),(10,6.6,1),(14,12.3,14),(72,12.3,4),(74,13,1),(75,9,14)],32)
    if a.lite:
        for f in range(20):
            z=14+f*2.9
            a.arc(0,0,12.52,z+.76,z+2.9,8,32)
            a.turn(0,0,[(z,14,1),(z+.84,14,1)],32)
        return
    for f in range(20):
        z=14+f*2.9
        a.arc(0,0,12.41,z+.55,z+2.9,8 if f%4 else 6,32)
        a.turn(0,0,[(z,12.36,1),(z+.22,14.1,14),(z+.94,14.1,1),(z+1.03,12.45,0)],32)
        if not a.lite:
            for i in range(16):
                t=i*math.pi/8
                a.beam(13.94*math.cos(t),13.94*math.sin(t),z+.83,12.55*math.cos(t),12.55*math.sin(t),z+2.9,.13,1)
    for t in np.arange(8)*math.pi/4:a.block(8*math.cos(t),8*math.sin(t),.7,.7,g,13,1)

def circus(a,g,solid):
    a.turn(0,0,[(g,25,1),(1,25,14),(2,21,1),(8,21,4),(17,27,1),(19,27,14),
                (19.2,24.8,1),(22,21,3),(24.6,14,3),(26,6,3)],48)
    if solid:return
    a.arc(0,0,21.12,1.64,7.95,8,48)
    for i in range(36):
        t=i*math.tau/36
        def p(r,t,z):return a.pt(r*math.cos(t),-r*math.sin(t),z)
        for side in (-1,1):
            T=t+side*.077
            pts=[p(21.2,t,3),p(23,t,8),p(28.3,T,18.9),p(26.4,T,18.9)]
            if side<0:pts.reverse()
            a.q(pts,28,1)
            a.q(pts[::-1],28,1)
            a.beam(22*math.cos(t),-22*math.sin(t),4.5,28.25*math.cos(T),-28.25*math.sin(T),18.97,.34,1)
        if i%3==0:a.beam(24.9*math.cos(t),24.9*math.sin(t),19.15,6*math.cos(t),6*math.sin(t),26.1,.09,10)
    a.block(0,22,18,5,5.2,5.83,1)

def arch(a,g,solid):
    for i in (-1,1):
        for j in (-1,1):
            a.block(i*4,j*4,2.7,2.7,g,8.45,1,28)
            if not solid:
                for z in (0,5.75):a.block(i*4,j*4,3,3,z,z+.49,1)
    a.block(0,0,10.6,10.6,8.76,13,1,28)
    for L in a.sides(0,0,10.6,10.6):
        for t,T in zip(np.arange(12)*math.pi/12,np.arange(1,13)*math.pi/12):
            x,X=2.67*math.cos(t),2.67*math.cos(T)
            z,Z=5.98+2.67*math.sin(t),5.98+2.67*math.sin(T)
            a.q([a.pt(X,0,Z),a.pt(x,0,z),a.pt(x,0,8.84),a.pt(X,0,8.84)],28,1)
            a.q([a.pt(X,-2.65,Z),a.pt(x,-2.65,z),a.pt(x,0,z),a.pt(X,0,Z)],7,14)
        if solid:continue
        for x in (-4.96,-3.1,3.1,4.96):a.turn(x,0,[(.34,.31,1),(5.92,.31,1)],8)
        for z in (8.64,9.25,12.64):a.block(0,0,L+.66,.83,z,z+.3,0)
        for x in (-4.4,-3,3,4.4):a.block(x,.12,.45,.22,9.53,12.65,1)
        for r,c,Y in [(1.41,2,.13),(1.26,11,.17),(1.15,0,.21)]:
            def pt(t,R):return a.pt(R*math.cos(t),Y,11.07+R*math.sin(t))
            for i in range(1,22,2):a.q([pt(k*math.pi/12,r) for k in (0,i,i+1,i+2)],7,c)
        for i in range(12):
            t=math.pi*i/6
            a.block(.98*math.cos(t),.24,.091,.05,11+.98*math.sin(t),11.15+.98*math.sin(t),11)
        a.block(0,.24,.078,.06,11.04,11.96,11)
        a.block(.29,.24,.63,.06,11.02,11.12,11)

def church(a,g,solid,bell):
    w=13 if bell else 25
    h=10 if bell else 16
    a.block(0,0,w,w,g,h,1,28)
    a.block(0,0,w+.8,w+.8,h-.6,h,0)
    if bell:
        if not solid:
            for L in a.sides(0,0,w,w):
                a.panel(-2.3,2.3,.05,0,7,10)
                a.block(0,.44,6.8,1.2,7,7.5,0)
                for i in (-1,1):a.block(i*2.9,.25,.64,.6,0,7,1)
        a.block(0,0,9.5,9.5,h,21,1)
        a.block(0,0,10.35,10.35,20.4,21,0)
        if not solid:
            for j,L in enumerate(a.sides(0,0,9.5,9.5)):
                a.panel(-2.36,2.36,.07,11.4,18.9,4,11)
                a.colonnade(8.9,10.1,20.4,4,.42)
        z,r,H=21,4.5,10
    else:
        for L in a.sides(0,0,w,w):
            a.block(0,3.1,16,6.3,g,1,14)
            a.block(0,3,16,6,13.8,15,1)
            if not solid:
                a.panel(-2,2,.05,1,8,10)
                for x in np.linspace(-7,7,6):a.turn(x,5.47,[(1,.84,1),(1.64,.67,1),(13.25,.61,0),(13.81,.88,1)],10)
                for x,X in [(-8,0),(0,8)]:
                    a.q([a.pt(x,6,15),a.pt(X,6,15),a.pt(X,6,17.9-abs(X)*.35),a.pt(x,6,17.9-abs(x)*.35)],7,1)
                    a.beam(x,6,18-abs(x)*.35,X,6,18-abs(X)*.35,.21,0)
        z,r,H=16,9.3,19
    a.turn(0,0,[(z,r,1),(z+H*.38,r,1),(z+H*.42,r*1.07,1),(z+H*.48,r*1.07,5),
                (z+H*.72,r*.83,5),(z+H*.87,r*.47,5),(z+H*.9,r*.17,5),(z+H,r*.13,2)],24)
    if not solid:
        a.arc(0,0,r+.04,z+.6,z+.36*H,4,20)
        a.block(0,0,.21,.21,z+H,z+H+2,6)
        a.block(0,0,1.15,.2,z+H+1.1,z+H+1.34,6)

def civic(a,g,solid,palace):
    if palace:
        a.block(0,0,38.6,37,g,3.5,14,28)
        a.block(0,0,35,33,3.5,25,4)
        a.block(0,0,39,37,25,27,1)
        a.block(0,0,28,25,27,28,14)
        if solid:return
        for L in a.sides(0,0,35,33):
            for x in np.linspace(-L/2+2,L/2-2,9):
                for f in range(5):a.panel(x-1.76,x+1.76,.08,4+4.2*f,7.92+4.2*f,8,10)
                for sign in (-1,1):
                    a.beam(x+sign*1.48,.52,3.5,x+sign*.57,1.81,25,.27,1)
            a.block(0,1.6,14,4,6,6.4,1)
            a.block(0,1.9,1.35,.1,21,24,2)
    else:
        # Two wings unfold into a book facing the boulevard.
        o,u=a.a,a.u
        a.block(0,-20,23,25,g,32,1,28)
        for sign in (-1,1):
            t=sign*math.pi/5
            a.wall(a.pt(sign*33,-6,0)[:2],u*math.cos(t)+np.array([u[1],-u[0]])*math.sin(t))
            a.block(0,0,68,24,g,29,1,28)
            if not solid:
                a.block(0,0,69,25,27.2,29.5,1)
                for L in a.sides(0,0,68,24):
                    n=round(L/3.2)
                    for i in range(n):
                        x=(i+.5-n/2)*L/n
                        for f in range(8):a.panel(x-1.35,x+1.35,.04,2+3.15*f,4.53+3.15*f,8)
                        a.block(x-1.46,.34,.46,.67,1,27.6,0)
            a.wall(o,u)
        a.block(0,-3,27,13,g,7,14)
        if not solid:
            a.panel(-12,12,3.56,.4,6.6,8)
            a.block(0,2,30,8,6.7,7.4,0)

def landmark(m,s,lo,lite,mats,tok=None):
    a=Kit(lite)
    e=s.ring[1]-s.ring[0];w=np.linalg.norm(e);d=np.linalg.norm(s.ring[2]-s.ring[1])
    a.wall(s.ring.mean(0),e/w)
    name=s.md_form;solid=tok is not None
    g=-3.
    if name.startswith(('west_','east_')):
        n={'head':24,'mid':22,'low':17,'tail':13}[name.split('_')[1]]
        tiers=1 if n==24 else 3
        for i in range(tiers):
            floors=n-(0,2,3)[i]
            slab(a,(i+.5)*w/tiers-w/2,0,w/tiers,d,g,2.91*floors,floors,solid)
    elif name=='cosmos':slab(a,0,0,w,d,g,59,19,solid,True)
    elif name=='romanita':roundhouse(a,g,solid)
    elif name=='circus':circus(a,g,solid)
    elif name=='arch':arch(a,g,solid)
    elif name in ('cathedral','bell'):church(a,g,solid,name=='bell')
    else:civic(a,g,solid,name=='presidency')
    p,t,c=zip(*a.faces)
    pts=np.array(p);pts[:,:,2]+=lo
    a.faces=list(zip(pts,t,c))
    a.flush(m,mats,tok)

OLD_TOWN={'arcade','emporium','brick_store','brick_house','manor','rose','loggia'}
# Atlas cells 4–6 and 8–10 are the existing windows and oak door.
# Use shallow relief for the mouldings. Only the larger ledges need solid sides.
def fanlight(a,c,r,z,rise,trim,glass=4):
    last=None
    for i in range(9):
        angle=i*math.pi/8
        x=c-r*math.cos(angle)
        h=z+rise*math.sin(angle)
        if last:
            l,b=last
            a.q([a.pt(l,.067,z-.06),a.pt(x,.067,z-.06),a.pt(x,.067,h),a.pt(l,.067,b)],7,glass)
            a.q([a.pt(l,.109,b),a.pt(x,.109,h),a.pt(x,.109,h+.13),a.pt(l,.109,b+.13)],7,trim)
        last=x,h
    a.panel(c-.11,c+.11,.128,z+rise-.055,z+rise+.184,7,1)

def balcony(a,c,w,z):
    l,r=c-w*.5,c+w*.5
    a.box(l-.1,r+.1,0,.69,z-.17,z,7,1)
    for zz in (.13,.73,.87):a.panel(l,r,.65,z+zz,z+zz+.052,7,11)
    for j in range(11):
        u=l+(w-.04)*j/10
        a.panel(u,u+.04,.656,z,z+.9,7,11)
    for x in (l,r):
        for h in (.13,.87):
            a.q([a.pt(x,0,z+h),a.pt(x,.65,z+h),a.pt(x,.65,z+h+.06),a.pt(x,0,z+h+.06)],7,11)
        a.box(x-.075,x+.075,0,.47,z-.41,z-.18,7,14)

def crest(a,c,r,h,wall,curved):
    # A low parapet with a filled, double-edged pediment.
    steps=10 if curved else 2
    last=None
    for i in range(steps+1):
        t=i*2/steps-1
        x=c+r*t
        z=h+.26+min(1.22,r*.38)*(1-(t*t if curved else abs(t)))
        if last:
            l,b=last
            for depth,lo,col in [(.18,h,wall),(.028,h,wall),(.21,None,1)]:
                points=[a.pt(l,depth,lo if lo is not None else b-.16),
                        a.pt(x,depth,lo if lo is not None else z-.16),
                        a.pt(x,depth,z),a.pt(l,depth,b)]
                a.q(points[::-1] if depth==.028 else points,7,col)
            a.q([a.pt(l,.21,b),a.pt(x,.21,z),a.pt(x,.028,z),a.pt(l,.028,b)],7,14)
        last=x,z
    a.panel(c-.32,c+.32,.2,h+.23,h+.5,7,1)
    a.panel(c-.21,c+.21,.204,h+.28,h+.45,7,5)

def old_town(a,s,r,z0,base,k):
    name=s.md_form
    shop=name in ('arcade','emporium','brick_store')
    brick=name in ('brick_house','brick_store')
    hues={'manor':(17,18,19,20),'rose':(20,21,17,19),'loggia':(9,1,19,18),
          'arcade':(9,1,2,19),'emporium':(17,20,18,21)}
    wall=(7,16,22)[k//29%3] if brick else hues[name][k//29%4]
    trim=1 if wall!=1 else 9
    top=base+s.height
    n=s.floors;H=(s.height-.16)/n
    edges=np.roll(r,-1,axis=0)-r
    lengths=np.linalg.norm(edges,axis=1)
    # Detail the main frontage and long returns. Recesses keep windows at both LODs.
    longest=max(lengths)
    heavy=lengths.sum()*n>950
    for j,(p,e,L) in enumerate(zip(r,edges,lengths)):
        if L<.001:continue
        a.wall(p,e/L)
        main=L>=max(6.,longest*.56)
        detail=main and not a.lite and (not heavy or L==longest)
        count=max(1,round(L/((3.86 if shop else 3.22)+.13*(k%4))))
        w=L/count
        if not brick:
            a.panel(0,L,0,z0,top,7,wall)
        else:
            for i in range(count):
                for f in range(n):
                    a.panel(i*w,(i+1)*w,0,base+.16+f*H,base+.16+(f+1)*H,29,wall)
            a.panel(0,L,0,z0,base+.16,28,14)
        if L<2.5:continue
        a.panel(0,L,.015,z0,base+.38,28,14)
        if a.lite:
            a.panel(0,L,.022,top-.24,top,7,trim)
        else:
            a.box(0,L,0,.29,top-.18,top+.035,7,trim)
            a.panel(0,L,.036,top-.36,top-.25,7,trim)
            for f in range(1,n):
                z=base+.16+f*H
                a.panel(0,L,.055,z-.1,z+.075,28,trim)
        if detail and count>=3 and s.roof=='flat' and name in ('manor','rose','emporium'):
            crest(a,L/2,min(4.,L*.26),top,wall,name!='manor')
        for i in range(count):
            c=(i+.5)*w
            center=i==count//2
            if detail and (brick or name in ('manor','arcade') or i==0):
                x=i*w+.16
                a.box(x-.14,x+.14,0,.178,base+.22,top-.2,28,trim)
                a.box(x-.23,x+.23,0,.225,top-.59,top-.34,7,trim)
            if detail and i==count-1:
                a.box(L-.3,L-.02,0,.178,base+.22,top-.2,28,trim)
            for f in range(n):
                z=base+.16+f*H
                retail=shop and not f and main
                door=main and center and not f
                deck=main and f==1 and i%3==count//2%3 and name in ('loggia','rose','emporium')
                arched=detail and ((name=='arcade' and not f) or (door and not retail)
                    or (name in ('rose','brick_house') and f==n-1))
                half=min(w*(.37 if retail else .26),1.57 if retail else .99)
                l,u=c-half,c+half
                sill=z+H*(.02 if door or deck else .09 if retail else .21)
                head=z+H*(.62 if arched or retail else .79)
                cell=10 if door else 8+(i+k)%2 if retail else 4+(i+f+k)%3
                if not a.lite:
                    a.panel(l-.145,u+.145,.042,sill-.06,head+.1,7,trim)
                a.panel(l,u,.076,sill,head,cell)
                if retail and not arched:
                    a.panel(c-w*.43,c+w*.43,.14,z+.685*H,z+.88*H,(12,13,16,17,18,19)[(k+i+j)%6])
                if not detail or (heavy and f>0):continue
                if arched:
                    fanlight(a,c,half+.105,head+.015,H*.165,trim)
                elif not retail:
                    a.box(l-.22,u+.22,.015,.195,head+.03,head+.16,7,trim)
                if deck:balcony(a,c,half*2+.43,sill)
                elif not door and not retail:
                    a.panel(l-.19,u+.19,.115,sill-.14,sill,7,trim)
                    if name=='loggia':
                        a.panel(l+.14,u-.14,.038,sill-.43,sill-.21,28,trim)
                if not retail and not door:
                    a.panel(c-.035,c+.035,.09,sill,head,7,trim)
                    a.panel(l,u,.092,head-.31,head-.255,7,trim)

def city(m,s,r,z0,base,lite,mats):
    a=Kit(lite)
    k=moldova.shared.seed(s)
    if s.md_form in OLD_TOWN:
        old_town(a,s,r,z0,base,k)
        a.flush(m,mats)
        return
    name=s.md_form;top=base+s.height
    n=s.floors;H=(s.height-.28)/n
    col={'merchant':(1,7,8,9)[k%4],'glass':4,'screen':(1,14,9)[k%3],'terrace':1,
         'mall':14,'market':9,'modernist':14,'limestone':1}[name]
    for j,(p,q) in enumerate(zip(r,np.roll(r,-1,axis=0))):
        L=np.linalg.norm(q-p)
        if L<.01:continue
        a.wall(p,(q-p)/L)
        a.panel(0,L,0,z0,top,28 if name in ('merchant','limestone') else 7,col)
        if L<3:continue
        count=max(1,round(L/(3.25+.32*(k%4))))
        w=L/count
        a.box(0,L,0,.36,top-.38,top+.12,7,1)
        if name=='merchant':a.box(0,L,0,.23,top-.81,top-.61,7,0)
        for i in range(count):
            x=i*w;X=x+w
            bay=(i+k)%3
            if name=='merchant':
                a.block(x+.06,.11,.27,.27,base,top-.36,1,28)
                if not lite:
                    a.block(x+.06,.22,.56,.41,top-1.22,top-.83,0)
                    if i%3==1:
                        for side in (-1,1):
                            a.beam(x+w/2,.12,top+.84,x+w/2+side*w*.47,.12,top+.12,.12,1)
                        a.block(x+w/2,.09,w,.47,top,top+.2,1)
            for f in range(n):
                z=base+.28+H*f
                shop=not f and name in ('merchant','market','mall')
                if shop:
                    a.panel(x+.2,X-.2,.055,z,z+H*.69,10 if not bay else 8)
                    a.box(x+.07,X-.07,.03,.29,z+H*.71,z+H*.91,(12,13,16,17,18,19)[(k+i+j)%6])
                    continue
                if not f and i==count//2:
                    a.panel(x+.32,X-.32,.06,z,z+H*.82,10)
                    a.box(x,X,.02,.83,z+.82*H,z+.89*H,7,1)
                    continue
                if name=='glass':
                    a.panel(x+.06,X-.06,.04,z+.1,z+H-.12,8,(0,10,8)[k%3])
                elif name in ('mall','market') and bay!=1:
                    a.panel(x+.02,X-.02,.05,z+.13,z+H-.12,28,1 if bay else 9)
                else:
                    a.panel(x+.41,X-.41,.05,z+H*.19,z+H*.83,4 if bay else 8)
                    if name=='merchant':
                        a.box(x+.16,X-.16,.04,.26,z+.82*H,z+.91*H,7,0)
                        a.box(x+.19,X-.19,.05,.24,z+.12*H,z+.2*H,7,0)
                        if not lite:
                            for b in (x+.33,X-.33):a.block(b,.13,.19,.2,z+.19*H,z+.82*H,1)
                    if name in ('screen','terrace') and f and bay!=2:
                        a.box(x+.03,X-.03,.04,.83,z,z+.29*H,7,0 if name=='screen' else 5)
                        if name=='screen' and not lite:
                            for b in (.25,.75):
                                mid=x+b*w
                                a.beam(mid-w*.23,.72,z+.31*H,mid,.72,z+.61*H,.08,1)
                                a.beam(mid,.72,z+.61*H,mid+w*.23,.72,z+.31*H,.08,1)
            if name=='limestone':
                a.block(x+.19,.34,.52,.65,base,top-.37,1,28)
                a.block(x+.19,.41,.84,.9,top-1,top-.37,0)
            if name=='modernist':
                a.block(x+.18,.47,.37,.93,base+.2,top-.36,1)
                if n>=2 and not bay:a.box(x+.43,X-.46,.07,.24,base+H,top-.46,31,9)
            if name=='terrace' and bay==2:a.block(x,.24,.39,.45,base,top-.37,13)
        if name in ('glass','modernist','terrace'):
            for f in range(2,n,2 if name=='glass' else 3):
                z=base+H*f
                a.box(0,L,.02,.41,z-.1,z+.17,7,1)
    a.flush(m,mats)
