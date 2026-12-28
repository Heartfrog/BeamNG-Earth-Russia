"""Coordinated marble, green metal and curtain-wall kits for the new town."""
import numpy as np
import ashart as ash,dushart as du,gehomes

MAT=ash.MAT
# Access a single storey of the same 4 x 4 panes used by the Ashgabat night maps.
UV=list(gehomes.UV[:16])
for t in (4,0,1,2):
    for row in range(4):
        cell=gehomes.UV[t].copy()
        cell[:,1]=cell[0,1]+(cell[2,1]-cell[0,1])*(row+np.array([0,0,1,1]))/4
        UV.append(cell)
UV=np.asarray(UV)
COLORS=ash.COLORS+'166248 27755c 146259 296952 f3f7f6 fdfcf7'.split()

class Kit(ash.Kit):
    def flush(self,m,mats):
        if not self.faces:return
        p,t,k=zip(*self.faces)
        m.quads(np.asarray(p,float),UV[np.where(np.asarray(t)==51,7,t)],np.asarray(k,np.int64),
                [(mats.index(MAT),tuple(bytes.fromhex(j))+(255,)) for j in COLORS])

def palette(group):
    kind,i,j=group
    return ((i+2*j)%3,17+(3*i+j)%4,21+(i+j)%2,(i+2*j+1)%3)

def roof(m,a,r,z,group,mats):
    kind=group[0]
    style,color,white,glass=palette(group)
    # Hip long slab roofs along the actual building axis. Corner blocks get a
    # shallow folded perimeter that follows every turn in the footprint.
    edge=np.roll(r,-1,axis=0)-r
    widths=np.linalg.norm(edge,axis=1)
    d=edge/np.maximum(widths[:,None],1e-5)
    inside=np.column_stack((-d[:,1],d[:,0]))
    bis=inside+np.roll(inside,1,axis=0)
    inset=min(1.35,.22*widths.min())
    h=.76 if kind=='civic' else .92+.15*style
    if len(r)==4 and widths.min()>5 and abs(d[0]@d[1])<.09 and kind!='civic':
        inset=min(5.8,.45*widths.min())
        h=1.85+.24*style
    if (np.sum(bis*bis,axis=1)<.72).any() or inset<.22:
        inset=0.;h=0.
    inner=r+bis*(2*inset/np.maximum(np.sum(bis*bis,axis=1),.72))[:,None]
    if h:
        for i in range(len(r)):
            a.q([(*r[i-1],z),(*r[i],z),(*inner[i],z+h),(*inner[i-1],z+h)],7,color)
    token=(mats.index(MAT),tuple(bytes.fromhex(COLORS[color]))+(255,))
    m.poly([(*p,z+h) for p in inner],[gehomes.UV[7].mean(0)]*len(r),token)

