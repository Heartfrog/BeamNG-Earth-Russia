"""Small-scale Moldovan retail and street details. Shared placement uses real curbs and building limits."""
from functools import lru_cache
from pathlib import Path
import gzip,json,sys,zlib
import numpy as np
import kgstreet as common,mdstreetart as art,moldova
from mdguides import interior
from moldova import zone
from kgstreet import kh
from kghighways import stations

ORDER=('bare','stop','fuel','market','ad','fruit','auto','dining','bakery','pharmacy','pastry','wine',
       'wash','supply','kiosk','grocery','bins','fountain')
signs=dict(fruit=(15,),auto=(38,),dining=(12,),bakery=(17,),pharmacy=(9,),pastry=(35,),wine=(40,),
           wash=(37,),supply=(39,),kiosk=(8,),grocery=(36,))
retail_spacing={'stall','cafe'}
forecourt_gap=60
fuel_pylon=True
board_only={'supply','wine','wash'}

@lru_cache(1)
def cells():
    return json.loads(gzip.decompress((Path(__file__).parent/'data/md_street.bin').read_bytes()))['cells']

def inside(frame,xy):return moldova.inside(*frame.enu_to_geodetic(*xy.T,0.)[:2])
def nearby(frame,box):return common.query(frame,box,cells(),ORDER)
def station_seed(frame,c,seed):
    x,y=c
    near=[(np.linalg.norm(c-p),k) for kind,p,k in nearby(frame,(x-58,y-58,x+58,y+58)) if kind=='fuel']
    return min(near)[1] if near and min(near)[0]<56 else seed

def shelter(region,k):
    glass={'Chișinău':70,'Bălți':49,'Dniester':27}.get(region,12)
    if k%100<glass:return 'glass'
    return ('wing','mosaic','concrete','concrete' if glass<20 else 'mosaic')[(k//100)%4]

def mural(region,k):return art.MURALS[(k//31)%4]

def advert(region,k):
    if k%3==1:
        if region in ('Gagauzia','South','Codrii','Orhei'):return (20,24,28)[k//7%3]
        if region in ('North','West','Bălți'):return (21,22,29)[k//7%3]
    return 20+(k//11)%12

def produce(region,k):return 'fruit'

def market(place,kind,k,p,edge,u,v,region):
    gap=float((edge-p)@v)
    if gap>=5. and place('market',p,u,k):return True
    for off in (5.,8.,3.7):
        if off>gap+.35:continue
        if place('fruit',edge-v*off,u,k):
            for side in (-1,1):place('fruit',edge-v*off+side*6.1*u,u,k+side)
            return True
    return False

def existing_wells(items,box):
    return [np.asarray(prop[1])+box[:2] for s,_,_ in items for prop in (getattr(s,'md_props',()) or ()) if prop[0]=='md_well']

def residential(items,box,region,court,jobs):
    # A small refuse pad on the back or side of a larger apartment footprint.
    for s,lo,hi in items:
        if not getattr(s,'md_zone',None) or (s.floors or 0)<3:continue
        if s.cls not in ('apartments','residential','flats') and not getattr(s,'md_residential',False):continue
        k=int(s.seed*1000000007)
        if k%100>=43:continue
        ring=np.asarray(s.ring)[:,:2]+box[:2]
        for a,b in zip(ring,np.roll(ring,-1,axis=0)):
            length=np.linalg.norm(a-b)
            if length<8:continue
            u=(b-a)/length
            mid=(a+b)*.5
            if (ring.mean(0)-mid)@kh.right(u)<0:u=-u
            if any(np.linalg.norm(mid-j.c)<38 for j in jobs if j.kind=='bins'):break
            if any(court(mid-d*kh.right(u),u,k,'bins') for d in (4.3,7.1)):break

def avenue(place,region,lines,box,jobs,ads):
    # Short gas runs terminate in vertical service risers. No crossings or suspended ends.
    city=region in ('Bălți','Chișinău','Dniester')
    count=0
    for fid,sp,line,_ in lines:
        if sp.link or getattr(sp,'bridge',False) or getattr(sp,'tunnel',False):continue
        residential=sp.cls=='residential'
        if not residential and not (sp.urban and sp.kind=='paved' and sp.cls in ('primary','secondary','tertiary')):continue
        for s,p,d in stations(line,box,59 if residential else 84,16,14):
            if len(jobs)>=26 or count>=6:return
            k=zlib.crc32(f'md/{fid}/{int(s)}'.encode())
            side=1 if k%2 else -1
            u=-d*side;v=kh.right(u)
            edge=p-v*sp.width*.5
            if residential:
                if k%100<(15 if city else 31):
                    for off in (3.35,4.75,6.1):
                        if place('pipe',edge-v*off,u,k):count+=1;break
                elif k%100>90 and place('flowers',edge-v*3.5,u,k):count+=1
                continue
            if k%13==0 and all(np.linalg.norm(p-a)>240 for a in ads):
                q=edge-v*6.6
                if place('ad',q,v,k,advert(region,k)):
                    ads.append(q);count+=1;continue
            if k%100>=38:continue
            c=edge-v*(5.2 if city else 3.9)
            if region!='Dniester' and k%3==0 and place('banner',c,v,k):
                count+=1
                if place('flowers',c+u*3.55,u,k):count+=1
            elif place('flowers',c,u,k):count+=1

def finish(region,jobs):
    if region=='Dniester':
        jobs[:]=[j._replace(seed=art.EAST+int(j.seed)%art.EAST) for j in jobs]

def plan(*args,**kwargs):return common.plan(*args,profile=sys.modules[__name__],**kwargs)
def apply(*args,**kwargs):return common.apply(*args,profile=sys.modules[__name__],**kwargs)
