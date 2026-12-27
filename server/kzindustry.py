"""Kazakhstan industrial and agricultural structures. Shared equipment uses the Caspian kit."""
import gzip,json,math
from functools import lru_cache
from pathlib import Path
import numpy as np
import azoilart as oil

SIZES=dict(oil.SIZES,kiosk=(2,1.4,3),headframe=(10,6,32),coal=(19,8,10),steel=(19,12,37),
           factory=(24,11,13),ruin=(17,8,10),barn=(14,7,7),collective=(23,8,8),
           silos=(15,9,18),elevator=(21,11,36),silo=(5,5,16),camp=(18,12,7),cooling=(19,19,63))

@lru_cache(None)
def records():
    data=json.loads(gzip.decompress((Path(__file__).parent/'data/kz_industry.bin').read_bytes()))
    return {k:(rows,np.array([r[0] for r in rows])) for k,rows in data.items() if k!='source'}

def nearby(layer,y,x,dy,dx):
    rows,ys=records()[layer]
    start,end=np.searchsorted(ys,[y-dy,y+dy])
    return [r for r in rows[start:end] if abs(r[1]-x)<dx]

def building(s,at,area,box,y,x):
    if (s.kz_culture or s.kz_form or s.deck or s.min_h or s.fr_house or at.get('_piece')
        or at.get('_holes') or at.get('portal')):return ''
    _,_,A,B=box
    if B<3 or A>64 or area/(4*A*B)<.67:return ''
    y,x=at.get('_ki_xy',(y,x))
    if s.cls in ('yes','industrial','factory','warehouse','silo','storage_tank','barn','farm_auxiliary','cowshed','agricultural','grain_elevator'):
        matches=nearby('sites',y,x,.000045,.000064)
        if matches:
            kind=min(matches,key=lambda r:(y-r[0])**2+((x-r[1])*.65)**2)[2]
            if kind in ('tank','silo','cooling') and A/B<1.19:return kind
            if kind=='elevator' and A>=14 and B>=7 and A/B<3:return kind
            if kind in ('barn','collective') and A>=7 and area/(4*A*B)>.89:return kind
    if A<7 or B<4 or A/B>6 or area/(4*A*B)<.91 or s.floors>3 or s.height>20:return ''
    if s.cls in ('barn','cowshed','agricultural','farm_auxiliary','stable'):
        return 'collective' if s.cls=='cowshed' or A>2.65*B else 'barn'
    if s.cls in ('industrial','factory','works','manufacture','workshop','hangar','warehouse'):
        return 'factory' if s.cls in ('factory','works','manufacture') or (A>14 and B>6 and s.seed<.57) else 'shed'
    return ''

def render(m,s,lo,hi,lite,mats,tok=None):
    import buildings
    c,u,A,B=buildings.oriented_box(s.ring)
    kind=s.kz_industry
    h=max(s.height,5.,min(SIZES[kind][2],B*3.) if kind in ('cooling','silo','elevator') else 0)+hi-lo
    if kind=='tank':h=min(29,max(h,min(B*1.1,17)))/.78
    draw(m,mats,kind,c,u,lo,int(s.seed*1000000007),lite,tok,size=(A,B,h))

def filter_jobs(jobs,props,turbines):
    # Power yards can arrive after building placement. Respect the native layout.
    yards=np.array([r[1:3] for r in props if r[0] in ('sub_breaker','sub_mast','sub_support','sub_transformer','gantry')]).reshape(-1,2)
    wind=np.array([(r['x'],r['y']) for r in turbines]).reshape(-1,2)
    for job in jobs:
        kind,c,u,g,k,length,dz=job
        if kind=='grid' and len(yards) and np.min(np.linalg.norm(yards-c,axis=1))<45:continue
        if kind=='kiosk':
            if not len(wind) or not 7<np.min(np.linalg.norm(wind-c,axis=1))<12:continue
        elif len(wind) and np.min(np.linalg.norm(wind-c,axis=1))<length/2+7+math.hypot(*SIZES.get(kind,(0,0))[:2]):continue
        yield job