def model(m,s,r,z0,base,lite,mats,sky=False):
    kind=s.ark_group[0]
    style,green,white,glass=palette(s.ark_group)
    a=Kit(lite)
    top=base+s.height
    n=max(1,int(s.floors))
    floor=s.height/n
    civic=kind=='civic'
    villa=kind=='villa'
    lengths=np.linalg.norm(np.roll(r,-1,axis=0)-r,axis=1)
    for i,(p,q,L) in enumerate(zip(r,np.roll(r,-1,axis=0),lengths)):
        if L<.001:continue
        a.wall(p,(q-p)/L)
        a.panel(0,L,0,z0,base+.38,8,14)
        bays=max(1,round(L/(10 if civic else 11.8 if villa else 13.2)))
        prominent=L>=max(10,.68*max(lengths))
        for j in range(bays):
            x,X=L*j/bays,L*(j+1)/bays
            if L<4.7:
                a.panel(x,X,0,base+.38,top,8,white)
                continue
            if sky or n>16:
                a.panel(x,X,0,base+.38,top,glass if civic else 4,white)
            else:
                for k in range(0,n,4):
                    rows=min(4,n-k)
                    lo=base+max(.38,floor*k)
                    texture=glass if civic else 4
                    if rows==4:a.panel(x,X,0,lo,base+floor*(k+4),texture,white)
                    else:
                        for h in range(rows):
                            t=(20+glass*4 if civic else 16)+h
                            a.panel(x,X,0,max(lo,base+floor*(k+h)),base+floor*(k+h+1),t,white)
            if j and not sky:
                a.block(x,.095,.46,.32,base+.38,top,white,8)
                if civic and not lite:a.block(x,.28,.12,.10,base+.48,top-.2,2,11)
        if L<4.7:continue
        a.block(L*.5,.11,L,.35,top-.38,top-.12,green)
        a.block(L*.5,.13,L,.41,top-.12,top,white)
        if sky:continue
        if prominent:
            if civic:
                # Double-height marble portico with continuous glass above.
                span=min(L*.64,32.)
                z=base+min(s.height*.76,8.6)
                a.block(L*.5,.61,span+1,1.62,z,z+.38,white)
                a.block(L*.5,.63,span+1.2,1.66,z+.38,z+.52,2,11)
                for x in np.linspace((L-span)/2,(L+span)/2,2+2*max(1,round(span/8))):
                    a.column(x,.91,base,z,.32)
                a.panel(L*.5-1.7,L*.5+1.7,.4,base,z,6)
            else:
                # Mirror each pair of stair cores and enclosed balcony bands.
                count=1 if villa else max(1,round(L/32))
                w=L/count
                for j in range(count):
                    c=(j+.5)*w
                    span=min(w*.21,4.6)
                    a.block(c,.25,span,.65,base+.18,top-.42,0,glass)
                    a.block(c,.48,span+.68,1.22,base+min(3.,.65*s.height),base+min(3.,.65*s.height)+.22,green)
                    a.panel(c-span*.34,c+span*.34,.59,base+.09,base+min(2.96,.65*s.height),6)
                    if not lite and not villa:
                        a.panel(c-.75,c+.75,.61,top-2.15,top-.65,10)
                    for side in (-1,1):
                        x=c+side*w*(.31+.016*style)
                        width=min(w*.214,6.2)
                        a.block(x,.26,width,.60,base+.45,top-.41,0,glass)
                        for sign in (-1,1):
                            a.block(x+sign*width*.48,.47,.26,.36,base+.45,top-.41,white)
                        if lite:continue
                        for h in range(1,min(n,22)):
                            z=base+floor*h
                            a.block(x,.5,width+.17,.52,z,z+.35,white)
                            if style==1:a.block(x,.75,width+.15,.15,z+.35,z+.46,2,11)
                        if style==2:a.block(x,.6,.19,.16,base+.45,top-.44,white)
        if not lite and L>8:
            a.block(L*.5,.30,L,.08,top-.45,top-.38,2,11)
    roof(m,a,r,top,s.ark_group,mats)
    a.flush(m,mats)

def lantern(a,y,g):
    a.turn(0,y,[(g,.20,0),(g+.7,.20,0),(g+.84,.135,2),(g+6.6,.09,0),(g+6.9,.18,2)],8)
    for side in (-1,1):
        a.beam(0,y,g+5.64,side*1.04,y,g+6.8,.067,1)
        a.block(1.12*side,y,1.08,.34,g+6.78,g+6.93,15)
        a.block(1.12*side,y,.97,.32,g+6.68,g+6.78,0,11)

def street(a,j):
    w=j.width
    if j.kind=='shelter':
        a.wall(j.c,j.u)
        h=j.height
        a.block(0,0,w,2*h,-.12,.06,1)
        for sign in (-1,1):
            a.block(sign*(w/2-.17),0,.30,2*h,.06,2.73,0,8)
            a.panel(sign*w*.5-.28 if sign>0 else -w*.5+.025,
                    sign*w*.5-.025 if sign>0 else -w*.5+.28,h+.025,.45,2.42,10)
        a.block(0,.02-h,w-.6,.085,.06,2.67,0,0)
        a.block(0,.09-h,.08,.08,.06,2.67,0)
        a.block(0,-.16,w-.99,.41,.4,.51,15)
        for x in (-w*.27,w*.27):a.block(x,-.16,.09,.36,.06,.40,5)
        a.block(0,0,w,2*h,2.67,2.89,1)
        a.block(0,0,w,2*h,2.89,2.96,2,11)
        a.block(0,0,w,2*h,2.96,3.04,15)
    elif j.kind=='circle':
        ash.street(a,j)
        for i in range(16):
            t=i*np.pi/8
            x,y=.454*w*np.cos(t),.454*w*np.sin(t)
            a.turn(x,y,[(.25,.14,13),(.94,.14,13),(.99,.61,15),(2.7,.5,8),(3.74,.04,8)],8)
    else:du.street(a,j,lantern,(0,7,0))

def mesh(b,jobs,origin,lite=False,solid=False):
    return du.mesh(b,jobs,origin,lite,solid,Kit,street)
