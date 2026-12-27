"""Lower Amu Darya, Kyzylkum and former seabed. Coordinates are always checked against Uzbekistan."""
from functools import lru_cache
from pathlib import Path
import gzip,json,math
import numpy as np
import uzbekistan as uz,aralart as art

@lru_cache(1)
def data():
    d=json.loads(gzip.decompress((Path(__file__).parent/'data/uz_aral.bin').read_bytes()))
    for key in ('canals','walls','ships'):
        d[key]=[(i,np.asarray(p)) for i,p in d[key]]
        d[key+'_bounds']=np.array([[*p.min(0),*p.max(0)] for i,p in d[key]])
    return d

def nearby(key,y,x,r=.006):
    d=data()
    a,b,c,e=d[key+'_bounds'].T
    for i in np.flatnonzero((a<y+r)&(b<x+r)&(c>y-r)&(e>x-r)):yield d[key][i]

def west(y,x):
    return bool(y and x and 39.55<y<45.7 and 55.9<x<67 and (y>40.55 or x<60 or x>62.5 and y>40.04)
                and uz.zone(y,x) not in ('','Khorezm'))

def masks(y,x):
    import kgland
    uzbek=kgland.inside(y,x,'UZ')
    # Deliberately leave a broad irrigated belt in the lower Amu Darya delta.
    f=y+.022*np.sin(x*18)+.011*np.sin(x*39+y*29)
    bed=uzbek&(f>43.79+.104*(x-59.09)**2)&(x>58.18)&(x<61.58)
    sand=uzbek&(((x>61.11)&(x<67)&(f>40.32+.104*(x-64.7)**2))|
                ((x<58.32)&(f>41.4))|((f>42.34)&(x>60.48)&(x<63.25))|
                ((f>43.2)&(x<61.7)))&~bed
    return bed,sand

def paint(idx,keep):
    import surface as s,kzland
    y,x=keep['lat'],keep['lon']
    if not np.size(y) or np.size(idx)!=np.size(y) or y.max()<40 or x.min()>67 or x.max()<55.9 or y.min()>45.7:return idx
    ids=np.flatnonzero(np.isin(idx,[s.GRASS,s.DRYGRASS,s.DUSTY,s.LOOSE,s.SAND]))
    if not len(ids):return idx
    y,x=y.ravel()[ids],x.ravel()[ids]
    bed,sand=masks(y,x)
    if not (bed|sand).any():return idx
    noise=kzland.patches(y,x)+.42*np.sin(y*412+x*527)
    out=np.array(idx,copy=True)
    out.flat[ids[sand]]=np.select([noise[sand]>.57,noise[sand]<-1.5],[s.DUSTY,s.DRYGRASS],default=s.SAND)
    out.flat[ids[bed]]=np.where(noise[bed]>.35,s.SAND,s.DUSTY)
    return out

def thin(part,seed):
    import vegetation as v,kzland
    if not len(part):return part
    bed,sand=masks(part.lat,part.lon)
    woody=(part.kind==v.KIND_TREE)|(part.kind==v.KIND_BUSH)
    small=(bed|sand)&woody
    if not small.any():return part
    part.group[small]=v.G_DESERT_SHRUB
    part.kind[small]=v.KIND_BUSH
    part.height[small]=.39+kzland.chance(part,seed+7)[small]*.87
    part.radius[small]=part.height[small]*.77
    return part.take(~small|(kzland.chance(part,seed)>np.where(bed,.967,.83)))

def sites(items,frame,box,own,elev,plan):
    import buildings
    x0,y0,x1,y1=box
    origin=np.array(box[:2]);extra=[]
    def owns(p):
        return own.owns(*p) if own is not None else x0<=p[0]<x1 and y0<=p[1]<y1
    for fid,p in data()['ships']:
        local=np.column_stack(frame.geodetic_to_enu(*p[:-1].T,0.)[:2])
        c,u,A,B=buildings.oriented_box(local)
        if np.any(c<origin-35) or np.any(c>np.asarray(box[2:])+35) or not uz.inside(*p.T):continue
        if u[0]<0:u=-u
        v=np.array([-u[1],u[0]])
        y,x,_=frame.enu_to_geodetic(*c,0.)
        h=elev(np.array([y]),np.array([x]))
        z=float(frame.geodetic_to_enu(y,x,float(np.ravel(h)[0]))[2])
        if not np.isfinite(z):continue
        # OSM also classifies the exhibited hulls as industrial buildings.
        def duplicate(row):
            s=row[0]
            if s.cls not in ('yes',None,'','building','industrial','warehouse','unknown','ship','boat','commercial','factory'):return False
            r=s.ring+origin-c
            ctr=(r.min(0)+r.max(0))*.5
            return abs(ctr@u)<A+.6 and abs(ctr@v)<B+.75 and max(np.ptp(r,axis=0))<2.65*A+2
        items=[r for r in items if not duplicate(r)]
        if not owns(c):continue
        r=c-origin+np.array([-A*u-B*v,A*u-B*v,A*u+B*v,-A*u+B*v])
        s=plan(r,{'class':'industrial','height':4.6,'roof_shape':'flat','seed_id':'moynaq_'+str(fid)},lat=y,lon=x)
        s.uz_farm='wreck';s.uz_zone=None;s.shop=s.steeple=s.tank=s.skel=None
        s.min_h=0.;s.gring=np.full(4,z)
        extra.append((s,z,z))
    return items+extra