def bundle(frame,wires,country='KZ'):
    """Twin conductors on long transmission spans, preserving cull IDs and both endpoints."""
    import furniture,powerlines,russian
    candidates=[]
    budget=furniture.WIRE_VERTS_MAX-1024
    for w in wires:
        p=w[0] if isinstance(w,tuple) else w
        budget-=8*(len(p)-1)
        if not isinstance(w,tuple) or w[1]!=powerlines.WIRE_R or len(p)<4:continue
        if np.linalg.norm(p[-1,:2]-p[0,:2])>=230:candidates.append(p)
    if not candidates or sum(8*(len(p)-1) for p in candidates)>budget:return
    pts=np.vstack(candidates)
    lat,lon,_=frame.enu_to_geodetic(*pts[:,:2].T,0.)
    if not all(c==country for c in russian.borders().codes_at(np.column_stack((lat,lon)))):return
    for p in candidates:
        d=p[-1,:2]-p[0,:2]
        q=np.asarray(p).copy()
        q[1:-1,:2]+=np.array([-d[1],d[0]])*(.34/np.linalg.norm(d))
        if isinstance(p,furniture.Span):
            q=q.view(furniture.Span)
            q.__dict__.update(p.__dict__)
        wires.append((q,powerlines.WIRE_R))

def draw(m,mats,kind,c,u,g,k,lite=False,tok=None,length=0,dz=0,size=None):
    if kind in oil.SIZES or length:
        return oil.draw(m,mats,kind,c,u,g,k,lite,tok,length,dz,size)
    oil.draw(m,mats,kind,c,u,g,k,lite,tok,size=size or SIZES[kind],custom=kit)

