"""Karakum terrain, mapped desert corridors and Darvaza."""
from functools import lru_cache
from pathlib import Path
import gzip,json,math
import numpy as np
import kgland,turkmenistan as tm

PIT=(40.252536,58.439604)
RADIUS=35.5

def delta(y,x):return (x-PIT[1])*85100,(y-PIT[0])*111100

def belt(y,x):
    # Stay out of the Kopet Dag, Caspian towns and the Amu Darya and Murgab oases.
    return (x>53.1)&(y>38.62+.24*np.maximum(58-x,0))&(y<41.65-.38*np.maximum(x-58.3,0))&(x<63.3)&(
           (y>39.57)|(x<60.55))&~((x<55.6)&(y<39.58))

def mask(y,x):
    ok=belt(y,x)
    return ok & kgland.inside(y,x,'TM') if ok.any() else ok

@lru_cache(1)
def index():
    cells={}
    for row in json.loads(gzip.decompress((Path(__file__).parent/'data/karakum.bin').read_bytes()))['sites']:
        cells.setdefault((int(row[1]*50),int(row[2]*50)),[]).append(row)
    return cells

def nearby(y,x,margin=.01):
    for i in range(int((y.min()-margin)*50),int((y.max()+margin)*50)+1):
        for j in range(int((x.min()-margin)*50),int((x.max()+margin)*50)+1):
            yield from index().get((i,j),())

def flats(y,x):
    f=np.zeros_like(y,bool)
    for k,a,b,i,h,w in nearby(y,x):
        if k=='pan':f|=(((y-a)*111100/h)**2+((x-b)*85200/w)**2)<1
    return f

def relief(y,x,z,grader=None):
    if not np.size(y):return z
    y,x=np.broadcast_arrays(y,x)
    if y.max()<38.6 or y.min()>41.7 or x.min()>63.35 or x.max()<53:return z
    e,n=delta(y,x)
    radius=np.hypot(e,n)
    off=np.zeros_like(radius,float)
    # A true terrain bowl under the same grading and collision path as ordinary ground.
    if radius.min()<45:
        r=radius/(RADIUS+1.1*np.sin(np.arctan2(n,e)*7))
        off+=-23*np.maximum(0,1-r**3)**1.18+1.1*np.exp(-((r-.99)/.087)**2)
    # Smooth lattice around roads. Never query or move the road solver's own pins.
    if grader is not None and callable(getattr(grader,'road_band',None)):
        core=(y>38.94)&(y<40.99)&(x>56.2)&(x<60.1)&(radius>190)
        if core.any() and np.ptp(y)<.06 and np.ptp(x)<.075:
            v=y*111100/24;u=x*85100/24
            I=int(v.min());J=int(u.min())
            a,b=np.meshgrid(np.arange(I,int(v.max())+2),np.arange(J,int(u.max())+2),indexing='ij')
            lat=a.ravel()*24/111100;lon=b.ravel()*24/85100
            import tmland
            ok=mask(lat,lon)&~flats(lat,lon)
            ok&=~tmland.has(tmland.flags(lat,lon),tmland.WET|tmland.CHANNEL|tmland.WORKS|tmland.FIELD|tmland.FRUIT)
            ok&=~np.asarray(grader.road_band(lat,lon,38.),bool).ravel()
            for kind,Y,X,*_ in nearby(lat,lon):
                if kind in ('village','herd','farm','camp','fuel','cafe'):
                    ok&=((lat-Y)*111100)**2+((lon-X)*85100)**2>260**2
            f=(b*1.04+a*.58+.87*np.sin(a*.48))
            waves=(.5+.5*np.cos(f))**2*(1.95+.95*np.sin(.22*a-.11*b))
            waves*=ok.reshape(a.shape)
            j=u.astype(int)-J;i=v.astype(int)-I
            du=u%1;dv=v%1
            fade=np.clip(np.minimum.reduce([y-38.94,40.99-y,x-56.2,60.1-x])*70,0,1)*np.clip((radius-190)/130,0,1)
            off+=fade*((waves[i,j]*(1-du)+waves[i,j+1]*du)*(1-dv)+(waves[i+1,j]*(1-du)+waves[i+1,j+1]*du)*dv)
    return z+off

