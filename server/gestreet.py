"""Georgian street furniture, in the same local frame as streetkit."""
import math
import numpy as np
from rudetail import roll

def draw(a,kind,w,g,k,collision):
    def box(x,X,y,Y,z,Z,col=1,t=0):
        a.solid(x,X,y,Y,g+z,g+Z,t,col)
    def ad(x,X,y,z,Z,i):
        if not collision:a.panel(x,X,y,g+z,g+Z,16+i)
    h=w*.5
    if kind=='ge_posters':
        box(-h,h,-.07,.07,-.4,2.04,2,11)
        box(-h,h,-.13,.13,2.04,2.17,1)
        for x in np.linspace(-h,h,6):box(x-.075,x+.075,-.13,.13,-.38,2.22,2)
        if not collision:
            for i in range(3):
                x=(i-1)*w/5
                ad(x-.92,x+.92,.086,.63,1.55,24+k%8 if i!=1 else k%24)
        return
    if kind=='ge_van':
        if collision:box(-2.46,2.48,-.93,.93,.17,2.31);return
        # Short-wheelbase marshrutka, front at +x.
        box(-2.43,2.48,-.95,.95,.35,1.22,12)
        box(-2.42,1.72,-.94,.94,1.22,2.33,12)
        box(-2.33,1.64,-.91,.91,2.33,2.42,12)
        box(1.72,2.45,-.94,.94,1.22,1.31,12)
        def face(pts,col):a.q([a.pt(x,y,g+z) for x,y,z in pts],0,col)
        face([(2.27,.91,1.31),(2.27,-.91,1.31),(1.72,-.91,2.28),(1.72,.91,2.28)],13)
        for side in (-1,1):
            pts=[(1.72,.91*side,1.31),(2.27,.91*side,1.31),(1.73,.91*side,2.26),(1.72,.91*side,2.26)]
            face(pts if side==1 else pts[::-1],12)
            y=side*.956
            for i in range(5):
                x=-2.32+i*.8
                box(x,x+.732,y-.01,y+.01,1.33,2.07,13 if (i+k)%3 else 14)
            box(-2.43,2.45,y-.012,y+.012,.60,.71,1)
            for x in (-1.58,1.58):
                for r,dy,col in ((.365,.062,15),(.186,.077,2)):
                    n=8 if a.lite else 12
                    for i in range(0,n,2):
                        def pt(j):
                            t=side*j*math.tau/n
                            return (x+r*math.cos(t),y+side*dy,.365+r*math.sin(t))
                        face([pt(i),pt(i+1),pt(i+2),(x,y+side*dy,.365)],col)
            box(2.48,2.505,side*.72-.14,side*.72+.14,.88,1.07,0)
            box(-2.46,-2.43,side*.83-.072,side*.83+.072,.68,1.2,8)
            box(-2.45,-2.42,side*.435-.39,side*.435+.39,1.28,2.08,13)
            if not a.lite:
                box(.84,.87,y-.025,y+.025,.71,2.21,1)
                box(.52,.73,y-.029,y+.029,1.07,1.13,1)
                box(1.52,1.72,side*1.044-.092,side*1.044+.092,1.49,1.76,1)
        box(2.48,2.52,-.46,.46,.67,1.11,15)
        for x in (-2.48,2.49):
            box(x-.04,x+.04,-.955,.955,.36,.55,1)
            box(x-.05,x+.05,-.24,.24,.42,.55,0)
        return
    if kind in ('ge_bakery','ge_kiosk'):
        bakery=kind=='ge_bakery'
        color=3 if bakery else (4,6)[k%2]
        box(-h,h,-.97,.85,-.44,2.55,color,11 if bakery else 0)
        box(-h-.12,h+.12,-1.04,1.17,2.55,2.73,1)
        if collision:return
        box(-h+.17,h-.17,.85,.91,.93,2.12,13)
        for x in (-h+.17,0,h-.17):box(x-.045,x+.045,.91,.95,.91,2.13,2)
        box(-h+.11,h-.11,.84,1.18,.82,.95,2)
        box(-h-.1,h+.1,1.05,1.18,2.04,2.6,color)
        ad(-1.24,1.24,1.192,2.06,2.58,116+(0 if bakery else 2)+k%2)
        if not a.lite:
            for i in range(10):
                x=-h+.28+i*(w-.56)/10
                if bakery:
                    for j in range(3):
                        box(x+.027*j,x+.26-.027*j,.926,1.09,.96+.047*j,1.007+.047*j,5)
                else:
                    box(x,x+.21,.926,1.04,.96,1.27,4+i%6)
                    box(x+.049,x+.161,.956,1.01,1.27,1.34,2)
            ad(-.63,.63,.863,.14,.75,24+k%8 if not bakery else 12+k%12)
        return
    assert kind in ("ge_mosaic","ge_glass")
    old=kind=='ge_mosaic'
    box(-h,h,-.69,.68,-.35,.09,2,11)
    box(-h,h,-.71,.76,2.34,2.58,2 if old else 1)
    box(-h+.21,h-.21,-.49,-.04,.47,.56,3)
    for x in (-h+.32,h-.44):box(x,x+.11,-.43,-.09,.09,.47)
    if old:
        box(-h,h,-.68,-.54,.09,2.34,2,11)
        for x in (-h,h-.16):box(x,x+.16,-.54,.47,.09,2.34,2,11)
        ad(-h+.18,h-.18,-.527,.74,2.26,112+k%4)
        ad(h-.08,-h+.08,-.695,.36,2.28,k%24)
        for i in range(8):
            x=-h+w*i/8
            box(x,x+w/8,.75,.8,2.34,2.58,(4,5,8,2)[i%4])
    else:
        for x in (-h+.045,h-.045):
            box(x-.045,x+.045,-.62,-.52,.09,2.34)
            box(x-.045,x+.045,.43,.53,.09,2.34)
        box(-h,h,-.62,-.54,.09,.72,1)
        box(-h,h,-.63,-.53,1.97,2.34,1)
        box(-h+.075,-h+w*.49,-.62,-.53,.72,1.97,1)
        ad(-h+.09,-h+w*.49,-.519,.76,1.94,k%24)
        ad(-h+w*.49,-h+.09,-.635,.76,1.94,24+k%8)
        box(-h,h,.74,.79,2.36,2.57,4)
        ad(-.65,.65,.798,2.27,2.59,120)
        if not a.lite:
            for z in (.97,1.11):box(0,h,-.6,-.56,z,z+.037,2)

