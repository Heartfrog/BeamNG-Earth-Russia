"""Armenian public transport and roadside trade. Placement in ENU, meshes tile local."""
import zlib
import numpy as np
import streetkit as st,works
MAT='bne_am_street'
UV=np.array([[((i%4*512+9+494*x)/2048,1-(i//4*256+247-238*z)/2048)
              for x,z in ((0,0),(1,0),(1,1),(0,1))] for i in range(32)])

def flush(a,m,mats,colors,material=MAT):
    pts,tiles,cols=zip(*a.faces)
    tokens=[(mats.index(works.MAT),tuple(bytes.fromhex(x))+(255,)) for x in colors]
    tokens.append((mats.index(material),(255,255,255,255)))
    m.quads(np.asarray(pts,float),np.array([UV[t-16] if t>=16 else works.UV[t] for t in tiles]),
            np.array([len(colors) if t>=16 else c for t,c in zip(tiles,cols)]),tokens)

def mesh(jobs,Mesh,mats,lite=False,collision=False):
    a=st.Kit(lite)
    for kind,c,u,w,g,k in jobs:
        a.wall(c,u)
        draw(a,kind,w,g,k,collision)
    if not a.faces:return
    m=Mesh()
    if collision:a.flush(m,mats,(mats.index(works.MAT),(255,255,255,255)))
    else:flush(a,m,mats,st.COL+'bda368 d9bf79 a99e53 809544 567933 92ac53'.split())
    p,u,t,mi,col=m.arrays()
    return p,u,t,mi,mats,col

def draw(a,kind,w,g,k,solid):
    h=w/2
    detail=not (solid or a.lite)
    accent=(6,4,3,8)[(k//5)%4]
    def box(x,X,y,Y,z,Z,col=1,t=0):a.solid(x,X,y,Y,g+z,g+Z,t,col)
    def face(x,X,y,z,Z,t):a.panel(x,X,y,g+z,g+Z,t+16)
    if kind=='am_grass':
        if not solid:
            from amland import grass
            grass(a,g,k,int(w))
        return
    if kind=='am_ad':
        for x in ((0,) if k%2 else (-1.48,1.48)):
            box(x-.15,x+.15,-.15,.15,-.6,3.45)
            if detail:box(x-.34,x+.34,-.34,.34,-.36,.29,7,11)
        box(-h,h,-.13,.13,3,3+h,1)
        if solid:return
        face(-h+.07,h-.07,.145,3.07,2.93+h,k%12)
        face(h-.07,-h+.07,-.145,3.07,2.93+h,(k+5)%12)
        if detail:
            for x in (-1.8,0,1.8):
                box(x-.04,x+.04,0,.49,3+h,3.09+h)
                box(x-.27,x+.27,.36,.55,2.93+h,3.05+h,2)
        return
    if kind in ('am_wing','am_mosaic'):
        wing=kind=='am_wing'
        box(-h,h,-.69,.69,-.38,.08,2,11)
        box(-h,h,-.67,-.51,.08,2.48,2,11)
        for side in (-1,1):
            x=side*(h-.10)
            box(x-.095,x+.095,-.51,.46 if wing else .19,.08,2.48,2,11)
        box(-h,h,-.69,.7,2.48,2.63,0,11)
        box(-h+.23,h-.23,-.43,.01,.44,.53,3)
        if solid:return
        face(-h+.21,h-.21,-.49,.55,2.39,12+(k//7)%4)
        face(h-.16,-h+.16,-.685,.24,2.38,12+(k//7)%4)
        if wing:
            for i in range(3):
                e=.07*(i+1)
                box(-h-e,h+e,-.69,.72+e,2.63+.085*i,2.715+.085*i,accent if i==1 else 2)
        else:box(-h,h,-.7,.72,2.63,2.78,accent)
        box(-.61,.61,.705,.955,2.36,2.72,0)
        face(-.58,.58,.97,2.38,2.7,19)
        for x in (-h+.4,h-.4):box(x-.05,x+.05,-.35,-.05,.08,.44)
        if detail:
            for z in (.68,.83):box(-h+.23,h-.23,-.44,-.4,z,z+.13,3)
            for x in (-h+.4,h-.4):box(x-.04,x+.04,-.46,-.42,.52,.95)
        return
    if kind=='am_kiosk':
        box(-h,h,-1,.93,-.42,2.53,accent)
        box(-h-.12,h+.12,-1.08,1.22,2.53,2.72,2)
        if solid:return
        box(-h+.14,h-.14,.93,.98,.91,2.21,13)
        for x in (-h+.16,-.56,.56,h-.16):box(x-.04,x+.04,.98,1.02,.9,2.23,0)
        box(-h+.1,h-.1,.97,1.21,.88,.97,2)
        box(-h,h,.93,1.06,2.21,2.53,0)
        box(-1.22,1.22,1.06,1.25,2.15,2.73,1)
        face(-1.18,1.18,1.265,2.19,2.71,20+k%4)
        face(-.59,.59,.95,.18,.74,28+(k//13)%4)
        if detail:
            for x in (-h+.24,.66):
                for z in (1.06,1.4,1.74):
                    box(x,x+.81,.99,1.04,z,z+.05,2)
                    for i in range(5):box(x+i*.16,x+.12+i*.16,1,1.035,z+.05,z+.26,(5,8,4,6,2)[(i+int(z*5))%5])
        return
    # Open trestle stand, canvas roof and shallow produce crates.
    for x in (-h+.16,h-.16):
        for y in (-.78,.78):box(x-.052,x+.052,y-.05,y+.05,-.39,2.4,3)
    box(-h+.12,h-.12,.12,.94,-.31,.88,3,11)
    if solid:
        box(-h,h,-1,1,2.29,2.46)
        return
    for i in range(11):
        x=-h+i*w/11
        box(x,x+w/11,-1,1.08,2.33,2.45,0 if i%2 else accent)
        box(x,x+w/11,1,1.08,2.13,2.33,0 if i%2 else accent)
    face(-.95,.95,1.1,2.05,2.52,24+k%4)
    for j in range(5):
        x=-h+.19+j*(w-.36)/5
        col=(12,8,11,5,16)[(k+j)%5]
        box(x,x+.65,.17,.9,.88,1.07,5)
        box(x+.04,x+.61,.21,.86,1.07,1.14,col)
        if detail:
            for i in range(3):
                for y in (.29,.55):
                    q=x+.08+i*.17
                    box(q,q+.14,y,y+.17,1.14,1.23+.03*((i+j)%2),col)
    if (k//4)%2:
        box(-h+.16,h-.16,-.85,-.5,1.29,1.36,3)
        if detail:
            for i in range(12):
                x=-1.52+i*.26
                box(x,x+.17,-.77,-.58,1.36,1.63,5 if i%3 else 8)
                box(x,x+.17,-.77,-.58,1.63,1.67,0)
    face(-.75,.75,.965,.17,.74,24+k%4)
def plan(box,lines,props,park,obstacles,rings,boxes,fuel,ground,bands,walks=(),region=0,az=False):
    import fast,furniture,islands
    if not lines:return []
    origin=np.array(box[:2])
    roads=fast.Others([(fid,sp.width/2,p) for fid,sp,p,_ in lines])
    drives=fast.Others([(i,float(o.get('w') or 4)/2,o['n']) for i,o in enumerate(obstacles) if 'n' in o])
    circles=islands.ring_fids(lines)
    widths={}
    for walk in walks or ():
        key=walk.get('fid')
        widths[key]=max(widths.get(key,0.),float(walk.get('w') or 2.))
    objects=np.asarray([p[1:3] for p in props if len(p)>=3 and isinstance(p[1],(int,float,np.number))]
        +[p[:2] for p in park or ()],float).reshape(-1,2)
    stations=np.asarray([p['pos'][:2] for site in fuel for p in site['props']],float).reshape(-1,2)
    spans=np.asarray([[np.min(r,0)[:2],np.max(r,0)[:2]] for r in rings if len(r)]
        +[[r[:2],r[3:5]] for r in boxes],float).reshape(-1,2,2)
    jobs=[]
    for fid,sp,p,_ in lines:
        if sp.link or sp.kind!='paved' or fid in circles or sp.cls not in ('primary','secondary','tertiary','trunk','residential','unclassified'):continue
        if len(p)<2 or not 4.5<=sp.width<=22:continue
        length=furniture._arclen(p)[-1]
        if length<50 or not np.isfinite(length):continue
        # Only inspect stations near this tile, including the shoulder offset.
        arc=furniture._arclen(p)
        lo,hi=np.minimum(p[1:,:2],p[:-1,:2]),np.maximum(p[1:,:2],p[:-1,:2])
        hit=np.flatnonzero(((lo<=np.array(box[2:])+25)&(hi>=origin-25)).all(1))
        if not len(hit):continue
        start=max(0,int((arc[hit[0]]-72)//90)*90)
        for i in range(start,int(min(length-24,arc[hit[-1]+1])),90):
            k=zlib.crc32((('az' if az else 'am')+f'-shop/{fid}/{i}').encode())
            s=i+24+(k>>12)%48
            if s>length-22 or k%100>=(46 if sp.urban else 34):continue
            board=(k//100)%100<(29 if sp.urban else 46)
            if board and sp.cls in ('residential','unclassified'):continue
            if not board and sp.cls=='trunk':continue
            large=az and not board and sp.cls!='residential' and k//10000%100<(28 if sp.urban else 43)
            a,c,b=furniture._at(p,np.array([s-13,s,s+13],float))[0][:,:2]
            if np.linalg.norm(b-a)<25.6 or not roads.clear(c,fid,sp.width/2+5):continue
            u=(b-a)/np.linalg.norm(b-a)*(1 if (k>>22)%2 else -1)
            n=np.array([-u[1],u[0]])
            q=c+n*(sp.width/2+max(7.5 if large else 6.4 if board else 5.3,widths.get(fid,0.)+(4.1 if large else 3.5 if board else 1.8)))
            if not furniture._owns(box,*q):continue
            r=4.35 if large else 3.5 if board else 2.65
            if not roads.clear(q,None,r+.6) or not drives.clear(q,None,r+1):continue
            if np.any(((q>spans[:,0]-r-.6)&(q<spans[:,1]+r+.6)).all(1)):continue
            if np.any(((objects-q)**2).sum(1)<(r+3)**2) or np.any(((stations-q)**2).sum(1)<18**2):continue
            if any(np.linalg.norm(q-origin-j[1])<(120 if board else 65) for j in jobs):continue
            if bands is not None and bands.points(q[None,:],r)[0]:continue
            if board:u=.6*u+.8*n
            v=np.array([-u[1],u[0]])
            sample=np.array([q]+[q+u*x+v*y for x in ((-3,3) if large else (-2,2)) for y in ((-2,2) if large else (-1,1))]+[c])
            z=np.asarray(ground(sample),float)
            if not np.isfinite(z).all() or np.ptp(z[:-1])>(.65 if board else .32) or abs(z[-1]-z[0])>1:continue
            kind='am_ad' if board else 'am_kiosk' if sp.urban else 'am_fruit'
            if az:
                if board:kind='az_ad'
                elif large:kind='az_tea' if k//41%2 else 'az_grill'
                elif sp.urban:kind='az_bakery' if k//29%3==0 else 'az_store'
                else:kind='az_melon' if k//31%2 else 'az_fruit'
            jobs.append((kind,q-origin,u,6. if board or large else 4.,z[0],k>>8))
            if len(jobs)>=4:break
        if len(jobs)>=4:break
    if region:
        from amland import verges
        jobs+=verges(region,box,lines,roads,drives,objects,spans,stations,ground,bands,widths,circles,jobs)
    return jobs
