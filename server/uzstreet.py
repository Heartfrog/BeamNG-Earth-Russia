"""Place Uzbek street furniture after the highway and town layers."""
import gzip,json,sys,zlib,math
from pathlib import Path
from functools import lru_cache
import numpy as np
import kgstreet as common,uzbekistan as uz,uzstreetart as art
from kgstreet import kh
from uzguides import interior
zone=uz.zone
ORDER=('bare','stop','fuel','play','market','textile','tea','plov','somsa','osh','fruit','melon','bakery','kiosk','ad','shop')
signs=dict(fruit=(15,),melon=(27,),tea=(12,),kiosk=(8,),bakery=(17,),textile=(38,),plov=(36,),somsa=(35,),osh=(37,))
forecourt_gap=98

@lru_cache(1)
def cells():
    return json.loads(gzip.decompress((Path(__file__).parent/'data/uz_street.bin').read_bytes()))['cells']

def inside(frame,xy):
    return uz.inside(*frame.enu_to_geodetic(*xy.T,0.)[:2])

def nearby(frame,box):
    return [('melon' if tag=='fruit' and k%4==0 else tag,p,k)
            for tag,p,k in common.query(frame,box,cells(),ORDER)]

def station_seed(frame,c,seed):
    x,y=c
    matches=[(float(np.linalg.norm(p-c)),k) for tag,p,k in
             common.query(frame,(x-55,y-55,x+55,y+55),cells(),ORDER) if tag=='fuel']
    if matches and min(matches)[0]<55:return min(matches)[1]
    return seed-seed%3+seed%2

def shelter(region,k):
    rate={'Tashkent':65,'Samarkand':41,'Fergana':33,'Bukhara':32}.get(region,18)
    if k%100<rate:return 'glass'
    return 'wing' if k%2 else 'mosaic'

