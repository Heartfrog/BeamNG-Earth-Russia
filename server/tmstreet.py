"""Turkmen frontage siting and city-specific street furniture."""
from functools import lru_cache
from pathlib import Path
import gzip,json,sys,zlib
import numpy as np
import kgstreet as common,tmstreetart as art
from tmguides import interior
from turkmenistan import zone,inside as within
from kgstreet import kh

ORDER=('bare','stop','fuel','play','market','carpet','tea','dining','melon','fruit','pharmacy','bakery','kiosk','auto','ad','shop')
signs=dict(tea=(12,),dining=(35,),fruit=(15,),melon=(39,),carpet=(38,),kiosk=(8,),pharmacy=(9,),bakery=(17,),auto=(37,))
forecourt_gap=90
fuel_pylon=True
board_only={'auto'}
@lru_cache(1)
def cells():
    return json.loads(gzip.decompress((Path(__file__).parent/'data/tm_street.bin').read_bytes()))['cells']

def inside(frame,xy):return within(*frame.enu_to_geodetic(*xy.T,0.)[:2])

def nearby(frame,box):
    return [('melon' if kind=='fruit' and seed%3==0 else kind,p,seed)
            for kind,p,seed in common.query(frame,box,cells(),ORDER)]

def station_seed(frame,c,seed):
    x,y=c
    sites=[(np.linalg.norm(c-p),k) for kind,p,k in common.query(frame,(x-56,y-56,x+56,y+56),cells(),ORDER) if kind=='fuel']
    return min(sites)[1] if sites and min(sites)[0]<56 else seed

def shelter(region,k):
    modern={'Arkadag':100,'Ashgabat':77,'Caspian':62,'Karakum':10,'Balkan':24}.get(region,32)
    return 'glass' if k%100<modern else 'wing' if k%3==1 else 'concrete'

def mural(region,k):return art.MURALS[(k//11)%4]

def advert(region,k):
    local={'Ashgabat':21,'Arkadag':59,'Caspian':56,'Mary':57,'Dashoguz':58}
    if k%4==0 and region in local:return local[region]
    if k%7==1:return 48+(k//17)%3
    return art.ADS[(k//13)%len(art.ADS)]

def market(place,kind,k,p,edge,u,v,region):
    depth=float((edge-p)@v)
    if depth<2.5:return False
    if depth>=7 and k%4:
        for off in (depth,8.,12.):
            if off<=depth and place('bazaar',edge-v*off,u,k):return True
    for off in (depth,4.3,7.,10.):
        if off>depth+.5:continue
        for dx in (0.,6.7,-6.7):
            q=edge-v*off+u*dx
            if not place(kind,q,u,k):continue
            for side in (-1,1):
                if place('melon' if kind=='fruit' else 'fruit',q+side*u*7.55,u,k+1):break
            return True
    return False

def produce(region,k):return ('fruit','melon','carpet','melon')[k%4]

def residential(items,box,region,court,jobs):
    origin=np.array(box[:2])
    for s,lo,hi in items:
        if len(jobs)>=24:break
        if not getattr(s,'tm_zone',None) or (s.floors or 0)<3:continue
        if not (s.tm_residential or s.cls in ('apartments','residential')):continue
        k=int(s.seed*1000000007)
        if k%100>=66:continue
        ring=np.asarray(s.ring)[:,:2]+origin
        for a,b in zip(ring,np.roll(ring,-1,axis=0)):
            length=np.linalg.norm(b-a)
            if length<14:continue
            u=(b-a)/length;mid=(a+b)*.5
            if (ring.mean(0)-mid)@kh.right(u)<0:u=-u
            if any(court(mid-kh.right(u)*d,u,k,'play' if k//100%2 else 'court') for d in (9.,14.)):break

def avenue(place,region,lines,box,jobs,ads):
    # Use the same obstruction, slope, sidewalk, parking and border tests as shops.
    from kghighways import stations
    if region=='Karakum':return
    ceremonial=region in ('Ashgabat','Arkadag','Caspian')
    count=0
    for fid,sp,line,_ in lines:
        if sp.cls not in ('primary','secondary','tertiary') or sp.kind!='paved' or not sp.urban or sp.link:continue
        if getattr(sp,'bridge',False) or getattr(sp,'tunnel',False):continue
        k=zlib.crc32(('tm/avenue/'+str(fid)).encode())
        for s,p,u in stations(line,box,64 if ceremonial else 113,30,15):
            if count>=6 or len(jobs)>=26:return
            seed=zlib.crc32(str((k,int(s))).encode())
            v=kh.right(u)*(1 if seed%2 else -1)
            edge=p+v*sp.width/2
            if seed%8==0 and all(np.linalg.norm(c-p)>240 for c in ads):
                at=edge+v*7.4
                if place('ad',at,v,seed,advert(region,seed)):
                    ads.append(at);count+=1;continue
            if seed%100>=(62 if ceremonial else 14):continue
            middle='flag' if ceremonial or seed%3==0 else 'banner'
            for i in (-1,0,1) if ceremonial else (0,):
                kind='banner' if i else middle
                q=edge+v*5.7+u*i*13
                if count<6 and place(kind,q,u,seed):count+=1

def plan(*args,**kwargs):return common.plan(*args,profile=sys.modules[__name__],**kwargs)
def apply(*args,**kwargs):return common.apply(*args,profile=sys.modules[__name__],**kwargs)
