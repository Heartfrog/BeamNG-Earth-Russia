"""Tajik mountain-road structures. Reuse regional cast concrete, masonry and warning panels."""
import kghighart as kg, kzhighart, geroadart
MAT='bne_tj_highways'
SIZE={**kg.SIZE,'toll':(14.,2.95,7.55),'span':(5.,.21,1.12),'rubble':(2.35,.48,.24)}
LIGHT=kg.LIGHT|{'rubble'}

def draw(a,j,solid):
    kind,c,u,z,w,rise,H,k=j
    if solid and kind in LIGHT:return
    X=w/2
    a.wall(c,u)
    def block(x,y,b,d,z,Z,col=0,t=7):
        a.box(x-b/2,x+b/2,y-d/2,y+d/2,z,Z,t,col,True)
    if kind=='toll':
        # Columns and kiosks are completely outside the carriageway.
        block(0,0,w,5.72,6.22,7.15,6,0)
        for s in (-1,1):
            x=s*(X-1.23)
            block(x,0,2.34,5.61,-1.64,.18,1,0)
            block(x,0,1.92,3.26,.18,3.11,19)
            block(x,0,.57,.83,3.11,6.22,1,0)
            if solid:continue
            block(x,0,1.984,3.34,1.06,2.72,5)
            block(x,0,2.12,3.52,2.88,3.16,6)
            for t in (-1,1):
                block(x+t*.94,0,.095,3.38,1.08,2.76,6)
                for p in (-1,1):block(x+t*.51,p*2.43,.15,.15,.18,1.15,7)
            a.panel(-s*2.34,s*2.34,s*2.89,6.26,7.12,71)
            a.panel(x-s*.88,x+s*.88,s*1.67,.34,.94,75)
            for h,col in [(7.14,8),(7.27,6),(7.4,17)]:block(0,s*2.77,w+.07,.22,h,h+.13,col)
            for p in (-1,1):
                block(x+p*.88,1.67,.1,.12,1,2.74,6)
                block(x+p*.88,-1.67,.1,.12,1,2.74,6)
    elif kind in ('portal','shed_portal'):
        kg.draw(a,j._replace(kind='portal'),False)
        if not a.lite:
            for s in (-1,1):
                for h,col in ((0,8),(.115,6),(.23,17)):
                    block(s*(X+.66),.72,1.23,.08,H-.81-h,H-.7-h,col)
        tx=72 if kind=='shed_portal' else 68+k if k in (0,1,2) else 73
        block(0,.71,5.14,.1,H+.13,H+1.11,5)
        a.panel(-2.53,2.53,.772,H+.15,H+1.09,tx)
    elif kind=='span':
        block(0,0,w,.39,-.3,.32,1,0)
        if solid:
            block(0,0,w,.13,.32,1.04,5)
            return
        for i in range(3):
            block((i-1)*w/3,.005,w/3,.403,.015,.32,6 if (k+i)%2 else 13)
        for i in (-1,0,1):block(i*(X-.075),0,.115,.125,.3,1.04,19)
        for h in (.6,1.):block(0,0,w,.115,h,h+.084,5)
    elif kind=='block' and k%3==1:
        # Sunken and spalled top with a continuous low concrete footing.
        block(0,0,w-.055,.61,-.46,.25,1,3)
        for i,h in enumerate((.79,.72,.35,.56,.76)):
            block((i-2)*w/5,0,w/5-.035,.52,.245,h,1,3)
            if not solid:block((i-2)*w/5,0,w/5-.015,.56,h,h+.052,1,0)
    elif kind=='rubble':
        for i in range(7):
            d=(k+17*i)%23
            block((i-3)*.31,(d-11)*.021,.13+d*.012,.14+d*.009,-.15,.047+d*.007,(1,4,2)[i%3],4)
    else:kg.draw(a,j,solid)

def mesh(b,jobs,origin,lite=False,solid=False):
    return kzhighart.mesh(b,jobs,origin,lite,solid,draw,MAT,geroadart.COLORS,kg.UV)
