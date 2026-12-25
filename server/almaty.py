"""Southern Kazakhstan buildings, aryks and avenue planting."""
from functools import lru_cache
from pathlib import Path
import gzip,json,math
import numpy as np
import armenia,kazakhstan as kz

MAT='bne_kz_south'
ZONES=('Almaty','South')

@lru_cache(1)
def data():
    d=json.loads(gzip.decompress((Path(__file__).parent/'data/kz_south.bin').read_bytes()))
    markets=[np.asarray(p) for p in d['markets']]
    d['bounds']=np.array([[*p.min(0),*p.max(0)] for p in markets])
    d['markets']=markets
    d['entries']=np.asarray(d['entries'])
    d['plots']=[(fid,name,np.asarray(r),np.min(r,0),np.max(r,0)) for fid,name,r in d['orchards']]
    return d

def market(y,x):
    import rusigns
    d=data();a,b,c,e=d['bounds'].T
    return any(rusigns.in_ring(np.array([x,y]),d['markets'][i])
               for i in np.flatnonzero((a<=x)&(b<=y)&(c>=x)&(e>=y)))

def entries(frame,box,roads,free,ground):
    from geroadart import Job
    import exitsigns,furniture
    pts=data()['entries']
    y,x,_=frame.enu_to_geodetic((box[0]+box[2])/2,(box[1]+box[3])/2,0.)
    seen=[]
    main=[r for r in roads if r[1].cls in ('primary','secondary','tertiary','trunk')]
    if not main:return
    for lat,lon,Y,X in pts[(abs(pts[:,0]-y)<.007)&(abs(pts[:,1]-x)<.011)]:
        p=np.array(frame.geodetic_to_enu(lat,lon,0.)[:2])
        v=np.array(frame.geodetic_to_enu(Y,X,0.)[:2])-p
        u=v/np.linalg.norm(v)
        c=p-u*1.45
        if not furniture._owns(box,*c) or any(np.linalg.norm(c-t)<6 for t in seen):continue
        hit=exitsigns._nearest(p,main)
        if not hit or hit[0]>hit[2].width/2+24:continue
        samples=np.array([c-1.9*u,c,c+1.9*u])
        if not all(free(t,1.88) for t in samples):continue
        z=np.asarray(ground(samples))
        if np.isfinite(z).all() and np.ptp(z)<.5:
            seen.append(c)
            yield Job('az_entry',c,u,float(z.mean()),4.4)

