"""Azerbaijani roadside trade, transport and household utilities."""
import math,zlib
import numpy as np
import amstreet,streetkit as st,works
MAT='bne_az_street'

def canopy(a,w,edge,z,k,lite):
    a.box(-w,w,edge-.24,edge,z-.08,z+.72,0,1+k,True)
    a.box(-w,w,edge,edge+.05,z+.02,z+.105,0,0,True)
    length=min(2.45,w*.54)
    if k==0:
        a.box(-length-.1,length+.1,edge-.19,edge+.065,z+.11,z+1.04,0,1,True)
    else:
        a.box(-w,w,edge-.24,edge+.06,z+.72,z+.83,0,4 if k==1 else 0,True)
    a.panel(-length,length,edge+.076,z+.13,z+(.99 if not k else .68),32+k)
    if lite:return
    for side in (-1,1):
        for j in range(2+k):
            x=(w-.28-j*.28)*side
            a.box(x-.085,x+.085,edge,edge+.055,z+.21,z+.59,0,0 if j%2==0 else 4,True)

def mesh(jobs,Mesh,mats,lite=False,collision=False):
    a=st.Kit(lite)
    for kind,c,u,w,g,k in jobs:
        a.wall(c,u)
        draw(a,kind,w,g,k,collision)
    if not a.faces:return
    m=Mesh()
    if collision:a.flush(m,mats,(mats.index(works.MAT),(255,255,255,255)))
    else:amstreet.flush(a,m,mats,st.COL+['507333','a4ba56','fdf1ca','dfb478','246255','c5ad66','bb9857','dec680','58843a','7a9b42','417038'],MAT)
    p,u,t,mi,col=m.arrays()
    return p,u,t,mi,mats,col

def draw(a,kind,w,g,k,solid):
    X=w/2
    def box(x,r,y,s,z,t,col=1,tile=0):a.solid(x,r,y,s,g+z,g+t,tile,col)
    def label(x,r,y,z,t,i):a.panel(x,r,y,g+z,g+t,i+16)
    detail=not (solid or a.lite)
    if kind=='am_grass':
        if not solid:
            import amland
            start=len(a.faces)
            amland.grass(a,g,k,int(w))
            for i in range(start,len(a.faces)):
                pts,t,c=a.faces[i]
                a.faces[i]=(pts,t,c+5)
        return
    if kind=='az_pipe':
        if solid:return
        for x in (-X,X):
            a.tube((x,0,g-1.2),(x,0,g+6.47),.105,12)
            box(x-.19,x+.19,-.19,.19,-1.21,.22,7,11)
            if detail:
                for z in (.46,4.98,6.1):a.tube((x,0,g+z),(x,0,g+z+.085),.14,5)
        a.tube((-X-.11,0,g+6.42),(X+.11,0,g+6.42),.107,12)
        return
    if kind=='az_glass':
        box(-X,X,-.66,.66,-.34,.08,2,11)
        box(-X,X,-.63,-.55,.08,2.45,13)
        for x in (-X+.055,X-.055):
            if solid:box(x-.05,x+.05,-.55,.49,.08,2.45,14)
            else:
                for y in (-.51,.45):box(x-.05,x+.05,y-.04,y+.04,.08,2.45,14)
                box(x-.037,x+.037,-.47,.41,.94,1.04,2)
        box(-X+.16,X-.16,-.45,-.01,.43,.54,3)
        box(-X,X,-.68,.71,2.45,2.61,13)
        if solid:return
        for j in range(3):
            x=-X+j*w/3
            box(x+.045,x+w/3-.045,-.55,-.514,.17,2.4,6)
            box(x+.045,x+w/3-.045,-.514,-.50,1.02,1.09,2)
        if detail:
            for x in (0.,w/3):
                for dx in (-.18,-.04):
                    q=x+dx
                    a.q([a.pt(q-.19,-.49,g+1.22),a.pt(q-.12,-.49,g+1.22),
                         a.pt(q+.23,-.49,g+2.25),a.pt(q+.16,-.49,g+2.25)],0,2)
        box(-X,X,.71,.74,2.47,2.55,6)
        box(-.69,.69,.65,.745,2.22,2.67,13)
        label(-.66,.66,.75,2.25,2.64,19)
        label(-X+.1,-X+w*.33,-.48,1.23,2.32,k%12)
        label(X-.16,-X+.16,-.649,.29,2.21,(k+4)%12)
        for x in (-X+.28,X-.28):box(x-.045,x+.045,-.4,-.08,.08,.43,1)
        if detail:
            for j in range(1,3):
                x=-X+j*w/3
                box(x-.036,x+.036,-.65,-.47,.08,2.45,1)
        return
    if kind in ('az_tea','az_grill'):
        tea=kind=='az_tea'
        trim=21 if tea else 8
        box(-X,X,-1.94,.56,-.42,2.72,20,11)
        box(-X-.12,X+.12,-2.03,1.94,2.72,2.94,trim)
        box(-X,X,.56,1.9,-.24,.09,7,11)
        for x in (-X+.12,X-.12):box(x-.07,x+.07,1.68,1.82,.09,2.72,3)
        if solid:return
        for x in (-1.84,1.84):
            box(x-.79,x+.79,.56,.62,.69,2.2,13)
            for y in (-.74,0,.74):box(x+y-.035,x+y+.035,.62,.67,.68,2.21,5)
            box(x-.82,x+.82,.62,.72,.6,.71,3)
        box(-.62,.62,.56,.65,.09,2.24,3)
        box(-.52,.52,.65,.675,.62,2.15,14)
        box(-1.62,1.62,1.8,1.96,2.27,3.15,trim)
        label(-1.55,1.55,1.975,2.32,3.1,28 if tea else 29)
        for x in (-2.25,2.25):
            box(x-.635,x+.635,1.85,1.95,2.39,2.72,5)
            if detail:
                for j in range(5):
                    q=x-.55+.25*j
                    box(q,q+.1,1.91,1.96,2.26,2.4,trim)
        if tea:
            for x in (-1.84,1.84):
                box(x-.52,x+.52,1.02,1.61,.76,.85,3)
                box(x-.08,x+.08,1.22,1.39,.09,.76,1)
                for side in (-1,1):
                    q=x+side*.68
                    box(q-.17,q+.17,1.13,1.5,.09,.51,3)
                if detail:
                    for q in (x-.25,x+.25):
                        box(q-.065,q+.065,1.21,1.34,.85,.98,5)
        else:
            box(1.22,2.54,1.04,1.67,.09,.94,1)
            box(1.18,2.58,1.02,1.69,.94,1.09,15)
            box(1.16,2.6,.86,1.77,1.92,2.19,14)
            box(1.69,2.04,1.09,1.46,2.19,3.85,1)
            box(1.6,2.13,1.02,1.54,3.85,3.97,14)
            if detail:
                for x in np.linspace(1.34,2.42,8):
                    box(x-.024,x+.024,.98,1.85,1.09,1.13,2)
                    box(x-.052,x+.052,1.13,1.57,1.13,1.2,8)
        return
    # Reuse the common kiosk, canopy and pole geometry with local artwork.
    base={'az_ad':'am_ad','az_store':'am_kiosk','az_bakery':'am_kiosk',
          'az_fruit':'am_fruit','az_melon':'am_fruit','az_mosaic':'am_mosaic'}[kind]
    start=len(a.faces)
    amstreet.draw(a,base,w,g,k,solid)
    if solid:return
    selected=[]
    for i in range(start,len(a.faces)):
        pts,t,c=a.faces[i]
        if 36<=t<40:t=36+(2 if kind=='az_bakery' else 0)+k%2
        elif 40<=t<44:t=42 if kind=='az_melon' else (40,41,43)[k%3]
        elif 44<=t<48:t=46+k%2
        if kind=='az_melon' and min(p[2] for p in pts)>=g+1.14 and max(p[2] for p in pts)<g+1.32:continue
        if kind=='az_bakery' and t==0:
            if c in (6,4,8):c=3
            if g+1.<min(p[2] for p in pts) and max(p[2] for p in pts)<g+2.15:c=5
        selected.append((pts,t,c))
    a.faces[start:]=selected
    if kind=='az_bakery':
        box(-X-.03,X+.03,.95,1.32,2.06,2.14,3)
        for i in range(13):
            x=-X+i*w/13
            box(x,x+w/13,1.31,1.37,1.9,2.14,19 if i%2 else 8)
        box(-X+.25,-X+.61,-.66,-.29,2.72,3.6,3,11)
        box(-X+.18,-X+.68,-.72,-.23,3.6,3.72,14)
        if detail:
            for x in (-1.46,-1.05,1.05,1.46):
                for z in (1.13,1.47):
                    box(x-.16,x+.16,1.04,1.1,z,z+.12,5)
                    box(x-.12,x+.12,1.045,1.105,z+.12,z+.16,20)
    if kind=='az_melon':
        for x in np.linspace(-X+.4,X-.4,9):
            for y in (.36,.72):
                for i in range(8):
                    def point(j,r,h):
                        ang=math.pi*j/4
                        return a.pt(x+math.cos(ang)*r,y+math.sin(ang)*r,g+h)
                    for z,r,Z,R in ((1.14,.1,1.29,.176),(1.29,.176,1.44,.065)):
                        a.q([point(i+1,r,z),point(i,r,z),point(i,R,Z),point(i+1,R,Z)],0,17+i%2)
                box(x-.06,x+.06,y-.06,y+.06,1.43,1.45,17)

