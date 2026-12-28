"""White marble city kit. Local +Y points out of the facade. Dimensions in metres."""
import math
import numpy as np
import armenia,dushart as du,tashart,gehomes

MAT='bne_tm_city'
COLORS=du.COLORS.copy()
COLORS[1]='faf9f2'
COLORS[15]='086049'
COLORS[16]='71a046'

class Kit(tashart.Kit):
    def flush(self,m,mats):
        if not self.faces:return
        p,t,k=zip(*self.faces)
        m.quads(np.asarray(p,float),gehomes.UV[np.where(np.asarray(t)==51,7,t)],np.asarray(k,np.int64),
                [(mats.index(MAT),tuple(bytes.fromhex(j))+(255,)) for j in COLORS])

    def star(self,r,z,Z,c,t=7):
        # Eight points, with a convex quad for each half spoke on the roof.
        def pt(i,h,f=1):
            a=math.pi*i/8
            R=r*(.76537 if i%2 else 1)*f
            return self.pt(R*math.cos(a),-R*math.sin(a),h)
        for j in range(16):
            self.q([pt(j,z),pt(j+1,z),pt(j+1,Z),pt(j,Z)],t,c)
            self.q([pt(j,Z),pt(j+1,Z),pt(j+1,Z,.36),pt(j,Z,.36)],7,1)
        self.turn(0,0,[(Z-.18,r*.36,1),(Z,r*.36,1)],16)

def wedding(a,g):
    a.star(54,g,1.6,1,8)
    for i,r in enumerate((52,44,35)):
        h=1.6+i*7
        a.star(r,h,h+5.9,0,i%3)
        a.star(r+.8,h+5.9,h+6.3,2,11)
        a.star(r+1,h+6.3,h+7,1)
        if not a.lite:
            for j in range(16):
                t=j*math.pi/8
                R=r*(.76537 if j%2 else 1)
                a.column(R*math.cos(t),R*math.sin(t),h,h+5.9,.53)
    a.turn(0,0,[(22.6,24,1),(24,23,2),(25,19,1),(28,15,0)],24)
    a.turn(0,0,[(28,9,0),(29,8,2),(31,6,1),(31.5,6,6)],20)
    # Globe with gilded meridians inside two intersecting square frames.
    a.turn(0,0,[(46+16*math.sin(t),16*math.cos(t),6 if j%4 else 2)
                for j,t in enumerate(np.linspace(-1.55,1.55,17))],32)
    if not a.lite:
        for i in range(12):
            t=math.tau*i/12
            for h in range(1,12):
                def p(k,l):
                    v=math.pi*(k/13-.5)
                    return a.pt(16.11*math.cos(v)*math.cos(l),-16.11*math.cos(v)*math.sin(l),46+16.11*math.sin(v))
                a.q([p(h,t),p(h,t+.027),p(h+1,t+.027),p(h+1,t)],7,2)
    o,u=a.a,a.u
    for j in range(2):
        v=np.array([-u[1],u[0]])
        a.wall(o,u if not j else (u+v)/math.sqrt(2))
        for side in (-1,1):
            for z in (24,65.6):
                a.block(0,side*19.6,41.6,2.4,z,z+2.4,1,8)
                a.block(side*19.6,0,2.4,36.8,z,z+2.4,1)
                a.block(0,side*20.84,41.6,.14,z+.91,z+1.4,2,11)
            for x in (-19.6,19.6):
                a.block(x,side*19.6,2.4,2.4,26.4,65.6,1,8)
                a.block(x,side*20.83,.48,.12,26.4,65.6,2,11)
    a.wall(o,u)

