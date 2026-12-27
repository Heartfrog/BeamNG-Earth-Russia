"""Uzbek street modules. The same atlas serves close and distant meshes."""
import math,sys
import numpy as np
import geroads,tjstreetart as tj,kgstreetart as kg,kzstreetart as kz,kzhighart
from geroadart import Job
MAT='bne_uz_street'
MURALS=kg.MURALS
COLORS=tj.COLORS+['eae6d4','117e9b','21594e']
SIZE={k:v for k,v in tj.SIZE.items() if k not in ('channel','dried','fountain')}
SIZE.update(somsa=tj.SIZE['kiosk'],osh=tj.SIZE['tea'],plov=tj.SIZE['tea'],
          textile=(5.6,1.7,3.65),bazaar=(16.,4.65,5.8),rail=(5.,.18,1.12),
          bunting=(5.,.18,1.12),whitewash=(.36,.18,1.3))
LIGHT={'whitewash','fascia'}
# The shared kit addresses its three small fuel labels at 32–34.
UV=np.concatenate((kg.UV,kz.UV[:13]))
UV[:, :, 1]*=.5
UV[:35,:,1]+=.5

def draw(a,j,solid):
    kind,c,u,g,w,rise,index,k=j
    a.wall(c,u)
    W=w/2
    def box(x,X,y,Y,z,Z,col=0,t=7):
        a.box(x,X,y,Y,z,Z,t,col,True)
    def drape(x,y,width,b,t,idx):
        for s in (-1,1):a.panel(x-s*width/2,x+s*width/2,y+s*.012,b,t,idx)
    if kind=='whitewash':
        if solid:return
        n=6 if a.lite else 10
        def p(i,top):
            t=math.tau*i/n
            r=W*(.83 if top else 1.)
            return a.pt(r*math.cos(t),-r*math.sin(t),1.12+.04*(k%4) if top else -.14)
        for i in range(n):a.q([p(i,0),p(i+1,0),p(i+1,1),p(i,1)],7,30)
        return
    if kind in ('rail','bunting'):
        if solid:
            box(-W,W,-.045,.045,.08,1.)
            return
        col=31 if k%2 else 3
        for z in (.18,.91):box(-W,W,-.032,.032,z,z+.062,col)
        for i in range(3):
            x=(W-.046)*(i-1)
            box(x-.045,x+.045,-.045,.045,-.19,1.02,col)
            box(x-.062,x+.062,-.062,.062,1.02,1.082,2)
        for side in (-1,1):
            x=side*W/2
            if kind=='bunting':
                drape(x,0,W-.12,.24,.91,47)
                continue
            for s in (-1,1):
                X=x+s*W*.33
                box(X-.018,X+.018,-.022,.022,.24,.91,col)
            for sign in (-1,1):
                for t in (-1,1):
                    X=x+sign*.47
                    Z=.575+t*.33
                    q=[a.pt(x,-.016,Z),a.pt(X,-.016,.575),a.pt(X,-.016,.575-.06*t),a.pt(x,-.016,Z-.06*t)]
                    a.q(q,7,2);a.q(q[::-1],7,2)
        return
    if kind=='textile':
        box(-W+.1,W-.1,.84,1.49,-.16,.79,8,6)
        if solid:return
        for x in (-W+.11,W-.11):
            for y in (-1.32,1.32):box(x-.055,x+.055,y-.055,y+.055,-.22,2.94,8,6)
        for i in range(4):
            x=(i-1.5)*1.32
            drape(x,-.81,1.26,.15,2.87,43+(i+k)%4)
            drape(x,1.51,1.26,.09,.78,43+(i+k+1)%4)
            for n in range(2+i%3):
                box(x-.52,x+.52,.91,1.43,.79+n*.084,.87+n*.084,(16,5,1,2)[(i+n)%4])
        box(-W,W,-1.51,1.54,2.87,3.04,5,6)
        box(-W,W,1.47,1.57,2.56,3.05,8)
        a.panel(-W,W,1.581,2.58,3.04,3)
        box(-1.45,1.45,1.52,1.61,2.58,3.34,3)
        a.panel(-1.41,1.41,1.623,2.61,3.31,38)
        return
    start=len(a.faces)
    remap={}
    if kind=='bazaar':
        kz.draw(a,j._replace(kind='market'),solid)
        if solid:return
        a.faces[start:]=[(p,{14:19,19:38}.get(t,t),i) for p,t,i in a.faces[start:]]
        # High clerestory, patterned fascia and suspended carpets in the textile bay.
        box(-W,W,-1.16,1.16,4.19,5.,1)
        box(-W,W,-1.3,1.3,5.,5.18,5)
        for s in (-1,1):
            a.panel(-W*s,W*s,s*1.172,4.64,4.99,3)
            a.panel(-2.26*s,2.26*s,s*1.185,4.34,5.16,19)
        for i in range(3):
            drape(W-(i+.5)*w/9,2.68,w/9-.08,1.15,3.48,43+(k+i)%4)
    else:
        if kind=='somsa':
            j=j._replace(kind='kiosk',seed=k-k%3);remap={8:35}
        if kind in ('plov','osh'):
            j=j._replace(kind='tea');remap={12:36 if kind=='plov' else 37}
        tj.draw(a,j,solid)
        if solid:return
        if kind=='somsa':
            for x in (-1.16,1.16):
                box(x-.47,x+.47,1.535,1.705,.941,1.002,10)
                for dx in (-.29,0,.29):
                    q=[a.pt(x+dx+X,Y,Z) for X,Y,Z in [(-.125,1.676,1.01),(.125,1.676,1.01),
                        (.025,1.62,1.175),(-.025,1.62,1.175)]]
                    a.q(q,7,2);a.q(q[::-1],7,2)
            box(-W,W,1.72,1.74,2.145,2.24,12)
        if kind=='pylon' and k%3==2:remap={32:41,33:42,34:18}
        if kind=='fuel' and k%3==2:
            for x in (-2.95,2.95):
                for s in (-1,1):
                    a.panel(x-s*.42,x+s*.42,s*.358,2.29,2.8,41)
                    box(x-.05,x+.05,s*1.4-.05,s*1.4+.05,1.94,4.74,18)
        if kind in ('plov','osh','tea'):
            for x in (-2.85,2.85):a.panel(x-.88,x+.88,3.075,.34,.8,43+(k+int(x>0))%4)
            if kind=='plov':
                # A kazan on the right table, with a broad iron rim and handles.
                box(.92,4.,3.408,3.44,2.52,2.74,8)
                a.panel(.95,3.97,3.45,2.53,2.73,39)
                def pt(i,r,z):
                    t=math.tau*i/10
                    return a.pt(2.88+r*math.cos(t),2.98-r*.53*math.sin(t),z)
                for i in range(10):
                    for r,z,R,Z,col in [(.23,.84,.47,1.14,13),(.48,1.14,.48,1.21,3),(.46,1.2,.02,1.25,2)]:
                        a.q([pt(i,r,z),pt(i+1,r,z),pt(i+1,R,Z),pt(i,R,Z)],7,col)
                box(2.29,3.47,2.95,3.01,1.12,1.18,13)
    if remap:a.faces[start:]=[(p,remap.get(t,t),i) for p,t,i in a.faces[start:]]

def mesh(b,jobs,origin,lite=False,solid=False):
    return kzhighart.mesh(b,jobs,origin,lite,solid,draw,MAT,COLORS,UV)

def attach(bld,jobs,box):
    return geroads.attach(bld,jobs,box,kit=sys.modules[__name__])
