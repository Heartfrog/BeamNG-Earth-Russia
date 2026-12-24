"""Russian stop and courtyard meshes. Local +y faces the street."""
import math,zlib
import numpy as np
import streetkit as st

def draw(a,kind,w,g,k,collision):
    def block(x,X,y,Y,z,Z,c=1,t=0):
        a.solid(x,X,y,Y,g+z,g+Z,t,c)
    detail=not (a.lite or collision)
    accent=(3,4,6,8,5)[k%5]
    if kind=='court':
        # Low landscaped border, two slatted benches and a sandpit.
        block(-4,4,-3,3,-.35,.04,7,11)
        for y in (-3,2.85):
            for x in (-4,1):
                block(x,x+3,y,y+.15,.04,.19,0)
        for x in (-3.45,1.65):
            block(x,x+1.8,-2.4,-1.94,.40,.5,3)
            for i in (x+.15,x+1.55):
                block(i,i+.1,-2.39,-2,.04,.4)
                block(i,i+.1,-2.43,-2.35,.49,.91)
            block(x,x+1.8,-2.44,-2.32,.72,.96,3)
        if k%4==0:
            if (k//10000)%3==1:
                import rudetail
                rudetail.drying_rack(block,k,detail)
                return
            for x in (-2,1):
                block(x,x+1,.5,1.5,.04,.46,0)
                block(x+.07,x+.93,.57,1.43,.46,.63,4)
            return
        block(1,3,.2,2.2,.04,.18,5)
        for y in (.16,2.15):block(.93,3.07,y,y+.1,.05,.31,8)
        for x in (.93,2.97):block(x,x+.1,.26,2.15,.05,.31,6)
        # Painted climbing frame with overhead bars and a side ladder.
        for x in (-3,-.6):
            for y in (.1,1.3):block(x,x+.09,y,y+.09,.04,2.1,8)
            block(x,x+.09,.1,1.39,2.1,2.19,5)
        for y in (.1,1.3):block(-3,-.51,y,y+.09,2,2.1,6)
        if detail:
            for x in np.arange(-2.7,-.6,.3):block(x,x+.05,.19,1.3,2.02,2.08,5)
            for z in np.arange(.35,2,.3):block(-3,-2.91,.19,1.3,z,z+.05,5)
        return
    h=w/2
    village=kind in ('rural','mosaic')
    block(-h,h,-.69,.69,-.39,.08,2,11)
    block(-h,h,-.68,-.55,.08,2.38,2 if village else 0,11)
    block(-h,h,-.7,.71,2.38,2.56,accent)
    block(-h,h,-.7,.71,2.56,2.61,0)
    for x in (-h,h-.14):
        block(x,x+.14,-.55,.15 if village else .58,.08,2.38,accent if village else 2,11)
        if detail and not village:
            for z in (.5,1,1.5,2):
                block(x-.01,x+.15,.58,.61,z,z+.13,accent)
    block(-h+.23,h-.23,-.48,-.06,.47,.56,3)
    for x in (-h+.32,h-.43):block(x,x+.11,-.46,-.09,.08,.47)
    if not collision:
        if kind=='mosaic':
            a.panel(-h+.16,h-.16,-.53,g+.95,g+2.31,144+k%4)
            a.panel(h-.09,-h+.09,-.70,g+.46,g+2.29,144+(k+1)%4)
        else:
            a.panel(-h+.19,h-.19,-.535,g+.86,g+2.22,16+k%128)
            a.panel(h-.12,-h+.12,-.696,g+.59,g+2.25,16+(k+31)%128)
    if detail:
        for z in (.66,.81):block(-h+.23,h-.23,-.54,-.49,z,z+.11,3)
        if village:
            for i in range(7):
                x=(i-3)*.28
                block(x-.1,x+.1,.71,.73,2.41,2.53,(5,0,6)[i%3])
        else:
            for x in (-h+.18,h-.26):block(x,x+.08,.51,.59,.08,2.38,1)

def stops(props,lines,frame,origin,am=False,az=False):
    import shelters
    dims={d.group:d for d in shelters.SHELTERS.values()}
    jobs=[];taken=set()
    for i,row in enumerate(props):
        if row[0] not in dims:continue
        _,x,y,z,yaw=row[:5]
        d=dims[row[0]]
        p=np.array([x,y])
        best=60**2;town=False
        for line in lines:
            if len(line)<4 or len(line[0])<2:continue
            q=np.asarray(line[0])[:,:2]
            v=np.diff(q,axis=0);r=p-q[:-1]
            t=np.clip((v*r).sum(1)/np.maximum(1e-8,(v*v).sum(1)),0,1)
            dist=((r-v*t[:,None])**2).sum(1).min()
            if dist<best:best=dist;town=bool(line[3])
        lat,lon,_=frame.enu_to_geodetic(x,y,0.)
        k=zlib.crc32(f'{lat:.5f}/{lon:.5f}'.encode())
        rad=math.radians(yaw)
        u=np.array([math.sin(rad),-math.cos(rad)])
        kind='urban' if town else 'rural'
        cc=st.russian.country(float(lat),float(lon))
        if cc=='GE':
            kind='ge_glass' if k//7%100<(76 if town else 24) else 'ge_mosaic'
        if not town and cc=='UA':
            if k//4%100 < (65 if lon<27 else 30):kind='mosaic'
        if az:kind='az_glass' if k%100<(78 if town else 22) else 'az_mosaic'
        elif am:kind='am_wing' if k%2 else 'am_mosaic'
        jobs.append((kind,p-origin,u,min(4.3 if town else 2.88,2*d.half),z-d.lift,k))
        taken.add(i)
    return jobs,taken

def courtyard(items,lines,origin,size,frame,elev,props,boxes,rings,drives):
    # Reserve a 5.6 m radius around the full 8 x 6 m pad.
    if not items or elev is None:return []
    candidates=[]
    for s,_,_ in items:
        if not getattr(s,'ru_site',False):continue
        if s.cls not in ('apartments','residential') or (s.floors or 0)<3:continue
        k=int(s.seed*1000000007)
        if k%100>=54:continue
        r=s.ring
        for a,b in zip(r,np.roll(r,-1,axis=0)):
            length=np.linalg.norm(b-a)
            if length<14:continue
            u=(b-a)/length
            n=np.array([-u[1],u[0]])
            c=(a+b)/2
            if (r.mean(0)-c)@n>0:n=-n
            for offset in (11,16):
                site=c+offset*n
                if np.all(site>6) and np.all(site<size-6):candidates.append((site,u,k,id(s)))
    if not candidates:return []
    bounds=[(np.array(b[:2]),np.array(b[3:5])) for b in boxes]
    for ring in rings or ():
        q=np.asarray(ring)[:,:2]
        if len(q):bounds.append((q.min(0),q.max(0)))
    obstacles=[(np.asarray(line[0])[:,:2],float(line[1])) for line in lines]
    obstacles.extend((np.asarray(d['n'])[:,:2],d.get('w',4)/2) for d in drives if 'n' in d)
    points=np.array([p[1:3] for p in props if len(p)>=3 and isinstance(p[1],(float,int,np.number))],float).reshape(-1,2)
    def blocked(p):
        if any(np.all(p+5.6>lo) and np.all(p-5.6<hi) for lo,hi in bounds):return True
        if np.any(((points-p)**2).sum(1)<36):return True
        for q,w in obstacles:
            if len(q)<2:continue
            v=np.diff(q,axis=0);r=p-q[:-1]
            t=np.clip((v*r).sum(1)/np.maximum(1e-8,(v*v).sum(1)),0,1)
            if np.any(((r-v*t[:,None])**2).sum(1)<(w+8)**2):return True
        return False
    result=[];used=set()
    for c,u,k,owner in candidates[:36]:
        if owner in used or any(np.linalg.norm(c-j[1])<48 for j in result):continue
        p=c+origin
        if blocked(p):continue
        xy=np.array([p+i*u+j*np.array([-u[1],u[0]]) for i in (-4,0,4) for j in (-3,0,3)])
        lat,lon,_=frame.enu_to_geodetic(*xy.T,0.)
        z=np.asarray(frame.geodetic_to_enu(lat,lon,elev(lat,lon))[2])
        if np.isfinite(z).all() and np.ptp(z)<.26:
            # A second site is a quiet seating court if a playground already exists.
            if (result and result[0][-1]%4) or (k%100>=33 and k%4!=1):k-=k%4
            result.append(('court',c,u,8,float(z.max()),k))
            used.add(owner)
            if len(result)==2:break
    return result

def apply(bld,props,lines,frame,box,elev,items,rings,drives,fuel=(),context=None,am_roads=None,az_roads=None):
    import buildings as b
    origin=np.array(box[:2])
    meshes,boxes,col=bld or ([],[],None)
    az=az_roads is not None
    am=am_roads is not None
    render=st.mesh
    if am:
        import amguides,amstreet
        if not amguides.interior(frame,box):return bld
        render=amstreet.mesh
    if az:
        import azguides,azstreet,amstreet
        if not azguides.interior(frame,box):return bld
        render=azstreet.mesh
    jobs,taken=stops(props,lines,frame,origin,am,az)
    if az:
        import azland
        lat,lon,_=frame.enu_to_geodetic((box[0]+box[2])/2,(box[1]+box[3])/2,0.)
        zone=int(azland.profiles(lat,lon))
        if zone==azland.BAKU:
            for p in props:
                if p[0]=='deciduous' and len(p)>=7 and int(p[4]*10)%10<3:
                    p[0]='palm'
                    p[6]=max(5.5,min(10.,p[6]))
        jobs+=amstreet.plan(box,az_roads,props,context[2],drives,rings,boxes,fuel,context[1],context[3],
                            context[0],region=azland.verge(zone),az=True)
        azstreet.pipes(box,az_roads,context[0],props,context[2],drives,rings,boxes,context[1],context[3],jobs)
    elif am:
        try:
            import amland
            lat,lon,_=frame.enu_to_geodetic((box[0]+box[2])/2,(box[1]+box[3])/2,0.)
            amland.street(props,lat,lon)
            jobs+=amstreet.plan(box,am_roads,props,context[2],drives,rings,boxes,fuel,context[1],context[3],
                               context[0],int(amland.profiles(lat,lon)))
        except Exception:
            st.logging.getLogger('earthd.transit').exception('Armenian roadside trade skipped')
    else:
        try:
            jobs+=courtyard(items,lines,origin,np.subtract(box[2:],origin),frame,elev,props,boxes,rings,drives)
        except Exception:
            st.logging.getLogger('earthd.transit').exception('Courtyard skipped')
    import ruhomes
    ge=frame is not None and st.russian.tile_country(frame,box)=='GE' and st.russian.interior(frame,box)
    occupied=set()
    if ge and context and context[2]:
        import gestreet
        occupied=gestreet.vans(context[2],origin,frame,box,jobs,context[1])
    fascia=ruhomes.station_mesh(fuel,origin,b,False,ge,am,az)
    additions=None
    if not (az or am) and context is not None:
        try:
            import estate
            features,paths,reserved=estate.plan(frame,box,items,lines,rings,drives,props,boxes,jobs,context)
            if features or paths:
                additions=(estate.mesh(features,paths,b.Mesh,b.MATERIALS),
                           estate.mesh(features,paths,b.Mesh,b.MATERIALS,lite=True),
                           estate.mesh(features,paths,b.Mesh,b.MATERIALS,collision=True),reserved)
        except Exception:
            st.logging.getLogger('earthd.transit').exception('Apartment grounds skipped')
    candidates={id(p) for w in (context[0] or ()) for p in w.get('ge_palms',())} if context else set()
    palms=[i for i,p in enumerate(props) if id(p) in candidates][:32] if candidates else []
    if not jobs and fascia is None and additions is None and not palms:return bld
    near=render(jobs,b.Mesh,b.MATERIALS)
    far=render(jobs,b.Mesh,b.MATERIALS,lite=True)
    extra=render(jobs,b.Mesh,b.MATERIALS,collision=True)
    guards=[]
    if additions is not None:
        def join(a,bmesh):
            if a is None:return bmesh
            return a if bmesh is None else b._concat([a,bmesh])
        near=join(near,additions[0])
        far=join(far,additions[1])
        extra=join(extra,additions[2])
        guards.extend(additions[3])
    if fascia is not None:
        distant=ruhomes.station_mesh(fuel,origin,b,True,ge,am,az)
        near=b._concat([near,fascia]) if near is not None else fascia
        far=b._concat([far,distant]) if far is not None else distant
    if palms:
        import gecoast
        rows=[props[i] for i in palms]
        def planted(mesh,lite):
            trees=gecoast.row_mesh(b,rows,origin,lite)
            return b._concat([mesh,trees]) if mesh is not None else trees
        near,far=planted(near,False),planted(far,True)
        taken.update(palms)
    if col is not None:extra=b._concat([col,extra]) if extra is not None else col
    if frame is not None and (atlas:=st.russian.atlas(frame,box)):
        import belarus
        near,far=belarus.local_mesh(near,atlas),belarus.local_mesh(far,atlas)
    for kind,c,u,w,g,k in jobs:
        if az:
            if kind in ('az_pipe','am_grass'):continue
            depth=2.1 if kind in ('az_tea','az_grill') else 1.4
            r=abs(u)*w/2+abs(u[::-1])*depth
            guards.append([*(origin+c-r),g-.6,*(origin+c+r),g+(6.2 if kind=='az_ad' else 4.)])
            continue
        if kind=='am_grass':continue
        if am:
            r=abs(u)*w/2+abs(u[::-1])*1.3
            guards.append([*(origin+c-r),g-.6,*(origin+c+r),g+(6.2 if kind=='am_ad' else 3)])
            continue
        radius=abs(u)*w/2+abs(u[::-1])*(3 if kind=='court' else 1.2 if kind=='ge_van' else .72)
        guards.append([*(origin+c-radius),g-.4,*(origin+c+radius),g+2.7])
    import roads
    parts=list(meshes)
    def combine(a,bmesh):
        names=list(a[4])
        for name in bmesh[4]:
            if name not in names:names.append(name)
        remap=np.array([names.index(name) for name in bmesh[4]])
        right=(*bmesh[:3],remap[bmesh[3]],names,bmesh[5])
        return b._concat([(*a[:4],names,a[5]),right])
    for i in reversed(range(min(len(parts),roads.BLD_PARTS_MAX))):
        old=parts[i]
        if len(old[0])+len(near[0])>57000:continue
        lite=old[6] if len(old)>6 else None
        if lite is not None and len(lite[0])+len(far[0])>57000:continue
        parts[i]=combine(old,near)
        if lite is not None:parts[i]+=(combine(lite,far),)
        break
    else:
        if len(parts)>=roads.BLD_PARTS_MAX:return bld
        parts.append(near+(far,))
    result=(parts,[*boxes,*guards],extra)
    if occupied:context[2][:]=[p for i,p in enumerate(context[2]) if i not in occupied]
    props[:]=[p for i,p in enumerate(props) if i not in taken]
    return result