def neutrality(a,g):
    # Inclined tripod legs keep the space below the observation decks open.
    for i in range(3):
        t=math.tau*i/3+math.pi/2
        x,y=math.cos(t),math.sin(t)
        a.turn(x*23,y*23,[(g,5,0),(2.6,5,1),(3,4.6,2)],12)
        a.beam(x*23,y*23,3,3*x,3*y,56,3.19,1)
        a.beam(x*26.24,y*26.24,3,6.24*x,6.24*y,56,.79,4)
        a.beam(x*27,y*27,3,7*x,7*y,56,.18,6)
        if not a.lite:
            for j in range(1,12):
                c=23-20*j/12
                z=3+53*j/12
                a.block(x*c,y*c,6.74,6.74,z,z+.22,2 if j%3==0 else 14)
    a.turn(0,0,[(30,1,1),(36,13,1),(37,13,2),(39,12,4),(40,13,1),
                (41,8,1),(53,6,1),(56,11,1),(57,11,6),(60,10,4),(61,11,1),
                (62,6,2),(70,4,0),(71,8,1),(72,8,6),(74,7,4),(75,7,1),
                (77,3,2),(82,2.1,1),(83,3,2)],24)
    for t in np.arange(12)*math.pi/6:
        a.beam(7.96*math.cos(t),7.96*math.sin(t),41,6.1*math.cos(t),6.1*math.sin(t),53,.23,2)
    # Gold figure with raised arms on the upper plinth.
    for side in (-1,1):
        a.beam(side*.91,0,83,side*.48,0,88,.58,2)
        a.beam(side*1.34,0,91,side*4.38,0,93.4,.44,6)
    a.turn(0,0,[(87,1.87,2),(90,1.54,2),(91.6,1.97,6),(92.4,.69,2),
                (93.1,1.01,6),(94.5,.92,2),(95,.55,6)],12,.72)

def independence(a,g):
    a.turn(0,0,[(g,30,0),(1.3,30,1),(1.8,29,2),(7,28,1),(8,29,2),
               (11,26,1),(15,20,1),(17,11,1),(18,10,6),(20,7,0),
               (23,6,2),(24,5.7,6),(83,4.56,0),(85,5.5,2),(86,5.5,6),
               (89,3.25,2),(93,3.25,6),(112,1.1,2),(118,.06,6)],32)
    for i in range(24):
        t=math.pi*i/12
        x,y=math.cos(t),math.sin(t)
        a.column(28*x,28*y,1.8,7.5,.58)
        a.beam(x*5.66,y*5.66,24,x*4.52,y*4.52,83,.158,2 if i%3==0 else 1)
        if not a.lite:
            a.beam(28*x,28*y,8,20*x,20*y,15,.24,6)
            a.beam(20*x,20*y,15,10*x,10*y,17.5,.24,6)
    for j in range(4):
        t=math.pi*j/2
        p,u=a.a,a.u
        a.wall(p,np.array([u[0]*math.cos(t)-u[1]*math.sin(t),u[1]*math.cos(t)+u[0]*math.sin(t)]))
        a.block(0,27,8,5,1.3,9,1,8)
        a.block(0,27,9,5.5,9,9.6,2)
        a.panel(-2.85,2.85,29.57,1.4,9,6)
        a.wall(p,u)

MODELS={'wedding':wedding,'neutrality':neutrality,'independence':independence}

def landmark(m,s,lo,lite,mats,tok=None):
    a=Kit(lite)
    u=s.ring[1]-s.ring[0]
    a.wall(s.ring.mean(0),u/np.linalg.norm(u))
    MODELS[s.tm_form](a,-2.5)
    p,t,k=zip(*a.faces)
    pts=np.asarray(p,float);pts[:,:,2]+=lo
    if tok is not None:
        m.quads(pts,np.broadcast_to(gehomes.UV[7],(len(pts),4,2)).copy(),np.zeros(len(pts),np.int64),[tok])
    else:
        a.faces=list(zip(pts,t,k))
        a.flush(m,mats)

def city(m,s,r,z0,base,lite,mats):
    du.city(m,s,r,z0,base,lite,mats,Kit,s.tm_form)
    a=Kit(lite)
    Z=base+s.height
    for p,q in zip(r,np.roll(r,-1,axis=0)):
        L=np.linalg.norm(q-p)
        if L<9:continue
        a.wall(p,(q-p)/L)
        a.block(L/2,.43,L,.11,Z-.36,Z-.11,2,11)
        if s.tm_form=='ministry' and L>24:
            for x in (.07*L,.93*L):
                a.block(x,.16,2.3,.45,base,Z-.74,1,8)
                a.block(x,.42,.62,.14,base+.35,Z-.8,15)
                a.panel(x-1,x+1,.53,Z-3,Z-1,10)
        if s.tm_form=='glass':
            for x in (.66,L-.66):a.block(x,.25,.29,.28,base,Z-.45,6,11)
        elif s.tm_form in ('crown','hotel','mall'):
            for side in (-1,1):
                x=L*(.5+side*.418)
                w=min(3,L*.084)
                a.block(x,.18,w,.55,base,Z-.7,1,8)
                a.block(x,.48,w*.49,.1,base+.24,Z-.75,15)
                a.panel(x-w*.48,x+w*.48,.56,Z-.76-w,Z-.76,10)
                if not lite:
                    for j in (-1,1):a.block(x+w*.32*j,.47,.13,.12,base+.15,Z-.7,6,11)
    a.flush(m,mats)