def approaches(items,origin):
    points=[]
    for s,_,_ in items or ():
        if s.ps_yard:
            c,u,w,off=s.ps_yard[:4]
            points.append([*(origin+c+u*off),2.25])
            continue
        if isinstance(s.door,tuple) and len(s.door)==2:
            j,d=s.door
        elif s.front is not None and (s.kz_zone in ZONES or s.kz_local):
            j,d=s.front,None
        else:continue
        if j not in range(len(s.ring)):continue
        p=s.ring[j];v=s.ring[(j+1)%len(s.ring)]-p
        if np.linalg.norm(v)<1:continue
        if d is None:
            if s.kz_local:
                bays=max(1,min(40,round(np.linalg.norm(v)/(4.8 if s.kz_local in BAZAARS else 3.6))))
                indices=[i for i in range(bays) if i==bays//2 or (s.kz_local in BAZAARS and i%3==1)]
            else:
                home=s.floors<=2 and kz.choose(s,0,0) in kz.HOUSES
                pitch=(2.8 if home else 3.35)+.13*(armenia.seed(s)//13%5-2)
                bays=max(1,round(np.linalg.norm(v)/pitch))
                indices=[bays//2] if home or bays<10 else range(2,bays,6)
            for i in indices:points.append([*(origin+p+v*((i+.5)/bays)),.88])
        else:points.append([*(origin+p+v*(d/np.linalg.norm(v))),.88])
    return np.asarray(points).reshape(-1,3)

def plan(frame,box,roads,walks,props,park,drives,obstacles,rings,walls,rails,bands,ground,items):
    import azflora,azland
    y,x,_=frame.enu_to_geodetic((box[0]+box[2])/2,(box[1]+box[3])/2,0.)
    zone=kz.zone(y,x)
    if zone not in ZONES:return [],[]
    corners=np.array([[a,b] for a in (box[0],box[2]) for b in (box[1],box[3])])
    lat,lon,_=frame.enu_to_geodetic(*corners.T,0.)
    if not all(kz.zone(a,b) in ZONES for a,b in zip(lat,lon)):return [],[]
    jobs,trees,free=avenues(frame,box,roads,walks,props,park,drives,obstacles,rings,walls,rails,bands,ground,
                            approaches(items,np.asarray(box[:2])),zone=='Almaty',entries)
    if 43.02<y<43.47 and 76.45<x<77.47:
        plots=azland.Crops((lon.min(),lat.min(),lon.max(),lat.max()),data()['plots'])
        if len(plots):
            jobs.extend(azflora.fields(frame,box,roads,(),free,ground,plots))
    return jobs,trees

def avenues(frame,box,roads,walks,props,park,drives,obstacles,rings,walls,rails,bands,ground,
            doors,urban,entrances=None,channel_rate=None):
    import azinfra,fast,furniture,sidewalks,euguardrails
    from geroadart import Job
    from rudetail import roll
    objects=list(props)+[('park',*p[:2]) for p in park or ()]
    free=azinfra.clearance(roads,rings,objects,drives+obstacles,bands)
    jobs=list(entrances(frame,box,roads,free,ground)) if entrances else []
    blocked=obstacles+[dict(n=[j.c-2*j.u,j.c+2*j.u],w=4.) for j in jobs]
    clear=azinfra.clearance(roads,rings,objects,blocked,bands)
    drive=fast.Others([(i,float(row.get('w') or 4)/2,row['n']) for i,row in enumerate(drives) if len(row.get('n',()))>1])
    rock=fast.Others([(i,.4,w['base']) for i,w in enumerate(walls) if len(w.get('base',()))>=2])
    barriers=euguardrails._rail_segments(rails)
    trees=[]
    native=[p[1:3] for p in props if p[0]==furniture.G_STREET_TREE]
    # Keep existing avenue positions, including any registered wire clearances.
    if urban:
        for i,p in enumerate(props):
            if p[0]==furniture.G_STREET_TREE and len(p)>=8 and 6<=p[6]<10:
                props[i]=[*p[:6],min(12.,p[6]+2.7),*p[7:]]
    ids={fid for fid,sp,_,_ in roads if not sp.link and sp.kind=='paved' and sp.cls in
         ('primary','secondary','tertiary','residential','unclassified','living_street')}
    for walk in walks or ():
        fid=walk.get('fid')
        if fid not in ids or walk.get('median') or walk.get('w',0)<1.18 or len(walk.get('pts',()))<2:continue
        side=walk['side'];seed=roll((fid,side),'aryk')
        line,out=sidewalks.run_geometry(walk['pts'],side,walk['w'],walk.get('end_n'))
        line[:,:2]+=out*(walk['w']+.41)
        L=furniture._arclen(line)[-1]
        if L<12:continue
        # Project house gates and pedestrian doors onto the street-facing side only.
        cuts=list(walk.get('drives') or ())
        foot=list(walk.get('ramps') or ())
        if len(doors):
            xy=line[:,:2];delta=np.diff(xy,axis=0)
            arc=furniture._arclen(line)
            nearby=((doors[:,:2]>=xy.min(0)-19)&(doors[:,:2]<=xy.max(0)+19)).all(1)
            for a,b,r in doors[nearby]:
                p=np.array([a,b])
                t=np.clip(((p-xy[:-1])*delta).sum(1)/np.maximum(.001,(delta**2).sum(1)),0,1)
                v=p-xy[:-1]-delta*t[:,None];j=np.argmin((v*v).sum(1))
                if v[j]@out[j]<-.45 or np.linalg.norm(v[j])>18:continue
                if (j==0 and t[j]==0) or (j==len(delta)-1 and t[j]==1):continue
                d=arc[j]+t[j]*(arc[j+1]-arc[j])
                (cuts if r>1 else foot).append((d-r,d+r))
        stations={2.,L-2}
        for l,r in cuts+foot:
            for t in (l,r):
                if 2.35<t<L-2.35 and all(abs(t-s)>.32 for s in stations):stations.add(float(t))
        parts=sorted(stations)
        dist=np.array([t for l,r in zip(parts,parts[1:]) for t in np.linspace(l,r,math.ceil((r-l)/3.8)+1)[:-1]]+[L-2])
        path=furniture._at(line,dist)[0][:,:2]
        mid=(path[:-1]+path[1:])*.5
        widths=np.linalg.norm(np.diff(path,axis=0),axis=1)
        axes=np.diff(path,axis=0)*side/np.maximum(.001,widths[:,None])
        normal=np.column_stack((-axes[:,1],axes[:,0]))
        bed=mid+1.76*normal
        zz=np.asarray(ground(np.vstack((path,mid,bed,bed+normal*2.6))))
        z=zz[:len(path)];levels=zz[len(path):].reshape(3,-1)
        for i,(p,q,c,w,u,t) in enumerate(zip(path,path[1:],mid,widths,axes,bed)):
            if len(jobs)>=275:break
            if w<.28 or w<dist[i+1]-dist[i]-.04 or not furniture._owns(box,*c):continue
            if not np.isfinite([z[i],z[i+1],*levels[:,i]]).all():continue
            dz=(z[i+1]-z[i])*side
            if abs(dz)>.15*w or abs((z[i]+z[i+1])/2-levels[0,i])>.095:continue
            if euguardrails._near_barrier(c,barriers,1.) or not all(clear(v,.36) for v in (p,c,q)):continue
            at=(dist[i]+dist[i+1])*.5
            car=any(l<=at<=r for l,r in cuts) or not drive.clear(c,None,.2)
            pedestrian=any(l<=at<=r for l,r in foot)
            if seed<(channel_rate if channel_rate is not None else (94 if urban else 54)):
                kind='kz_slab' if car else 'kz_grate' if pedestrian else 'kz_aryk'
                jobs.append(Job(kind,c,u,(z[i]+z[i+1])*.5,w,dz,.155,seed))
            if car or pedestrian or w<1.5 or not furniture._owns(box,*t):continue
            if any(l-1.85<at<r+1.85 for l,r in cuts+foot):continue
            if not free(t,1.16) or not drive.clear(t,None,1.6):continue
            rise=levels[2,i]-levels[1,i]
            if rise>.86 and rock.clear(t,None,1.5) and all(free(t+u*b,.64) for b in (-w/2,w/2)):
                jobs.append(Job('wall',t,u,levels[1,i],w,dz,min(3.1,rise)))
            elif abs(rise)<.86 and abs(levels[1,i]-levels[0,i])<.49 and len(trees)<65:
                if any(np.linalg.norm(t-v)<(7.4 if urban else 11.) for v in native):continue
                k=roll((fid,side,i),'elm')
                trees.append([furniture.G_STREET_TREE,*map(float,t),float(levels[1,i])-.055,k*3.6,1.,9.6+k*.055,k*.01])
                native.append(t)
    return jobs,trees,free

def aryk(a,j,solid):
    if solid:return
    a.wall(j.c,j.u)
    L=j.width/2
    def box(x,X,y,Y,z,Z,col,tile=7):a.box(x,X,y,Y,z,Z,tile,col,True)
    if j.kind!='kz_aryk':
        box(-L,L,-.43,.43,-.13,.148,1 if j.kind=='kz_slab' else 13)
        if not a.lite and j.kind=='kz_grate':
            for x in np.arange(-L+.04,L-.01,.116):box(x-.03,x+.03,-.4,.4,.147,.163,5)
            for side in (-1,1):box(-L,L,side*.39-.03,side*.39+.03,.148,.18,1)
        return
    box(-L,L,-.34,.34,-.18,.018,2)
    wet=j.seed%5!=0
    box(-L,L,-.244,.244,.018,.064 if wet else .027,28 if wet else 27)
    for side in (-1,1):
        m=side*.291
        box(-L,L,m-.05,m+.05,.018,.163,1,4)
        if not a.lite:box(-L,L,m-.06,m+.06,.163,.18,0,1)

class Kit(kz.Kit):
    material=MAT

PUBLIC=('fins','relief','pavilion')
SHOPS=('bakery','grocery','pharmacy','canteen')
BAZAARS=('arcade','canopy')
def assign(s,at,y,x,area):
    if s.min_h or s.steeple or s.deck or s.fr_house or at.get('_holes') or at.get('portal'):return
    if s.roof not in ('gabled','flat','hipped','skillion') or len(s.ring)>52:return
    n=s.floors or 0
    if not 1<=n<=12:return
    cls=s.cls;sub=at.get('subtype')
    if sub in ('industrial','religious','agricultural','residential'):return
    k=armenia.seed(s)
    if cls in ('government','civic','public','townhall','library','university','college','museum',
               'theatre','cinema','school','community_centre','arts_centre','administrative') and 180<area<21000:
        s.kz_local=PUBLIC[k//17%3]
    elif n<=3 and 68<area<32000 and (cls in ('marketplace','market','bazaar') or
         (cls in ('retail','commercial','shop','mall','building','yes','warehouse',None,'') and market(y,x))):
        s.kz_local=BAZAARS[k//23%2]
    elif n<=2 and 30<area<630 and cls in ('shop','retail','bakery','pharmacy','cafe','convenience','supermarket','restaurant'):
        s.kz_local={'bakery':'bakery','pharmacy':'pharmacy','restaurant':'canteen','cafe':'canteen'}.get(cls,SHOPS[k//47%4])

def active(s,lo,hi):
    return bool(s.kz_local and not (s.holes or s.portal or s.min_h) and hi-lo<2.8)

def draw(m,s,r,z0,top,lite,mats):
    a=Kit(lite)
    k=armenia.seed(s);kind=s.kz_local
    colors=kz.palette('lime',k)
    colors[5]=('26686a','456792','a44c3e','517366')[k//113%4]
    base=top-s.height
    h=s.height/s.floors
    edges=np.roll(r,-1,axis=0)-r
    lengths=np.linalg.norm(edges,axis=1)
    front=s.front if s.front in range(len(r)) and lengths[s.front]>4 else int(lengths.argmax())
    bazaar=kind in BAZAARS
    shop=kind in SHOPS
    for j,L in enumerate(lengths):
        if L<.05:continue
        a.wall(r[j],edges[j]/L)
        main=j==front
        bays=max(1,min(40,round(L/(4.8 if bazaar else 3.6))))
        w=L/bays
        a.panel(0,L,0,z0,base+.16,7,7)
        a.panel(0,L,0,base+.16,top,7,0)
        a.box(0,L,.002,.32,top-.23,top+.03,7,5 if shop or bazaar else 2)
        if kind in PUBLIC:
            a.box(0,L,.02,.28,base+h-.18,base+h,7,7)
            if kind=='pavilion' and main:
                a.box(0,L,.02,1.26,top-.44,top-.14,7,2,True)
        for i in range(bays):
            if w<1.45:continue
            x=i*w;X=x+w;c=x+w*.5
            door=main and (i==bays//2 or (bazaar and i%3==1))
            if bazaar and main and s.roof=='flat' and len(r)==4 and min(lengths)>5:
                # A scalloped parapet on the arcade, pitched clerestories on the hall.
                span=1.8 if kind=='arcade' else 3.1
                a.box(x,X,-1.12,.54,top-.08,top+.86,7,5,True)
                if kind=='arcade':
                    for i0 in range(6):
                        def point(t,depth,rise):
                            return a.pt(c-w*.5*math.cos(t),depth,top+.81+rise*math.sin(t))
                        l=i0*math.pi/6;rgt=(i0+1)*math.pi/6
                        a.q([point(l,.58,.92),point(rgt,.58,.92),point(rgt,-span,.92),point(l,-span,.92)],7,5)
                        for depth,back in ((.59,False),(-span,True)):
                            face=[point(l,depth,.92),point(rgt,depth,.92),
                                  a.pt(c-w*.5*math.cos(rgt),depth,top+.76),a.pt(c-w*.5*math.cos(l),depth,top+.76)]
                            a.q(face if back else face[::-1],7,5)
                        a.q([point(l,.61,.92),point(l,.61,.68),point(rgt,.61,.68),point(rgt,.61,.92)],7,9)
                    a.box(x+.24,X-.24,-.67,.39,top+.84,top+1.23,7,5,True)
                else:
                    for l,rgt,z,Z in [(x,c,.85,1.91),(c,X,1.91,.85)]:
                        a.q([a.pt(l,.56,top+z),a.pt(rgt,.56,top+Z),a.pt(rgt,-span,top+Z),a.pt(l,-span,top+z)],7,5)
                        a.q([a.pt(l,.57,top+.81),a.pt(rgt,.57,top+.81),a.pt(rgt,.57,top+Z),a.pt(l,.57,top+z)],15,4)
            if bazaar and (main or L>lengths.max()*.57):
                depth=1.17
                line=base+min(3.12,h*.93)
                a.box(x,X,.02,depth,line-.19,line,7,5,True)
                a.box(x,x+.18,depth-.18,depth,z0,line,7,2,True)
                if i==bays-1:a.box(X-.18,X,depth-.18,depth,z0,line,7,2,True)
                if kind=='arcade':
                    ts=np.linspace(-math.pi/2,math.pi/2,5 if lite else 11)
                    arc=[a.pt(c+(w*.5-.18)*math.sin(t),depth+.014,line-.94+.68*math.cos(t)) for t in ts]
                    for p,q in zip(arc,arc[1:]):
                        a.q([p,q,(*q[:2],line-.18),(*p[:2],line-.18)],15,4)
                else:
                    a.q([a.pt(x,depth,line-.31),a.pt(X,depth,line-.31),
                         a.pt(X,.02,line+.19),a.pt(x,.02,line+.19)],7,5 if i%2 else 2)
                    a.panel(x,X,depth+.014,line-.56,line-.31,15,4)
                if not lite and not door:
                    for row in range(2):
                        a.box(x+.27,X-.26,.12,.74,base+.24+row*.35,base+.55+row*.35,7,6)
                        for col in range(5):
                            xx=x+.28+(w-.56)*col/5
                            a.box(xx,xx+(w-.56)*.18,.2,.68,base+.55+row*.35,base+.69+row*.35,7,(5,9,10)[(i+row+col)%3])
            for f in range(s.floors):
                lo=base+f*h;hi=lo+h
                if not f and (bazaar or shop):
                    a.panel(x+.16,X-.16,.04,lo+.14,hi-.89,10 if door else 8,4)
                    if main:
                        tile=(0 if i==bays//2 else (1,2,12)[i%3]) if bazaar else (2,3,13,12)[SHOPS.index(kind)]
                        if shop:
                            a.box(x,X,.02,.63,hi-.91,hi-.79,7,5)
                        if bazaar:
                            a.box(x,X,.04,depth+.03,line-.08,line+.66,7,5,True)
                            a.panel(x+.06,X-.06,depth+.054,line-.06,line+.63,tile,4)
                        elif i==bays//2:a.panel(x+.09,X-.09,.08,hi-.75,hi-.24,tile,4)
                    continue
                band=kind=='relief' and (i%4==0 or L<9)
                if band and not door:a.panel(x+.04,X-.04,.06,lo+.05,hi-.24,11,4)
                else:
                    a.panel(x+.22,X-.22,.043,lo+(.03 if not f else .5),hi-.41,
                            10 if not f and door else 8 if kind in PUBLIC else 4,4 if door else 8)
                if f and kind=='pavilion':a.panel(x,X,.09,lo-.16,lo+.44,5,4)
            if kind in PUBLIC and (main or L>=12):
                depth=.72 if kind=='fins' else .37
                for p in ([x,c] if kind=='fins' else [x]):
                    a.box(p,p+.16,.015,depth,z0,top-.18,7,2,True)
                if main and door:a.box(x-.14,X+.14,.02,1.37,base+h-.43,base+h-.18,7,2,True)
    a.flush(m,mats,colors)