def mural(region,k):
    if k%5<2:return {'Fergana':10,'Bukhara':11,'Samarkand':11,'Foothills':1}.get(region,2)
    return art.MURALS[k//7%4]

def advert(region,k):
    local={'Tashkent':22,'Fergana':26,'Foothills':20,'Khorezm':27,'South':27,'Samarkand':25}
    if k%15==0:return 40
    return local[region] if region in local and k%4==0 else 20+k//11%12

def produce(region,k):
    return ('fruit','melon','textile','fruit','melon' if region in ('South','Khorezm') else 'textile')[k%5]

def market(place,kind,k,p,edge,u,v,region):
    # Mapped marketplace centres often fall under a roof. Search only the strip
    # between the site and its own frontage, with the normal obstacle checks.
    depth=float((edge-p)@v)
    if depth<2.5:return False
    if depth>=7 and k%3:
        for off in (depth,8.,12.):
            if off<=depth and place('bazaar',edge-v*off,u,k):return True
    for off in (depth,4.3,7.,10.):
        if off>depth+.5:continue
        for dx in (0.,6.7,-6.7,12.,-12.):
            q=edge-v*off+u*dx
            if not place(kind,q,u,k):continue
            for n,d in enumerate((-1,1)):
                if abs(dx+d*7.35)>14.7:continue
                other=produce(region,k+1+n)
                if place(other,q+d*u*7.35,u,k+1+n):break
            return True
    return False

def residential(items,box,region,court,jobs):
    origin=np.array(box[:2])
    for s,lo,hi in items:
        if len(jobs)>=24:break
        if not getattr(s,'uz_zone',None) or (s.floors or 0)<3:continue
        if not (s.uz_residential or s.cls in ('apartments','residential')):continue
        k=int(s.seed*1000000007)
        if k%100>=68:continue
        ring=np.asarray(s.ring)[:,:2]+origin
        for a,b in zip(ring,np.roll(ring,-1,axis=0)):
            length=np.linalg.norm(b-a)
            if length<14:continue
            u=(b-a)/length;mid=(a+b)*.5
            if (ring.mean(0)-mid)@kh.right(u)<0:u=-u
            if any(court(mid-kh.right(u)*d,u,k,'play' if k//100%2 else 'court') for d in (9.,14.)):break

def streetscape(frame,box,region,lines,ground,sea,room,jobs,props,walks):
    import furniture
    # Only wrap existing avenue trees. Never scatter free-standing painted stumps.
    painted=0
    for row in props:
        if len(row)<8 or row[0] not in (furniture.G_STREET_TREE,'poplar') or row[6]<6:continue
        p=np.asarray(row[1:3],float)
        if not furniture._owns(box,*p) or not np.isfinite(row[3]) or not inside(frame,p[None,:]):continue
        k=int(abs(row[4])*31)
        if k%5==0:continue
        width=min(.44,max(.24,.027*row[6]))
        jobs.append(art.Job('whitewash',p,np.array([1.,0.]),float(row[3]),width,seed=k))
        painted+=1
        if painted>=32:break
    # Limit fence runs to streets with pavements. Sample along each panel so a
    # driveway or crossing can interrupt a run even between consecutive posts.
    eligible={fid for fid,sp,line,_ in lines if sp.urban and sp.kind=='paved'
              and sp.cls in ('primary','secondary','tertiary') and not sp.link
              and not getattr(sp,'bridge',False) and not getattr(sp,'tunnel',False)}
    x,y,X,Y=box
    runs=[];tested=0
    for walk in walks or ():
        fid=walk.get('fid');side=walk.get('side');width=walk.get('w',0)
        if fid not in eligible or side not in (1,-1) or walk.get('median') or width<1.15:continue
        seed=zlib.crc32(('uz-rail/'+str((fid,side))).encode())
        if seed%100>=(57 if region=='Tashkent' else 36):continue
        line=np.asarray(walk['pts'],float)
        for idx,(a,b) in enumerate(zip(line[:-1,:2],line[1:,:2])):
            length=np.linalg.norm(b-a)
            if length<10:continue
            u=(b-a)/length
            v=-kh.right(u)*side
            # Preserve breaks at the ends of actual sidewalk runs, even if
            # the parent road carries the same id through the junction.
            if idx==0:
                a=a+u*2.
                length-=2.
            if idx==len(line)-2:length-=2.
            if length<7.:continue
            n=math.ceil(length/5.6)
            step=length/n
            start=(np.array([(x+X)/2,(y+Y)/2])-a)@u
            radius=math.hypot(X-x,Y-y)/2+step+width/2+1
            for i in range(max(0,int((start-radius)/step)),min(n,math.ceil((start+radius)/step))):
                for offset in (-1,1):
                    c=a+v*(width/2+.82)*offset+u*(i+.5)*step
                    if not furniture._owns(box,*c):continue
                    if tested>=100:return
                    tested+=1
                    if any(np.linalg.norm(c-q)<(w+step)*.5-.03 for q,w in runs):continue
                    pts=c+np.linspace(-step/2,step/2,9)[:,None]*u
                    if not all(room(q,.45) for q in pts):continue
                    if not inside(frame,pts) or not kh.dry(frame,pts,sea):continue
                    z=np.asarray(ground(pts))
                    if not np.isfinite(z).all() or abs(z[-1]-z[0])>.13*step or np.max(abs(z-np.linspace(z[0],z[-1],len(z))))>.09:continue
                    kind='bunting' if (i+seed)%5==0 else 'rail'
                    jobs.append(art.Job(kind,c,u,float((z[0]+z[-1])/2),step,float(z[-1]-z[0]),seed=seed))
                    runs.append((c,step))
                    if len(runs)>=24:return
                    break

def plan(*args,**kwargs):
    return common.plan(*args,profile=sys.modules[__name__],**kwargs)

def apply(*args,**kwargs):
    return common.apply(*args,profile=sys.modules[__name__],**kwargs)