def tint(rgb,frame,x0,y0,size):
    '''Tint dry pixels before roads are painted. Keep the source texture and luminance detail.'''
    if not (37.9<frame.lat0<42.6 and 52<frame.lon0<65):return rgb
    if rgb.ndim!=3 or rgb.shape[2]!=3:return rgb
    h,w=rgb.shape[:2]
    n=max(8,min(256,int(size/8)))
    u=(np.arange(n)+.5)*size/n
    la,lo=frame.enu_to_geodetic(*np.meshgrid(x0+u,y0+size-u),0.)[:2]
    region=mask(la.ravel(),lo.ravel()).reshape(la.shape)
    if not region.any():return rgb
    e,north=delta(la,lo)
    salt=flats(la,lo)
    # The fine country mask is hard clipped below. The colour changes slowly across the block.
    f=.51+.23*np.sin(.009*e+.003*north)+.21*np.cos(.019*north+.006*e)
    target=np.stack([225-14*f,201-50*f,148-60*f],axis=2)
    target[salt]=[229,222,202]
    from PIL import Image
    target=Image.fromarray(target.astype('uint8')).resize((w,h),Image.Resampling.BILINEAR)
    region=np.asarray(Image.fromarray(region).resize((w,h),Image.Resampling.NEAREST))
    out=rgb.copy()
    for j in range(0,h,256):
        end=min(h,j+256)
        r,g,b=rgb[j:end].astype(np.int16).transpose(2,0,1)
        ok=region[j:end]&(r>108)&(r>=g+4)&(g>b+3)&(r-b>17)
        if not ok.any():continue
        new=np.asarray(target.crop((0,j,w,end)))[ok].astype(np.uint16)
        out[j:end][ok]=(5*rgb[j:end][ok].astype(np.uint16)+3*new)//8
    return out

def paint(idx,keep):
    import surface as s
    y,x=keep['lat'],keep['lon']
    if not y.size or y.max()<38.6 or y.min()>41.7 or x.min()>63.35 or x.max()<53:return idx
    ids=np.flatnonzero(np.isin(idx,[s.SAND,s.GRASS,s.DUSTY,s.DRYGRASS,s.LOOSE,s.BUSH,s.ROCK]))
    ids=ids[mask(y.ravel()[ids],x.ravel()[ids])]
    if not len(ids):return idx
    y,x=y.ravel()[ids],x.ravel()[ids]
    e,n=delta(y,x)
    noise=np.sin(e*.005+n*.003)+np.sin(n*.013+.4*np.cos(e*.017))+.56*np.cos(e*.034-n*.025)
    salt=flats(y,x)
    out=idx.copy()
    out.flat[ids]=np.select([e*e+n*n<36**2,salt,noise>2.12,noise>1.68,noise< -1.24],
                          [s.ROCK,s.DUSTY,s.ROCK,s.LOOSE,s.DUSTY],default=s.SAND)
    return out

def sparse(lon,lat,cls,free,pb,pr):
    i=np.flatnonzero(free&np.isin(cls,[30,60])&belt(lat,lon))
    if not len(i):return
    i=i[mask(lat[i],lon[i])]
    pb[i]=.006
    pr[i]=.004
    e,n=delta(lat[i],lon[i])
    clear=i[(e*e+n*n<64**2)|flats(lat[i],lon[i])]
    pb[clear]=pr[clear]=0

