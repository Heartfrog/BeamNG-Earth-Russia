"""Valley market halls, silk mills, farm compounds and small neighbourhood mosques."""
import numpy as np
import armenia,gehomes,oshart,silkart,sughdart
MAT='bne_uz_rural'
COLORS=silkart.COLORS+['879b99','626e70','c4cec5','976345','c59466']

class Kit(silkart.Kit):
    def flush(self,m,mats,tok=None):
        if not self.faces:return
        if tok is not None:return sughdart.Kit.flush(self,m,mats,tok)
        p,t,k=zip(*self.faces)
        palette=[(mats.index(MAT),tuple(bytes.fromhex(c))+(255,)) for c in COLORS]
        m.quads(np.asarray(p,float),gehomes.UV[list(t)],np.asarray(k,np.int64),palette)

def hall(a,x,y,w,d,g,h,k,mill=False,silk=False):
    a.block(x,y,w,d,g,h,21 if silk else (16,21,29,1)[k%4],0)
    n=max(1,min(14,round(w/(7 if mill else 6))))
    l=x-w/2;step=w/n
    for i in range(n):
        X=l+i*step
        for side in (-1,1):
            Y=y+side*(d/2+.042)
            door=i==n//2 or not mill and i%3==0
            r=step*(.34 if door else .405)
            a.panel(X+step/2-side*r,X+step/2+side*r,Y,.02 if door else h*.32,h*.83,5 if door and silk else 8 if not door else 4,36 if door and not silk else 0)
            if silk:
                a.panel(X if side==1 else X+step,X+step if side==1 else X,Y,h-.52,h,3)
                a.block(X+step/2,Y+side*.14,step,.34,h-.64,h-.53,5)
            if not a.lite:a.block(X+.11,Y,.22,.23,g,h,1 if mill else 19)
        if mill:
            # Repeated north lights, each with an upright glazed face and a metal slope.
            H=h+min(2.55,.34*step)
            for Y in (y+d/2,y-d/2):
                q=[a.pt(X,Y,h),a.pt(X+step,Y,h),a.pt(X+step,Y,H),a.pt(X+.06,Y,h+.06*H/step-.06*h/step+.018)]
                a.q(q if Y>y else q[::-1],7,37)
            a.q([a.pt(X,y+d/2,h),a.pt(X+step,y+d/2,H),a.pt(X+step,y-d/2,H),a.pt(X,y-d/2,h)],7,5 if silk else 36)
            a.q([a.pt(X+step,y+d/2,h),a.pt(X+step,y-d/2,h),a.pt(X+step,y-d/2,H),a.pt(X+step,y+d/2,H)],8,0)
    if not mill:
        oshart.canopy(a,l-.12,l+w+.12,y-d/2-.12,y+d/2+.12,h,min(2.4,w*.13),(35,36,7,5)[k%4])

def compound(a,A,B,g,k):
    hall(a,-A*.65,0,A*.7,2*B,g,4.45,k)
    hall(a,A*.65,-B*.26,A*.7,B*1.48,g,4.+k%3,k+1)
    hall(a,0,-B*.69,A*.56,B*.62,g,4.1,k+1)
    r=min(.19*B,.14*A,3.)
    for i in (-1,1):
        a.turn(.64*A+i*r*1.12,B*.75,[(g,r,36),(5.,r,37),(5.22,r,36),(6.6,.13,35)],12)