def pipes(box,roads,walks,props,park,obstacles,rings,boxes,ground,bands,jobs):
    import azinfra,furniture
    free=azinfra.clearance(roads,rings,props,obstacles,bands)
    origin=np.array(box[:2])
    widths={}
    for r in walks or ():
        fid=r.get('fid')
        widths[fid]=max(widths.get(fid,0.),r.get('w') or 0.)
    for fid,sp,line,_ in roads:
        if sp.cls not in ('residential','unclassified') or sp.link or sp.oneway or not 3.8<=sp.width<=8.5 or len(line)<2:continue
        k=zlib.crc32(f'az-pipe/{fid}'.encode())
        if k%100>=24:continue
        length=furniture._arclen(line)[-1]
        if length<62 or length>2400:continue
        for s in np.arange(29+k%34,length-25,180.):
            a,c,b=furniture._at(line,np.array([s-12,s,s+12]))[0][:,:2]
            if not furniture._owns(box,*c) or np.linalg.norm(b-a)<23.7:continue
            u=np.array([b[1]-a[1],a[0]-b[0]])/np.linalg.norm(b-a)
            h=sp.width/2+max(1.85,widths.get(fid,0.)+.94)
            points=np.linspace(c-u*h,c+u*h,11)
            if not all(free(p,.7,fid) for p in points):continue
            if any(np.linalg.norm(c-origin-j[1])<h+6 for j in jobs if j[0]!='am_grass'):continue
            if any(np.linalg.norm(p[:2]-c)<h+1 for p in park or ()):continue
            if any(np.all(c>=np.array(r[:2])-h) and np.all(c<=np.array(r[3:5])+h) for r in boxes):continue
            z=np.asarray(ground(points))
            if not np.isfinite(z).all() or np.ptp(z)>.98:continue
            jobs.append(('az_pipe',c-origin,u,h*2,z.max(),k))
            return
