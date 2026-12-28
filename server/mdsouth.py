"""Southern Moldova. Building use from mapped compounds, with separate regional palettes."""
from functools import lru_cache
import numpy as np
import moldova,mdnorth

FARMS={'barn','farm_auxiliary','cowshed','stable','agricultural','livestock','farm_building','machinery_shed'}
GENERIC=mdnorth.GENERIC|{'industrial','production','factory','warehouse','workshop','shed','farm','storage','manufacture'}
WINE={'winery','wine_cellar','wine_production'}
def southern(y,x):
    return y is not None and x is not None and 45.4<y<46.78 and 27.65<x<30.15 and moldova.zone(y,x) in ('South','Gagauzia')

@lru_cache(1)
def estates():
    regions,sites=mdnorth.read('south_estates')
    bands={};tiles={}
    for j,rings in enumerate(regions):
        for ring in rings:
            for (b,a),(d,c) in zip(ring,ring[1:]):
                if a==c:continue
                for row in range(int(min(a,c)*200),int(max(a,c)*200)+1):
                    bands.setdefault((j,row),[]).append((a,b,c,(d-b)/(c-a)))
    for role,p in sites:
        xy=np.asarray(p)
        for i in range(int(xy[:,1].min()*100),int(xy[:,1].max()*100)+1):
            for j in range(int(xy[:,0].min()*100),int(xy[:,0].max()*100)+1):
                tiles.setdefault((i,j),[]).append((role,xy))
    return bands,tiles

@lru_cache(8192)
def district(y,x):
    for j,name in enumerate(('Gagauzia','Cahul')):
        if sum(1 for a,b,c,s in estates()[0].get((j,int(y*200)),())
               if (a>y)!=(c>y) and x<b+(y-a)*s)%2:return name
    return 'South'

@lru_cache(8192)
def use(y,x):
    for role,xy in estates()[1].get((int(y*100),int(x*100)),()):
        a,b=xy[:-1],xy[1:]
        mask=(a[:,1]>y)!=(b[:,1]>y)
        l,r=a[mask],b[mask]
        if np.count_nonzero(l[:,0]+(r[:,0]-l[:,0])*(y-l[:,1])/(r[:,1]-l[:,1])>x)%2:return role
    return ''

def role(cls,attrs,area,y,x):
    if not 86<=area<=20000 or attrs.get('_am_faith') or attrs.get('_parts_drawn'):return ''
    if attrs.get('subtype') not in (None,'','unknown','industrial','agricultural','production','storage'):return ''
    if cls in WINE:return 'wine'
    if cls in FARMS:return 'farm'
    if cls not in GENERIC:return ''
    return use(y,x)

def floors(cls,attrs,area,y,x,seed):
    target=role(cls,attrs,area,y,x)
    if target=='wine':return (2 if area>=480 and seed<.35 else 1),4.55
    if target:return 1,5.35 if area>290 else 4.
    return None,None

def assign(s,attrs,area,y,x):
    if not southern(y,x) or s.min_h or s.deck or s.steeple or s.fr_house or attrs.get('_holes') or attrs.get('portal'):return
    if not 1<=(s.floors or 0)<=3 or len(s.ring)>60 or s.height<2.8 or s.roof not in ('flat','hipped','gabled','skillion'):return
    target=role(s.cls,attrs,area,y,x)
    k=moldova.shared.seed(s)
    if target=='wine':
        s.south_form='cellar' if (k%4==0 or s.floors>1 or s.cls in WINE) else 'press' if area>=285 else 'shed'
    if target=='farm':
        s.south_form='barn' if s.cls in ('cowshed','livestock','stable') else ('shed','barn','grain')[k%3] if area>290 else 'shed'
    if s.south_form:
        s.shop=False

def active(s,lo,hi):
    return s.south_form and not (s.holes or s.portal or s.min_h or hi-lo>4.5)

def palette(colors,district,k,kind):
    if kind=='brick':colors[0]=('be7252','dfaa76','d78a62')[k//31%3]
    elif kind=='lime':colors[0]=('fff5df','fff9e9','f8efdc')[k//61%3]
    else:colors[0]=('f6c494','f4df9a','f8bb93','ffe3b9','f5d693','e8ac7f')[k//97%6]
    colors[1]=({'Gagauzia':('33747b','325778','216768','44615c'),
                'Cahul':('60704d','804345','476651','49717a')}.get(district,
                ('745045','477864','903e30','457288')))[k//37%4]
    colors[5]=('ae4c31','d86b42','914439','97867a','697b72','b8603b')[k//47%6]
    colors[2]='fff4d9'
    colors[12]=('b68055','ae876e','ad684a')[k//19%3]

def porch(a,L,z,h,k,w,door,district):
    full=district=='Gagauzia' or k//53%3==0
    l=.14 if full else max(.14,(door-1)*w+.12)
    r=L-.14 if full else min(L-.14,(door+2)*w-.12)
    D=1.35 if full else 1.04
    Z=z+h-.48
    a.box(l,r,.01,D+.18,z-.46,z+.035,28,12,True)
    a.box(l-.11,r+.11,0,D+.28,Z,Z+.14,7,1,True)
    p=[a.pt(*pos) for pos in [(l-.11,D+.29,Z+.14),(r+.11,D+.29,Z+.14),(r+.11,0,Z+.42),(l-.11,0,Z+.42)]]
    a.q(p,27,5)
    posts=[l+.09]+[v for v in np.arange(w,L,w) if l+.64<v<r-.64]+[r-.09]
    for x in posts:
        if abs(x-(door+.5)*w)<.67:continue
        a.box(x-.078,x+.078,D-.078,D+.078,z+.032,Z,0,1,True)
        if a.lite:continue
        for R,b,t,c in [(.144,z+.034,z+.47,2),(.136,z+.47,z+.59,1),(.124,Z-.22,Z-.09,2),(.18,Z-.09,Z,1)]:
            a.box(x-R,x+R,D-R,D+R,b,t,7,c,True)
        for sign in (-1,1):
            if x+sign*.54<l or x+sign*.54>r:continue
            a.q([a.pt(x+sign*u,D+.037,Z+v) for u,v in [(0,-.52),(.112,-.52),(.54,0),(0,0)]][::sign],7,1)
    if a.lite:return
    for j in np.arange(l+.14,r-.12,.29):
        a.q([a.pt(j+u,D+.285,Z+.069+v) for u,v in [(0,-.055),(.098,0),(0,.055),(-.098,0)]],7,2)
    if not full:return
    for x,X in zip(posts,posts[1:]):
        if x<(door+.5)*w<X:continue
        a.box(x,X,D-.052,D+.04,z+.57,z+.66,7,1,True)
        for m in np.arange(x+.18,X-.11,.175):a.panel(m-.046,m+.046,D+.019,z+.036,z+.57,0,1)