def kit(a,box,tube,silo,kind,A,B,H,k,lite,solid,paint,metal):
    def hall(x,y,w,d,h,col,roof):
        e=h*.77
        box(x-w,x+w,y-d,y+d,-.62,e,col,1)
        bottom=oil.rectangle(np.array([x,y]),np.array([1.,0.]),w,d)
        top=oil.rectangle(np.array([x,y]),np.array([1.,0.]),w,.05)
        for j in range(4):
            i=(j+1)%4
            a.q([(*bottom[j],e),(*bottom[i],e),(*top[i],h),(*top[j],h)],0,roof if j%2==0 else col)
        oil.lid(a,top,h,roof)
    def strip(x,y,w,z,h,count):
        if solid:return
        if lite:count=1
        for i in range(count):
            left=x-w+i*2*w/count
            box(left+.14,left+2*w/count-.14,y-.06,y+.06,z,z+h,7,4)
    def binroof(x,y,r,h):
        silo(x,y,r,.86*h,metal,0)
        silo(x,y,r*1.025,h,paint,0,h*.86,r*.12)
        if not solid and not lite:
            for f in (.12,.49,.82):silo(x,y,r*1.02,h*f+.15,8,7,h*f)
            for side in (-1,1):tube((x+side*.29,y-r,.1),(x+side*.29,y-r,h*.89),.065,0)
    if kind=='kiosk':
        box(-2,2,-1.35,1.35,-.48,.24,8,1)
        box(-1.84,1.84,-1.2,1.2,.24,2.61,6,0)
        box(-1.94,1.94,-1.3,1.3,2.61,2.8,2)
        if not solid:
            for x in (-1,1):box(x-.67,x+.67,-1.26,-1.19,.37,2.45,8,5)
            box(.75,1.25,-1.3,-1.25,1.56,1.98,4)
    elif kind=='silo':
        binroof(0,0,min(A,B)*.95,H)
    elif kind in ('elevator','silos'):
        big=kind=='elevator'
        r=min(A/3.65 if big else A/3.2,B/2.1)
        h=H*(.62 if big else .84)
        for x in (-2*r,0,2*r):
            for y in (-r,r):
                if big:silo(x,y,r*.995,h,5,1)
                else:binroof(x,y,r*.94,h)
        if big:
            box(-A,-3*r+.35,-B,B,-.5,H*.94,2,1)
            box(-A,-3*r,-B,B,H*.935,H,paint,0)
            box(-3*r,3*r,-.75*r,.75*r,h,h+2.5,2,0)
            if not solid:
                for y in (-B,B):
                    for z in (.32,.55,.81):strip((-A-3*r)/2,y,(A-3*r)/2-.28,z*H,1.6,3)
                strip(0,-.75*r,2.95*r,h+.55,1.15,8)
                box(-A+.4,-3*r-.4,-B-.11,-B+.09,0,4,paint,5)
        else:
            for y in (-r,r):
                box(-2.5*r,2.5*r,y-.45,y+.45,h,h+.61,0)
                if not solid:
                    tube((-2.55*r,y,h+1.2),(2.55*r,y,h+1.2),.09,4)
                    for x in np.linspace(-2.48*r,2.48*r,7):tube((x,y,h+.6),(x,y,h+1.2),.08,4)
            box(-.8,.8,-.86,.86,-.4,H,paint,0)
    elif kind=='cooling':
        # Faceted hyperboloid, open throat with a dark return below the rim.
        r=min(A,B)
        rings=[(0,.98),(.18,.81),(.48,.62),(.73,.575),(.96,.627),(1,.65)]
        if lite:rings=rings[::2]+[rings[-1]]
        def loop(s):return oil.ring(np.zeros(2),np.array([1.,0.]),s*r,10 if lite else 20)
        for (z,p),(Z,q) in zip(rings,rings[1:]):
            oil.band(a,loop(p),z*H-.45 if not z else z*H,loop(q),Z*H,1,3 if Z==1 else 8 if not z else 2)
        oil.band(a,loop(.65),H,loop(.61),H,7,1)
        oil.band(a,loop(.61),H,loop(.54),.73*H,7,12)
        oil.lid(a,loop(.54),.73*H,12)
    elif kind=='camp':
        for y in (-7.8,7.8):
            box(-16,16,y-3.45,y+3.45,-.45,5.9,5,0)
            box(-16.24,16.24,y-3.67,y+3.67,5.9,6.26,paint)
            if not solid:
                for side in (-1,1):
                    front=y+side*3.45
                    for z in (1.1,4.05):
                        for x in (-8.7,8.7):strip(x,front,6.9,z,1.48,6)
                    box(-1.15,1.15,front-.14,front+.14,.01,2.53,paint,5)
                    box(-1.64,1.64,front-.96,front+.96,2.55,2.76,4)
        box(-2.2,2.2,-4.35,4.35,-.5,.1,8,11)
    elif kind in ('barn','collective'):
        hall(0,0,A,B,H,5 if kind=='collective' else metal,paint)
        n=max(2,int(A/3.8))
        for y in (-B,B):
            if solid:break
            if kind=='collective':
                strip(0,y,A-.3,H*.54,H*.15,n*2)
                for x in (-.68*A,.68*A):box(x-1.6,x+1.6,y-.11,y+.11,0,H*.49,paint,5)
            else:
                for i in range(n):
                    x=(2*i+1-n)*A/n;w=.83*A/n
                    box(x-w,x+w,y-.09,y+.09,.02,H*.64,12 if i==1 else paint,5)
        if kind=='collective':
            for x in np.linspace(-A*.71,A*.71,max(2,n//2)):
                box(x-.55,x+.55,-.49,.49,H*.92,H+.97,8)
                box(x-.74,x+.74,-.65,.65,H+.97,H+1.22,0)
    elif kind=='factory':
        n=max(1,round(B/6))
        for j in range(n):hall(0,(2*j+1-n)*B/n,A,B/n,H,13,8)
        for y in (-B,B):
            strip(0,y,A-.1,H*.36,H*.35,max(3,int(A/2.2)))
            if not solid:
                for x in (-A*.59,A*.59):box(x-1.9,x+1.9,y-.14,y+.14,.03,H*.35,paint,5)
                if not lite:
                    for x in np.linspace(-A+.22,A-.22,max(3,int(A/3.5)+1)):
                        box(x-.2,x+.2,y-.22,y+.22,-.45,H*.78,2,1)
        if not solid:
            for x in (-A,A):
                for j in range(n):
                    y=(2*j+1-n)*B/n
                    box(x-.09,x+.09,y-.65*B/n,y+.65*B/n,H*.31,H*.69,7,4)
    elif kind=='ruin':
        for i in range(7):
            x=i*5.35-16
            for y in (-7,7):box(x-.26,x+.26,y-.28,y+.28,-.65,7.2,13,1)
            if i!=4:
                for y in (-7,7):tube((x,y,7),(x,0,9),.36,1)
                if i<2 or i==5:tube((x,-7,7),(x,7,7),.28,9)
            if i<6:
                box(x,x+5.35,6.94,7.24,-.5,2+(i*7+k)%5,1,1)
                if i in (0,1,5):box(x,x+5.35,-7.18,-6.9,-.4,2.7,13,1)
        for y in (-7,7):box(-16.3,.3,y-.24,y+.24,7.15,7.54,9)
        tube((4,-7,.12),(11,3,2),.58,1)
    elif kind=='steel':
        hall(-8,2,10,9,14,1,9)
        strip(-8,-7,9,6,3.6,6)
        for x in (6,14):
            silo(x,3,3.68,15,1,0)
            silo(x,3,3.7,24,9,1,15,2.2)
            silo(x,3,2.2,30,8,0,24)
            silo(x,3,1.2,36,9,7,30)
            for h in (12,22,29):silo(x,3,4 if h==12 else 3,h+.52,0,7,h)
            if not solid:
                tube((x,3,29),(x,-6,29),.94,13,8)
                tube((x,-6,29),(x,-6,5),.94,13,8)
        tube((-16,-8,5),(16,-8,5),1.22,9,8)
        for x in (-15,-4,5,14):box(x-.4,x+.4,-8.41,-7.57,-.46,4.6,0)
    elif kind=='headframe':
        box(-9,-2,-4,4,-.55,6.8,1,1)
        strip(-5.5,-4,3,3.4,2,3)
        for y in (-3,3):
            for x in (-1,6):tube((x,y,-.55),(3,y,26),.62,0)
            tube((-9,y,.1),(3,y,26),.44,9)
            for z in range(4,25,5):tube((-1+4*z/26,y,z),(6-3*z/26,y,z),.23,0)
        box(.2,6,-4,4,24.6,25.4,4)
        for y in (-2,2):
            tube((3,y-.34,28),(3,y+.34,28),2.64,9,12)
            if not solid:
                for j in range(6):
                    v=j*math.pi/6
                    tube((3+2.6*math.cos(v),y,28+2.6*math.sin(v)),(3-2.6*math.cos(v),y,28-2.6*math.sin(v)),.13,1)
                tube((-7,y,6.6),(1.1,y,29.9),.1,0)
        box(-.5,6.5,-4,4,30.7,31.3,9)
        for y in (-3,3):
            for x in (0,6):tube((x,y,25),(x,y,30.8),.16,0)
    elif kind=='coal':
        for x,y,r in ((-11,0,7),(1,1,6),(12,-1,5.8)):silo(x,y,r,r*.73,12,1,-.5,r*.32)
        tube((-17,0,9.7),(17,0,4.9),1.22,8,4)
        for x in (-16,-6,6,16):
            for y in (-1,1):tube((x,y,-.37),(x,y,7.25-x*.141),.18,9)
        box(-18,-14,-2,2,6,10,4,0)
    else:raise ValueError(kind)