def vans(park,origin,frame,box,jobs,ground):
    import furniture
    chosen=[]
    for i,row in enumerate(park):
        if len(row)<4 or (len(row)>4 and row[4]!=1):continue
        x,y,z,yaw=row[:4]
        if not np.isfinite(row[:4]).all() or not furniture._owns(box,x,y):continue
        lat,lon,_=frame.enu_to_geodetic(x,y,0.)
        k=roll((round(float(lat),5),round(float(lon),5)),'marshrutka')
        if k>=3:continue
        c=np.array([x,y])-origin
        u=np.array([math.cos(math.radians(yaw)),math.sin(math.radians(yaw))])
        if any(np.linalg.norm(c-p)<(72 if kind=='ge_van' else 4.5+w*.5) for kind,p,_,w,*_ in jobs):continue
        heights=np.asarray(ground(np.array([c-2*u,c+2*u])+origin))
        if not np.isfinite(heights).all() or np.ptp(heights)>.19 or np.max(abs(heights-z))>.23:continue
        jobs.append(('ge_van',c,u,5.06,z+.017,k))
        chosen.append(i)
        if len(chosen)>=2:break
    return set(chosen)

def pergola(m,s,g,lite,materials):
    import streetkit as st
    c,u,width,offset,angle,k,profile,sides=s.ps_yard[:8]
    if angle!=90 or not sides or abs(offset)+2.55>width/2 or k//31%100>=61:return
    n=np.array([-u[1],u[0]])
    depth=min(4.7,float(np.min((s.ring-c)@n))-.72)
    if depth<2.42:return
    z=max(profile) if profile is not None else g
    a=st.Kit(lite);a.wall(c+offset*u,u)
    def beam(x,X,y,Y,h,H,col):a.solid(x,X,-Y,-y,z+h,z+H,0,col)
    for x in (-2.28,2.28):
        for y in (.23,depth-.18):beam(x-.073,x+.073,y,y+.13,-.89,3.42,3)
        beam(x-.09,x+.09,0,depth,3.42,3.55,3)
    for i,y in enumerate(np.linspace(.06,depth-.11,5)):
        beam(-2.45,2.45,y,y+.116,3.54,3.66,3)
        for j in range(4):
            x=-2.42+j*1.21
            h=3.63+.04*((i+j+k)%3)
            beam(x,x+1.24,y-.16,y+.31,h,h+.19,10+(i+j+k)%2)
            if not lite:
                for b in range(3):
                    p=x+.37*b
                    H=h+.05*((i+b+j)%3)
                    beam(p,p+.46,y-.24,y+.39,H-.09,H+.26,10+(b+j)%2)
            if not lite and (i*5+j+k)%3==0:
                beam(x+.3,x+.47,y-.08,y+.08,3.30,h,16)
                beam(x+.35,x+.43,y-.05,y+.05,3.21,3.30,16)
    a.flush(m,materials)

