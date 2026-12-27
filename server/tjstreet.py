"""Place Tajik street furniture after the highway and town layers."""
import gzip,json,sys,zlib,math
from pathlib import Path
from functools import lru_cache
import numpy as np
import kgstreet as common,tajikistan as tj,tjstreetart as art
from kgstreet import kh
from tjguides import interior
zone=tj.zone
ORDER=('bare','stop','fuel','play','fountain','tea','market','fruit','dried','bakery','kiosk','ad','shop')
signs={'fruit':(15,),'melon':(27,),'dried':(19,),'tea':(12,),'kiosk':(8,),'bakery':(17,)}

@lru_cache(1)
def cells():
    return json.loads(gzip.decompress((Path(__file__).parent/'data/tj_street.bin').read_bytes()))['cells']

def inside(frame,xy):
    return tj.inside(*frame.enu_to_geodetic(*xy.T,0.)[:2])

def nearby(frame,box):
    return common.query(frame,box,cells(),ORDER)

def shelter(region,k):
    rate={'Dushanbe':64,'Sughd':38,'Hisor':24,'Khatlon':16}.get(region,8)
    if k%100<rate:return 'glass'
    return 'wing' if k%2 else 'mosaic'

def mural(region,k):
    if k%5<2:return {'Sughd':11,'Khatlon':10,'Dushanbe':2}.get(region,1)
    return art.MURALS[k//7%4]

def advert(region,k):
    local={'Dushanbe':22,'Sughd':26,'Khatlon':27,'Zeravshan':21,'West Pamir':20,'East Pamir':20}
    return local[region] if region in local and k%4==0 else 20+k//11%12

def produce(region,k):
    options={'Khatlon':'melon melon melon fruit dried','Sughd':'dried dried fruit melon',
             'Hisor':'melon fruit dried fruit','West Pamir':'dried fruit','East Pamir':'dried'}
    choices=options.get(region,'fruit dried melon').split()
    return choices[k%len(choices)]

def market(place,kind,k,p,edge,u,v,region):
    # Mapped marketplace centres often fall under a roof. Search only the strip
    # between the site and its own frontage, with the normal obstacle checks.
    depth=float((edge-p)@v)
    if depth<2.5:return False
    for off in (depth,4.3,7.,10.):
        if off>depth+.5:continue
        for dx in (0.,6.7,-6.7,12.,-12.):
            q=edge-v*off+u*dx
            if not place(kind,q,u,k):continue
            for n,d in enumerate((-1,1)):
                if abs(dx+d*6.8)>13.6:continue
                other=produce(region,k+1+n)
                if place(other,q+d*u*6.8,u,k+1+n):break
            return True
    return False

def residential(items,box,region,court,jobs):
    origin=np.array(box[:2])
    for s,lo,hi in items:
        if len(jobs)>=24:break
        if not getattr(s,'tj_zone',None) or (s.floors or 0)<3:continue
        if not (s.tj_residential or s.cls in ('apartments','residential')):continue
        k=int(s.seed*1000000007)
        if k%100>=58:continue
        ring=np.asarray(s.ring)[:,:2]+origin
        for a,b in zip(ring,np.roll(ring,-1,axis=0)):
            length=np.linalg.norm(b-a)
            if length<14:continue
            u=(b-a)/length;mid=(a+b)*.5
            if (ring.mean(0)-mid)@kh.right(u)<0:u=-u
            if any(court(mid-kh.right(u)*d,u,k,'play' if k//100%2 else 'court') for d in (9.,14.)):break

def channels(frame,box,region,lines,ground,sea,room,jobs):
    # Northern towns already use the Sughd channel layer. Keep the high Pamirs open.
    if region not in ('Dushanbe','Hisor','Khatlon','Rasht'):return
    import furniture
    x,y,X,Y=box
    runs=[];count=0
    for fid,sp,line,_ in lines:
        if len(line)<2 or sp.kind not in ("paved","gravel") or sp.cls not in ('residential','tertiary','unclassified','secondary') or sp.link:continue
        if getattr(sp,'bridge',False) or getattr(sp,'tunnel',False):continue
        seed=zlib.crc32(('tj-aryk/'+str(fid)).encode())
        if seed%100>=(56 if sp.urban else 23):continue
        for a,b in zip(line[:-1,:2],line[1:,:2]):
            length=np.linalg.norm(b-a)
            if length<11:continue
            u=(b-a)/length
            v=kh.right(u)*(1 if seed%2 else -1)
            # Fit along the kerb or behind the pavement, never across its path.
            p=a+v*(sp.width/2+1.16)
            if not room(p+u*length*.5,.58):
                p=a+v*(sp.width/2+4.25)
            n=math.ceil(length/7)
            step=length/n
            start=(np.array([(x+X)/2,(y+Y)/2])-p)@u
            radius=math.hypot(X-x,Y-y)/2+step
            for i in range(max(0,int((start-radius)/step)),min(n,math.ceil((start+radius)/step))):
                c=p+u*(i+.5)*step
                if not furniture._owns(box,*c):continue
                if any(np.linalg.norm(c-q)<(w+step)*.5-.03 for q,w in runs):continue
                pts=c+np.linspace(-step/2,step/2,9)[:,None]*u
                if not all(room(q,.58) for q in pts):continue
                if not inside(frame,pts) or not kh.dry(frame,pts,sea):continue
                z=np.asarray(ground(pts))
                if not np.isfinite(z).all() or abs(z[-1]-z[0])>.13*step or np.max(abs(z-np.linspace(z[0],z[-1],len(z))))>.09:continue
                jobs.append(art.Job('channel',c,u,float((z[0]+z[-1])/2),step,float(z[-1]-z[0]),seed=seed))
                runs.append((c,step))
                count+=1
                if count>=30:return

def plan(*args,**kwargs):
    return common.plan(*args,profile=sys.modules[__name__],**kwargs)

def apply(*args,**kwargs):
    return common.apply(*args,profile=sys.modules[__name__],**kwargs)