def shoulders(frame,chunks,lines):
    import kzhighways as kh,exitsigns as ex,roads
    main=kh.rural(lines,kh.MAIN+('tertiary',))
    if not main:return
    for ch in chunks:
        if ch.get('layer')!='edge' or ch.get('m') not in (roads.EDGE_DECAL['m'],roads.GRASS_EDGE_DECAL['m'],'bne_edge_gravel','bne_dirt_gravel'):continue
        p=np.asarray(ch.get('n',()))
        if len(p)<2:continue
        y,x=frame.enu_to_geodetic(*p[:,:2].T,0.)[:2]
        if not mask(y,x).all():continue
        hit=ex._nearest(p[len(p)//2,:2],main)
        if hit and hit[0]>hit[2].width*.5+.2:ch.update(m='bne_uz_sand',tl=17.,w=2.1)

def crater(frame,box,ground):
    import furniture
    from geroadart import Job
    c=np.array(frame.geodetic_to_enu(*PIT,0.)[:2])
    if not (box[0]-45<c[0]<box[2]+45 and box[1]-45<c[1]<box[3]+45):return []
    out=[]
    # The dark inner surface follows the actual sampled terrain. No second collision surface.
    if furniture._owns(box,*c):
        angles=np.arange(96)*math.tau/96
        radii=np.r_[.2,np.arange(2.,20.,2.),np.arange(20.,36.)]
        rad=radii[:,None]*(1+1.1*np.sin(angles*7)/RADIUS)
        xy=c+rad[:,:,None]*np.column_stack([np.cos(angles),np.sin(angles)])
        h=np.asarray(ground(xy.reshape(-1,2))).reshape(rad.shape)
        if np.isfinite(h).all() and np.median(h[-1])-np.median(h[0])>8:
            grid=np.dstack([xy,h+.155])
            out.append(Job('crust',c,np.array([1.,0.]),0.,71.,height=grid))
    rng=np.random.default_rng(1971)
    for kind,count in [('rim',82),('coal',96),('vent',19)]:
        t=np.arange(count)*math.tau/count
        r=(RADIUS+1.1*np.sin(7*t)+rng.uniform(-.48,1.2,count) if kind=='rim'
            else rng.uniform(3,28,count) if kind=='coal' else 4+17*(np.arange(count)*7%19)/19)
        p=c+r[:,None]*np.column_stack([np.cos(t),np.sin(t)])
        use=[i for i,q in enumerate(p) if furniture._owns(box,*q)]
        if not use:continue
        for i,z in zip(use,ground(p[use])):
            if not math.isfinite(z):continue
            w=(2.9+.73*math.sin(13*i)) if kind=='rim' else (1.2+.4*math.cos(i))
            out.append(Job(kind,p[i],np.array([-math.sin(t[i]),math.cos(t[i])]),float(z),w,seed=i))
    return out

def plan(frame,box,lines,props,park,obstacles,rings,bands,ground,sea,fuel=()):
    import azinfra,exitsigns as ex,furniture as ft,kzhighways as kh,karart as art
    from geroadart import Job
    x,y,X,Y=box
    a,b=frame.enu_to_geodetic(np.array([x,x,X,X]),np.array([y,Y,y,Y]),0.)[:2]
    if not belt(a,b).any() and not any(r[0] in ('ledge','farm','herd') for r in nearby(a,b,.002)):return []
    out=crater(frame,box,ground)
    # Group height probes into one ground query, including long access-track runs.
    pending=[]
    free=azinfra.clearance(lines,rings,list(props)+[('park',*p[:2]) for p in park or ()],obstacles,bands)
    main=kh.rural(lines,kh.MAIN+('tertiary','unclassified'))
    def add(k,c,u,i,w=0,check=True):
        if not ft._owns(box,*c):return False
        W,D,H=art.SIZE[k]
        w=w or W
        r=math.hypot(w,D)*.5
        normal=np.array([u[1],-u[0]])
        pts=np.array([c+u*w*j+normal*D*f for j in (-.5,0,.5) for f in (-.5,0,.5)])
        la,lo=frame.enu_to_geodetic(*pts.T,0.)[:2]
        if not tm.inside(la,lo) or not kh.dry(frame,pts,sea):return False
        if check:
            if not all(free(p,.47) for p in pts):return False
            if k not in ('wind','barrier','stock','ledge') and not free(c,r+.3):return False
            if any(np.linalg.norm(q-c)<(width+w)*.44 for kind,q,axis,seed,width,checkpts in pending if kind!='track'):return False
        pending.append((k,c,u,i,w,pts))
        return True
    rows=[row for row in nearby(a,b,.002) if row[0] not in ('pan','pipe') and a.min()-.0016<row[1]<a.max()+.0016 and b.min()-.002<row[2]<b.max()+.002]
    if rows:
        xy=np.column_stack(frame.geodetic_to_enu(*np.array([r[1:3] for r in rows]).T,0.)[:2])
        for row,c in zip(rows,xy):
            k,lat,lon,i,t,w=row
            if k=='farm':
                import tmindustry
                if tmindustry.use(lat,lon)=='farm':continue
            if k not in ('track','camp','ledge'):
                if len(rings)>32:continue
                if not belt(lat,lon) and (k not in ('farm','herd') or len(rings)>9):continue
            if k in ('track','ledge'):
                if k=='track' and (ex._nearest(c,lines) or (100,))[0]<4:continue
                if k=='track' and np.hypot(*delta(lat,lon))<43:continue
                add(k,c,np.array([math.cos(t),math.sin(t)]),i,w)
            elif k in ('village','farm','herd','camp'):
                u=np.array([math.cos(i),math.sin(i)]);v=np.array([u[1],-u[0]])
                if k=='village' and i%4:continue
                for j in range(4 if k=='camp' else 2):
                    add('yurt' if k=='camp' or (j==0 and k=='herd') else 'home',c+u*(j%2*10-5)+v*(j//2*11),u,i+j)
                if k!='camp':
                    add('stock',c+v*8,u,i)
                    for j in range(2+i%3):
                        add('camel',c+v*(17+3*math.sin(j*5))+u*(j*4-6),u,i+j)
            elif main:
                hit=ex._nearest(c,main)
                if not hit or hit[0]>100:continue
                dist,fid,sp,line,_,_,base,u=hit
                normal=kh.right(u)
                if (c-base)@normal<0:u=-u;normal=-normal
                if k=='fuel' and i%3:
                    add('truck',base+normal*(sp.width/2+15)+u*28,-u,i)
                if k=='fuel' and any(np.linalg.norm(c-np.asarray(r['pos'][:2]))<85 for site in fuel or () for r in site.get('props',()) if 'pos' in r):continue
                if k=='marker':
                    for side in (-1,1):add(k,base+normal*side*(sp.width/2+1.45),u*side,i+int(base[0]))
                else:
                    W,D,H=art.SIZE[k]
                    side=sp.width/2+({'wind':13,'stock':17,'warning':2.7,'barrier':1.6}.get('warning' if k=='camel' else k,math.hypot(W,D)*.5+3))
                    add('warning' if k=='camel' else k,base+side*normal,normal if k=='camel' else -u,i)
                    if k=='camel':
                        for j in range(3):add('camel',base+(23+4*math.cos(j))*normal+u*(23+j*5),u,i+j)
    # Few widely separated shrubs. Keep the immediate vicinity of the crater bare.
    for iy in range(int(a.min()*1100)-1,int(a.max()*1100)+2):
        for ix in range(int(b.min()*850)-1,int(b.max()*850)+2):
            rng=np.random.default_rng((iy*100003+ix)%2**32)
            k=int(rng.integers(0,100))
            if k>14:continue
            la,lo=(iy+rng.random())/1100,(ix+rng.random())/850
            if not belt(la,lo) or np.hypot(*delta(la,lo))<85:continue
            c=np.array(frame.geodetic_to_enu(la,lo,0.)[:2])
            if not ft._owns(box,*c) or flats(np.array([la]),np.array([lo]))[0]:continue
            import tmland
            if tmland.has(tmland.flags(la,lo),tmland.NO_PLANT|tmland.WET|tmland.FIELD|tmland.FRUIT):continue
            add('saxaul' if k<3 else 'scrub',c,np.array([math.sin(k),math.cos(k)]),iy+ix)
    if pending:
        heights=np.asarray(ground(np.concatenate([p[-1] for p in pending]))).reshape(-1,9)
        for (k,c,u,i,w,_),z in zip(pending,heights):
            if not np.isfinite(z).all() or np.ptp(z)>(3.3 if k=='ledge' else 1.4 if k in ('track','wind','stock') else .84):continue
            rise=float(z[7]-z[1]) if k in ('wind','stock','track','barrier','ledge') else 0.
            out.append(Job(k,c,u,float(z[4] if rise or w<4 else z.max()),w,rise,seed=i))
    return out

def apply(bld,frame,box,lines,props,park,obstacles,rings,bands,ground,sea,fuel,wires,placed=None):
    import geroads,karart
    jobs=plan(frame,box,lines,props,park,obstacles,rings,bands,ground,sea,fuel)
    # Keep multi-material vents in the first batch even on tiles with few free shape slots.
    fire=[j for j in jobs if j.kind in ('vent','coal','crust')]
    if fire:bld=geroads.attach(bld,fire,box,karart)
    jobs=[j for j in jobs if j.kind not in ('vent','coal','crust')]
    for i in range(0,len(jobs),32):
        part=jobs[i:i+32]
        new=geroads.attach(bld,part,box,karart)
        if new is not bld and placed is not None:placed.extend(part)
        bld=new
    return bld