def plan(frame,box,roads,props,drives,obstacles,rings,bands,ground,sea,items,prior,fields):
    import azinfra,kzhighways as kh,rusigns,buildings,exitsigns
    from geroadart import Job
    from rudetail import roll
    low=np.array(box[:2]);high=np.array(box[2:]);mid=(low+high)*.5
    y,x,_=frame.enu_to_geodetic(*mid,0.)
    if not west(y,x):return []
    bed,sand=masks(np.array([y]),np.array([x]))
    def xy(p):return np.column_stack(frame.geodetic_to_enu(*p.T,0.)[:2])
    def point(a,b):return np.array(frame.geodetic_to_enu(a,b,0.)[:2])
    obstacles=list(obstacles)+list(drives)
    for j in prior:
        if j.kind in ('crop','cotton','az_irrigation'):continue
        obstacles.append(dict(n=[j.c-j.u*j.width/2,j.c+j.u*j.width/2],w=1. if j.kind.startswith('kz_') else 6.))
    limits=list(rings)
    for s,_,_ in items:
        if s.uz_farm=='wreck':limits.append(s.ring+low)
        if s.ps_yard:
            for c,u,w,*_ in [s.ps_yard[:7],*s.ps_yard[7]]:limits.append(low+c+np.array([-w/2,w/2])[:,None]*u)
    free=azinfra.clearance(roads,limits,props,obstacles,bands)
    jobs=[];reserved=[]
    def add(kind,c,u,w,d,h,seed):
        if len(jobs)>=128 or np.any(c<low) or np.any(c>=high):return False
        v=kh.right(u)
        if any(abs((c-p)@axis)<r+d and abs((c-p)@kh.right(axis))<s+d for p,axis,r,s in reserved):return False
        n=max(1,math.ceil(w/(1.45*d)))
        if not all(free(c+u*w*((i+.5)/n-.5),math.hypot(d,.5*w/n)+.21) for i in range(n)):return False
        pts=np.array([c+u*w*i+v*d*j for i in (-.5,0,.5) for j in (-1,0,1)])
        if not uz.inside(*frame.enu_to_geodetic(*pts.T,0.)[:2]) or not kh.dry(frame,pts,sea):return False
        levels=np.asarray(ground(pts))
        if not np.isfinite(levels).all():return False
        rise=levels[7]-levels[1]
        diff=levels-((pts-c)@u)*rise/w
        tol={'wall':2.7,'canal':.58,'salt':.13,'drift':.31,'saxaul':.6}.get(kind,.55)
        if abs(rise)>w*(.49 if kind=='wall' else .083) or np.ptp(diff)>tol:return False
        z=float(diff.mean())
        jobs.append(Job(kind,c,u,z,w,float(rise),h,int(seed)))
        if kind not in ('wall','canal'):reserved.append((c,u,w/2,d))
        return True

    for Y,X,key in data()['camps']:
        if abs(Y-y)+abs(X-x)<.009:
            angle=key*.717
            add('camp',point(Y,X),np.array([math.cos(angle),math.sin(angle)]),5.6,3.36,4.,key)
    if abs(y-43.789)<.006 and abs(x-59.034)<.009:
        for i,(Y,X) in enumerate(((43.789356,59.03428),(43.786283,59.034902))):
            add('quay',point(Y,X),np.array([1.,0.]),12.,2.25,8.,i)
    for layer in ('walls','canals'):
        fort=layer=='walls'
        for key,p in nearby(layer,y,x):
            line=xy(p)
            for j,(start,end) in enumerate(zip(line,line[1:])):
                if np.any(np.minimum(start,end)>high+1) or np.any(np.maximum(start,end)<low-1):continue
                L=np.linalg.norm(end-start)
                if L<1.:continue
                u=(end-start)/L
                n=math.ceil(L/(13.6 if fort else 12.))
                w=L/n
                for i in range(n):
                    c=start+u*w*(i+.5)
                    if np.any(c<low) or np.any(c>=high):continue
                    if fort:
                        seed=key+43*j+i
                        if seed%17 in (4,5):continue
                        add('wall',c,u,w+.14,2.56,3.15+seed%6*.62,seed)
                    else:add('canal',c,u,w+.025,key*.54,key,i)
    # Some mapped livestock yards have no mapped sheds. Convert only empty, fitted
    # farm plots that already cleared the shared regional planner.
    for j in prior:
        if j.kind=='compound' and j.seed%5==0:
            jobs.append(j._replace(kind='pen',width=19.,height=3.,rise=j.rise*19/j.width))
            reserved.append((j.c,j.u,9.5,6.4))
    if not (bed[0] or sand[0]) or len(rings)>12:return jobs

    # Keep mapped agriculture, managed woods and developed areas clear of dryland props.
    managed=[]
    for f in fields:
        if f is None or not len(f) or 'class' not in f.attrs:continue
        for i in np.flatnonzero(f.kind==3):
            cls=f.attrs['class'][i]
            if cls not in ('farmyard','farmland','vineyard','orchard','residential','industrial','forest','pasture','meadow'):continue
            for part in f.parts(int(i)):
                if not part or len(part[0])<3:continue
                p=np.asarray(part[0])[:,:2]
                if p[:,0].min()>x+.005 or p[:,0].max()<x-.005 or p[:,1].min()>y+.004 or p[:,1].max()<y-.004:continue
                ring=xy(p[:,::-1])
                managed.append(ring)
                if cls not in ('pasture','meadow') or len(part)>1 or roll(f.ids[i],'corral')>=19:continue
                c,u,A,B=buildings.oriented_box(ring[:-1])
                if B>9 and A>14 and all(rusigns.in_ring(c+u*r+kh.right(u)*s,ring) for r in (-10,0,10) for s in (-7,0,7)):
                    add('pen',c,u,19.,6.4,3.,i)
    # Low ribbons of blown sand on the shoulder of open roads. Follow the
    # road tangent, reject the entire ribbon if a bend or driveway crosses it.
    if not rings and not managed and roads and not any(j.kind in ('wall','canal','camp','quay') for j in jobs):
        highway=[r for r in roads if not r[1].link and r[1].cls in ('trunk','primary','secondary','motorway')]
        if highway:
            for i in (-1,1):
                seed=roll((round(x,4),round(y,4),i),'sand')
                if seed>65:continue
                hit=exitsigns._nearest(mid+np.array([i*54.,i*38.]),highway)
                if not hit or hit[0]>150 or np.linalg.norm(hit[7])<.99:continue
                u=hit[7]
                c=hit[6]+kh.right(u)*i*(hit[2].width*.5+3.15)
                add('drift',c,u,11.+seed%6,1.84,.14,seed)
    # World grid instead of random roadside spawns. Most highway verge stays empty.
    if roads:
        import fast
        near=fast.Others([(fid,sp.width/2,line) for fid,sp,line,_ in roads])
    else:near=None
    a,b=frame.enu_to_geodetic(*np.array([(i,j) for i in box[::2] for j in box[1::2]]).T,0.)[:2]
    for r in range(int(a.min()*2300)-1,int(a.max()*2300)+2):
        for t in range(int(b.min()*1740)-1,int(b.max()*1740)+2):
            seed=r*12493+t*119
            k=roll(seed,'aral')
            if k>=(64 if bed[0] else 26):continue
            p=point((r+roll(seed,'y')*.01)/2300,(t+roll(seed,'x')*.01)/1740)
            if np.any(p<low) or np.any(p>=high) or any(rusigns.in_ring(p,g) for g in managed):continue
            if any(abs((p-j.c)@j.u)<=j.width*.5+6 and abs((p-j.c)@kh.right(j.u))<10 for j in jobs if j.kind in ('wall','canal')):continue
            u=np.array([math.cos(seed),math.sin(seed)])
            if bed[0] and k>8:add('salt',p,u,11+seed%11,7.,.1,seed)
            elif k<19:
                if near is not None and not near.clear(p,None,6.):continue
                add('saxaul',p,u,4.,2.,1.72+seed%15*.13,seed)
            elif near is not None and not near.clear(p,None,32.):add('drift',p,u,8.,2.8,.17,seed)
    return jobs

def attach(bld,jobs,box):
    import geroads
    pens=[j for j in jobs if j.kind=='pen']
    if pens:
        # Keep the open pen entrances drivable. A full guard box would suppress
        # the mesh when a vehicle enters the empty part of the enclosure.
        old=bld[1] if bld else []
        bld=geroads.attach(bld,pens,box,art)
        if bld:bld=bld[0],old,bld[2]
        jobs=[j for j in jobs if j.kind!='pen']
    for i in range(0,len(jobs),30):bld=geroads.attach(bld,jobs[i:i+30],box,art)
    return bld
