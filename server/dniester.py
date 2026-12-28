"""Regional scenery within MD. Keep this separate from country and border logic."""
from functools import lru_cache
from pathlib import Path
import math,json
import numpy as np
import moldova

MAT='bne_md_east'
DATA=Path(__file__).parent/'data'
SITES={
    'citadel':(46.83810,29.48735,12,101,126,21),
    'tkachenko':(46.8208976,29.48880,153.8,94,45,18),
    'council':(46.8366261,29.6065757,4,100,20,31),
    'soviets':(46.8374042,29.6281077,4.3,85,47,31),
    'suvorov':(46.836684,29.611038,6,10,7,10),
    'granite':(46.836211,29.606596,4,5,5,12),
    'memorial':(46.835507,29.60887,3.6,12,9,5),
    'bust':(46.837047,29.628193,4,3,3,5),
    'plinth':(46.825243,29.475965,-25,5,5,7)}
SQUARES={'suvorov','granite','plinth','bust','memorial'}

@lru_cache(None)
def data():
    raw=json.loads((DATA/'dniester.json').read_bytes())
    bands={}
    for ring in raw.pop('bounds'):
        for (a,b),(c,d) in zip(ring,ring[1:]):
            if a==c:continue
            for k in range(int(min(a,c)*100),int(max(a,c)*100)+1):
                bands.setdefault(k,[]).append((a,b,c,(d-b)/(c-a)))
    return bands,np.array(raw['posts']),np.array(raw['walls'])

@lru_cache(16384)
def inside(y,x):
    if y is None or x is None or not (46.54<y<48.19 and 28.48<x<29.99):return False
    if moldova.russian.borders().at(float(y),float(x))!='MD':return False
    return bool(sum(1 for a,b,c,s in data()[0].get(int(y*100),())
                    if (a>y)!=(c>y) and x<b+(y-a)*s)%2)

def assign(s,attrs,area,y,x):
    if not inside(y,x) or s.min_h or s.deck or s.steeple or s.fr_house or attrs.get('_holes') or attrs.get('portal'):return
    sub=attrs.get('subtype');cls=s.cls
    if sub in ('religious','agricultural') or attrs.get('_am_faith') or not 38<area<60000 or len(s.ring)>70:return
    if attrs.get('roof_shape') and s.roof!='flat':return
    n=s.floors or 0
    if not 1<=n<=24 or s.height<2.4:return
    if cls in ('industrial','factory','manufacture','warehouse','workshop','production','industrial_building') or (sub=='industrial' and cls in ('yes','building',None)):
        if area>=250 and n<=8:s.dn_form='works'
    elif cls in ('government','administrative','civic','public','townhall','government_office','community_centre','library','theatre','cinema','museum') or sub=='government':
        s.dn_form='hall'
    elif cls in ('commercial','retail','shop','pharmacy','supermarket','market','mall','department_store','shopping_centre','hotel','office','offices','marketplace') or sub in ('commercial','office'):
        s.dn_form='store' if n<5 else 'offices'
    if s.dn_form:
        s.roof='flat';s.skel=s.eave=None;s.hf=False

def active(s,lo,hi):
    return s.dn_form and not (s.min_h or s.holes or s.portal or s.roof!='flat' or hi-lo>4)

def sites(items,frame,box,own,elev,plan):
    import chisinau
    return chisinau.sites(items,frame,box,own,elev,plan,SITES,'dn_form')

def covers(key,r,w,d):
    if key=='citadel':
        # Keep buildings in the open courtyard. Remove only the citadel shell
        # and mapped tower parts, including the separate southern gatehouse.
        x,y=(r.min(0)+r.max(0))*.5
        if min(np.ptp(r,axis=0))>65 and max(np.ptp(r,axis=0))<180 and abs(x)<19 and abs(y)<21:return True
        from dniesterart import TOWERS
        return max(np.ptp(r,axis=0))<23 and any(math.hypot(x-i,y-j)<8 for i,j,*_ in TOWERS)
    if key=='memorial':
        # The long access ramp and zero-height envelope belong to this plinth.
        x,y=(r.min(0)+r.max(0))*.5
        L,D=np.ptp(r,axis=0)
        if 30<L<48 and 4<D<25 and 6<x<17 and abs(y)<3:return True
    if key in SQUARES:
        return np.max(abs(r))<=max(w,d)*.6
    return None

def floors(cls,area,seed):
    if cls in ('commercial','retail','shop','supermarket','pharmacy','market','marketplace'):return 1+int(area>530)
    if cls in ('industrial','factory','workshop','warehouse'):return 1+int(area>640)
    if cls in ('government','civic','administrative','public','townhall'):return 3+int(area>1300)
    if cls in ('hotel','office','offices'):return 3+int(seed*5)
