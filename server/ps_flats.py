"""Revision 5 near-road facades. Original footprint, roof, collision and distant tiles stay authoritative."""
from contextvars import ContextVar
from functools import lru_cache
from pathlib import Path
import os, json, random, logging
import numpy as np
import finishes

MODE=os.environ.get("BNE_PS_FLATS","off")
ACTIVE=ContextVar("ps_near",default=False)
MATS=("bne_ps5_flats","bne_ps5_shops")
STYLES=("Brick five","Panel five","Nine storey slab","Sixteen storey tower")
SHOPS=("Market","Pharmacy","Bakery","Flowers")
def enabled(frame,x,y,box=None):
    import russian
    return MODE=="russia" and russian.interior(frame,box if box is not None else (x,y,x+256,y+256))

def eligible(s,lo,hi):
    if s.cls not in ("apartments","residential","","building",None):return False
    if s.roof!="flat" or s.holes or s.fr_house or s.deck or s.portal or s.min_h or s.steeple or s.plain or s.windows is False:return False
    tagged=s.cls in ("apartments","residential")
    if not (4<=s.floors<=(30 if tagged else 24) and 2.55<=s.height/s.floors<=3.85 and hi-lo<=min(6,s.height*.32)):return False
    if s.cls not in ("apartments","residential") and MODE!="russia":return False
    if not 4<=len(s.ring)<=(24 if tagged else 16):return False
    r=np.asarray(s.ring)
    e=np.roll(r,-1,axis=0)-r
    lengths=np.linalg.norm(e,axis=1)
    area=abs(float(np.dot(r[:,0],e[:,1])-np.dot(r[:,1],e[:,0])))*.5
    if (s.floors>24 or len(r)>16) and (sum(lengths)*s.floors>5700 or s.floors<6):return False
    return 135<=area<=4800 and min(lengths)>=1.3 and max(lengths)>=10 and sum(lengths)<=330

@lru_cache(None)
def library():
    src=json.loads((Path(__file__).parent/"ps_assets"/"modules.json").read_bytes())
    out={}
    for key,m in src.items():
        p=np.array(m["vertices"],float)[np.array(m["faces"])].reshape(-1,3)
        out[key]=(p,np.array(m["loop_uv"],float),np.array(m["face_material"],np.int64))
    return out

@lru_cache(320)
def pattern(style,count,f,seed,front,shop,lite,blank):
    lib=library()
    points=[];uvs=[];ids=[]
    def add(key,x,z,first=False):
        p,u,t=lib[key]
        if first:p,u,t=p[:4],u[:4],t[:1]
        points.append(p+(x,0,z));uvs.append(u);ids.append(t)
    entries=set(range(2,count,5)) if front else set()
    if front and not entries:entries.add(count//2)
    stores={}
    rng=random.Random(seed)
    if shop:
        start=0
        for end in sorted(entries)+[count]:
            if end-start>=1:
                name=rng.choice(SHOPS)
                for j in range(start,end):
                    stores[j]=name+" - "+("Door","Display","Extension")[min(2,j-start)]+(" - Far" if lite else "")
            start=end+1
    for j in range(count):
        x=j*3.2
        for k in range(f):
            z=k*3
            if not k and j in stores:
                add(stores[j],x,z);continue
            if blank:label="Blind"
            elif j in entries:label="Stair" if k else "Entry"
            elif k and 0<j<count-1 and j%5 in (1,4):
                label="Glazed" if rng.random()<.65 else "Open"
                alt=rng.randrange(10)
                if alt<5 and not lite:
                    add(style+" - "+label,x,z,True)
                    p,u,t=lib["Retrofit "+str(alt+1)+" - "+label]
                    points.append(p[4:]+(x,0,z));uvs.append(u[4:]);ids.append(t[1:])
                    continue
            else:
                v=rng.random()
                label="Replacement" if v<.21 else "Repair" if v<.32 and style!=STYLES[0] else rng.choice(("Twin","Triple"))
                if k:
                    u=rng.random()
                    if u<(.064 if style==STYLES[3] else .155):
                        offset=rng.choice((.94,1.6,2.2))
                        if not lite:add("AC" if u<(.043 if style==STYLES[3] else .115) else "Dish",x+offset,z+.414)
            add(style+" - "+label,x,z,lite)
    return np.concatenate(points),np.concatenate(uvs),np.concatenate(ids)

def draw(m,s,r,z0,top,lite,materials):
    f=int(s.floors);seed=int(float(s.seed)*1000000007)
    style=STYLES[3 if f>=13 else 2 if f>=7 else seed%2]
    edges=np.roll(r,-1,axis=0)-r
    lengths=np.linalg.norm(edges,axis=1)
    candidates=[s.front,s.sign]+list(s.street or ())
    front=next((i for i in candidates if i is not None and 0<=i<len(r) and lengths[i]>=9),int(lengths.argmax()))
    retail=bool(s.shop or (seed%3==0 or seed%6==1) or MODE=="russia")
    base=top-s.height+.48
    tokens=[(materials.index(n),(255,255,255,255)) for n in MATS]
    palette=finishes.colors(seed)
    tokens.extend([(tokens[0][0],palette[2]),(tokens[0][0],palette[4])])
    for i,(a,d,L) in enumerate(zip(r,edges,lengths)):
        n=max(1,round(L/3.2))
        p,u,t=pattern(style,n,f,(seed+i*13)%53,i==front,i==front and retail,lite,L<6 or (L<16 and i!=front and f<=6))
        dx,dy=d/L
        if i==front and not lite and hasattr(s,'estate_entry'):
            # Match the active template's stair bays, avoiding shop displays.
            entries=list(range(2,n,5)) or [n//2]
            bay=entries[seed%len(entries)]
            s.estate_entry=(a+d*((bay+.5)/n),np.array([dy,-dx]))
        q=p@np.array([[d[0]/(3.2*n),d[1]/(3.2*n),0],[-dy,dx,0],[0,0,(top-base)/(3*f)]])
        q+=(a[0],a[1],base)
        q[p[:,2]<0,2]=base+p[p[:,2]<0,2]
        # Cached templates are shared across buildings. Only copy the face indices.
        ids=t.copy()
        uv=u[::4]
        tiles=(uv[:,0]*8).astype(int)+8*((1-uv[:,1])*8).astype(int)
        ids[(t==0)&(tiles<32)]=2
        ids[(t==0)&np.isin(tiles,[33,40,41,42,43,47,51,52,53,54,55])]=3
        m.quads(q,u,ids,tokens)
        b=a+d
        m.quad((*a,z0),(*b,z0),(*b,base),(*a,base),(.505,.38),(.619,.38),(.619,.49),(.505,.49),tokens[0])