def roof(m,s,box,top,lite,mats):
    c,u,A,B=box
    a=Kit(lite);a.wall(c,u)
    k=armenia.seed(s)
    r=min(A*.49,B*.71,11.)
    if s.tm_form=='ministry':
        a.turn(0,0,[(top,r*1.13,1),(top+2,r,1),(top+2.4,r,2)],20)
        a.dome(0,0,top+2.4,r,r*.83,2,28)
    elif s.tm_form=='mall':
        a.block(0,0,1.36*A,1.14*B,top,top+2,0,1)
        a.block(0,0,1.37*A,1.16*B,top+2,top+2.35,15)
    else:
        z=top
        for i in range(2+k%3):
            w=(2.2-.34*i)*r
            a.block(0,0,w,w*.68,z,z+1.5,0,k//87%3)
            a.block(0,0,w+.2,w*.68+.2,z+1.5,z+1.7,2,11)
            z+=1.7
        if s.tm_form=='glass':a.turn(0,0,[(z,.48,1),(z+8,.07,2)],6)
        elif k//11%2:a.crown(0,0,z,r*.67,4.)
        else:a.dome(0,0,z,r*.55,4.6,2)
        if s.tm_form=='crown' and A>16:
            for side in (-1,1):
                a.block(side*A*.76,0,A*.35,B*.82,top,top+1.9,1,8)
                a.dome(side*A*.76,0,top+1.9,min(3,A*.14,B*.34),2.56,2)
    a.flush(m,mats)

def lantern(a,y,g):
    a.turn(0,y,[(g,.25,1),(g+.7,.25,1),(g+.91,.17,2),(g+6.7,.093,0),
                (g+6.91,.21,2),(g+7.35,.05,6)],8)
    for s in (-1,1):
        a.beam(0,y,g+5.2,s*.96,y,g+6.12,.06,2)
        a.block(s*.53,y,1.06,.12,g+6.06,g+6.2,2)
        a.turn(s*1.03,y,[(g+6.16,.17,2),(g+6.4,.28,2),(g+6.93,.33,0),
                        (g+7,.36,2),(g+7.3,.05,6)],8)
        if not a.lite:
            a.block(.76*s,y,1.52,.08,g+4.79,g+4.86,2)
            a.panel(.13*s,1.5*s,y+.03*s,g+3.83,g+4.79,9)
            a.panel(1.5*s,.13*s,y-.03*s,g+3.83,g+4.79,9)

def street(a,j):
    if j.kind=='metro':
        tashart.street(a,j)
        a.block(0,0,6.4,3.82,2.95,3.11,2,11)
        a.block(0,0,6.5,3.92,3.11,3.28,1)
    elif j.kind=='circle':
        a.wall(j.c,j.u)
        r=j.width/2
        a.turn(0,0,[(-.44,r,1),(.23,r,1),(.25,r-.24,16)],32)
        for i in range(8):
            t=i*math.pi/4
            x,y=math.cos(t)*r*.74,math.sin(t)*r*.74
            a.turn(x,y,[(.24,.19*r,8),(.55,.17*r,8),(.65,.145*r,7 if i%2 else 0)],8)
        a.star(r*.58,.25,1.04,1)
        a.turn(0,0,[(1.04,r*.38,1),(1.55,r*.36,2),(1.59,r*.35,10)],20)
        for i in range(8):
            t=i*math.pi/4
            a.turn(.25*r*math.cos(t),.25*r*math.sin(t),[(1.58,.11,10),(3.33,.038,0)],6)
        a.turn(0,0,[(1.58,1.4,0),(2,1.45,2),(6,.67,1),(6.38,1,2)],12)
        a.crown(0,0,6.38,1.7,2.85)
    else:
        du.street(a,j,lantern,(7,0,7))
        if j.kind=='median' and j.height>=2.6 and not a.lite:
            for side in (-1,1):
                a.turn(0,side*j.height*.45,[(.11,.62,8),(.38,.57,7),(.4,.29,6)],8)

def mesh(b,jobs,origin,lite=False,solid=False):
    return du.mesh(b,jobs,origin,lite,solid,Kit,street)