def model(m,s,box,lo,hi,lite,mats,tok=None):
    if s.uz_farm.startswith('works/'):
        import uzindustry
        return uzindustry.render(m,s,box,lo,hi,lite,mats,tok)
    if s.uz_farm in ('wreck','derelict'):
        import aralart
        return aralart.model(m,s,box,lo,hi,lite,mats,tok)
    c,u,A,B=s.uz_hall or box(s.ring)
    A*=.93;B*=.93
    a=Kit(lite);a.wall(c,u)
    g=lo-hi-1.2;k=armenia.seed(s);kind=s.uz_farm
    h=min(8.8,max(4.2,s.height))
    if kind=='mosque':
        h=min(7.,h);r=min(1.1,B*.24)
        w=2*A-2.3*r
        a.brick(-r,-B*.16,w,B*1.58,g,h,21 if k%2 else 16)
        a.row(-r,B*.63+.05,w*.97,.12,h-.17,6,3.05)
        a.row(-r,-B*.95-.035,w*.96,.67,h-.26,6,3.2,-1)
        a.block(-r,B*.79,w,.42*B,h-.16,h+.13,5)
        a.row(-r,B+.025,w,h-.28,h+.13,3,3.1)
        for x in np.linspace(-A+.36,A-2.4*r,max(3,min(12,round(w/3)+1))):
            a.timber(x,B*.9,g,h-.15,.14)
        a.cupola(-r,-B*.17,h+.36,B*.57,B*.73,(28,27,5)[k%3])
        a.turn(A-r,B*.43,[(g,r,1),(h*1.64,r*.54,16),(h*1.73,r*.89,5),
            (h*1.93,r*.78,1),(h*1.95,r*.86,28),(h*2.22,.07,5)],14)
    elif kind=='bazaar':
        n=max(2,min(10,round(2*A/5)));step=2*A/n;h=min(6.4,h)
        for i in range(n):
            x=-A+step*i
            oshart.canopy(a,x,x+step,-B,B,h,min(1.76,.25*step),(5,28,35,6)[(i+k)%4])
            for side in (-1,1):
                a.panel(x if side==1 else x+step,x+step if side==1 else x,side*B,h-.72,h,9 if i==n//2 else 12+(k+i)%4)
                if i==n//2:continue
                if tok is not None:a.block(x+step/2,side*(B-.85),step-.56,.86,g,1.)
                else:oshart.produce(a,x+.28,x+step-.28,side*(B-.85)+.43,0,k+i,lite)
        for x in np.linspace(-A+.11,A-.11,n+1):
            for y in (-B+.21,B-.21):a.block(x,y,.21,.21,g,h,4)
    elif kind in ('silk','textile'):
        hall(a,0,0,2*A,2*B,g,h,k,True,kind=="silk")
        w=min(5.8,A*.74)
        for side in (-1,1):
            if kind=='silk':
                a.block(0,side*(B+.59),w*1.22,1.48,h-.95,h-.77,28)
                for end in (-1,1):a.timber(end*w*.57,side*(B+1.08),g,h-.86,.14)
            a.block(0,side*(B+.13),2*w,.19,h-.72,h+.82,5)
            a.panel(-side*w,side*w,side*(B+.25),h-.7,h+.8,10 if kind=='silk' else 11)
        if B>6:
            a.turn(-A+2,-B+2,[(h,1.,19),(h+8.4,.63,3),(h+8.9,.63,1),(h+9.6,.63,3)],12)
    elif kind=='farm':
        compound(a,A,B,g,k)
    else:hall(a,0,0,2*A,2*B,g,min(h,5.4),k)
    pts,t,col=zip(*a.faces)
    p=np.asarray(pts,float);p[:,:,2]+=hi
    a.faces=list(zip(p,t,col))
    a.flush(m,mats,tok)

def detail(a,j,solid):
    if j.kind=='compound':
        kit=Kit(a.lite)
        kit.wall(j.c,j.u)
        compound(kit,15.6,10.6,-.74,j.seed)
        a.faces.extend(kit.faces)
        return
    # The shops use the produce, bread and grape signs on this atlas.
    if j.kind!='strip':return oshart.detail(a,j,solid)
    first=len(a.faces)
    oshart.detail(a,j,solid)
    for i in range(first,len(a.faces)):
        p,t,c=a.faces[i]
        if t in (10,11):a.faces[i]=p,t+2,c

def mesh(b,jobs,origin,lite=False,solid=False):
    import kzhighart
    return kzhighart.mesh(b,jobs,origin,lite,solid,detail,MAT,COLORS,gehomes.UV)

SIZE=dict(oshart.SIZE,compound=(32.,11.,7.))

def attach(bld,jobs,box):
    import kzhighart
    bld=sughdart.attach(bld,[j for j in jobs if j.kind in ('cotton','crop')],box)
    stands=[j for j in jobs if j.kind not in ('cotton','crop')]
    for i in range(0,len(stands),6):bld=kzhighart.attach(bld,stands[i:i+6],box,mesh,SIZE)
    return bld