def cables(wires,frame,elev,az=False,kz=False,tj=False,uz=False,tm=False,md=False):
    """Attach lower bundles to existing concrete pole pairs."""
    import furniture as f,russian,runetwork
    seen=set();pending=[]
    for wire in wires:
        ends=f.wire_ends(wire)
        if not ends or not all(p and p[0]==runetwork.STYLE.group for p in ends):continue
        key=tuple(sorted(tuple(p[1:3]) for p in ends))
        if key in seen:continue
        seen.add(key)
        if len(pending)>=160:break
        a,b=ends
        country=russian.borders().at if az or kz or tj or uz or tm or md else russian.country
        if any(country(*map(float,frame.enu_to_geodetic(*p[1:3],0.)[:2]))!=('MD' if md else 'TM' if tm else 'UZ' if uz else 'TJ' if tj else 'KZ' if kz else 'AZ' if az else 'GE') for p in ends):continue
        if (az or kz or tj or uz or tm or md) and math.dist(a[1:3],b[1:3])>94:continue
        anchors=[(0.,0.,7.75),(0.,0.,7.12)]
        if az or kz or tj or uz or tm or md:anchors.extend([(.12,0.,7.49),(-.12,0.,6.87)])
        if math.dist(a[1:3],b[1:3])>53:anchors=anchors[:2 if az or kz or tj or uz or tm or md else 1]
        lines=f.wire_lines([p[1:5] for p in ends],anchors,.014,max_span=94)
        if not lines:continue
        source=wire[0] if isinstance(wire,tuple) else wire
        pending.extend(f.with_ends(lines,a,b,*f.wire_mounted(wire),
                       getattr(source,'support_ids',None),getattr(source,'span_id',None)))
    if not pending:return
    points=np.vstack([line for line,r in pending])
    lat,lon,_=frame.enu_to_geodetic(*points[:,:2].T,0.)
    clear=points[:,2]-frame.geodetic_to_enu(lat,lon,elev(lat,lon))[2]
    start=0
    for wire in pending:
        end=start+len(wire[0])
        if np.all(clear[start:end]>4.8):wires.append(wire)
        start=end

def channels(box,lines,walks,park,props,obstacles,rings,ground,bands):
    """Short open runs beside residential roads. Skip frontages with pavement, ramps or parking."""
    import fast,furniture
    from geroadart import Job
    walked={w.get('fid') for w in walks or ()}
    eligible=[(fid,sp,p) for fid,sp,p,_ in lines if sp.cls=='residential' and not sp.link and
              fid not in walked and len(p)>1 and roll(fid,'ge_channel')<47]
    if not eligible:return []
    pavement=fast.Others([(fid,sp.width/2,p) for fid,sp,p,_ in lines])
    drives=fast.Others([(i,float(r.get('w') or 4)/2,r['n']) for i,r in enumerate(obstacles) if 'n' in r])
    walls=np.asarray([(r[:,:2].min(0),r[:,:2].max(0)) for r in rings if len(r)]).reshape(-1,2,2)
    objects=np.asarray([p[1:3] for p in props if len(p)>2 and isinstance(p[1],(float,int,np.number))]+[p[:2] for p in park or ()],float).reshape(-1,2)
    sites=[]
    for fid,sp,p in eligible:
        arc=furniture._arclen(p)
        if arc[-1]<25:continue
        s=np.arange(10,arc[-1]-9,4.)
        xy,t=furniture._at(p,s)
        side=1 if roll(fid,'side')<50 else -1
        for q,u in zip(xy[:,:2],t*side):
            if len(sites)>=65:break
            if np.linalg.norm(u)<.99:continue
            c=q+np.array([-u[1],u[0]])*(sp.width/2+.94)
            if not furniture._owns(box,*c):continue
            pts=np.array([c-2*u,c,c+2*u])
            if not all(pavement.clear(x,None,.46) and pavement.clear(x,fid,2) and drives.clear(x,None,1.1) for x in pts):continue
            if np.any(((c>walls[:,0]-2.6)&(c<walls[:,1]+2.6)).all(1)):continue
            if len(objects) and np.any(((objects-c)**2).sum(1)<3.5**2):continue
            if bands and np.any(bands.points(pts,.6)):continue
            sites.append((pts,u,q))
    if not sites:return []
    zs=np.asarray(ground(np.vstack([np.vstack((pts,q)) for pts,u,q in sites]))).reshape(-1,4)
    return [Job('channel',pts[1],u,z[1],4.,z[2]-z[0]) for (pts,u,_),z in zip(sites,zs)
            if np.isfinite(z).all() and abs(z[1]-z[3])<.2 and abs(z[2]-z[0])<.69 and abs(z[0]+z[2]-2*z[1])<.14]
