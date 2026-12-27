"""Uzbek industrial buildings, field equipment, irrigation and energy corridors."""
from pathlib import Path
from functools import lru_cache
import gzip,json,math,sys
import numpy as np
import azoilart as oil,kzindustry as kz,tjindustry as tj,uzbekistan as uz
CC='UZ'
SIZES=dict(tj.SIZES,thermal=(27,16,55),gas=(19,12,26),gaswell=(4,3,5),
           solar=(16,15,3.5),pit=(49,35,12),truck=(6,3.6,6),pumpjack=(6,4,10),
           silk=(20,10,9),textile=(26,12,10))
WIDTH={'gaspipe':.78,'canal':1.7,'widecanal':2.65}
@lru_cache(1)
def data():
    return json.loads(gzip.decompress((Path(__file__).parent/'data/uz_industry.bin').read_bytes()))

@lru_cache(3)
def records(layer):
    rows=data()[layer]
    return rows,np.array([r[0] for r in rows])

def nearby(layer,y,x,dy,dx):
    if layer=='jobs':
        # Keep the packed paths compact and split only the spans near this tile.
        out=nearby('equipment',y,x,dy,dx)
        for a,b,kind,key,yaw,length in nearby('flow',y,x,dy+.001,dx+.0014):
            n=math.ceil(length/(14 if kind=='gaspipe' else 18))
            for i in range(n):
                off=((i+.5)/n-.5)*length
                Y=a+off*math.sin(yaw)/111195
                X=b+off*math.cos(yaw)/(111195*math.cos(math.radians(a)))
                if abs(Y-y)<=dy and abs(X-x)<=dx:out.append([Y,X,kind,key,yaw,length/n])
        return out
    rows,ys=records('jobs' if layer=='equipment' else layer)
    start,end=np.searchsorted(ys,[y-dy,y+dy])
    return [r for r in rows[start:end] if abs(r[1]-x)<dx]

@lru_cache(1)
def zones():
    index={}
    for kind,key,ring in data()['areas']:
        p=np.asarray(ring);x,y=p.min(0);X,Y=p.max(0)
        for i in range(int(y*100),int(Y*100)+1):
            for j in range(int(x*100),int(X*100)+1):
                index.setdefault((i,j),[]).append((kind,p))
    return index

def use(y,x):
    import rusigns
    sites=nearby('sites',y,x,.000075,.000094)
    if sites:return min(sites,key=lambda r:(r[0]-y)**2+(.78*(r[1]-x))**2)[2]
    for name,p in zones().get((int(y*100),int(x*100)),()):
        if rusigns.in_ring((x,y),p):return name
    return ''


def assign(s,at,area,box,y,x):
    # Share the farm slot so that industrial roofs, collision and distant meshes
    # are selected together and receive no residential gates or shop fronts.
    import silkroad
    if (not uz.zone(y,x) or s.uz_silk or s.uz_form or s.uz_farm in ('wreck','derelict','mosque','bazaar')
        or s.min_h or s.deck or s.fr_house or s.portal or s.holes or at.get('_piece') or at.get('_parts_drawn')
        or at.get('religion') or at.get('portal') or s.floors>4 or s.height>38 or silkroad.region(y,x)
        or at.get('subtype') in ('residential','mixed_use','religious','education','medical','military')):return
    works=s.cls in ('industrial','factory','warehouse','manufacture','works','workshop','hangar')
    if not works and s.cls not in ('barn','farm_auxiliary','stable','cowshed','agricultural','silo','yes','building','power','shed','storage_tank'):return
    kind=use(y,x)
    # Keep the capital's existing architecture outside mapped production sites.
    if not kind and uz.zone(y,x)=='Tashkent':return
    label=str(at.get('industrial') or at.get('product') or '').lower()
    if works and label in ('cotton_gin','cotton','cement','silk','textile','textiles'):
        kind={'cotton_gin':'cotton','textiles':'textile'}.get(label,label)
    if s.cls=='silo':kind='silo'
    if not kind or area<32:return
    _,u,A,B=box(s.ring)
    if B<2.6 or A>225 or A/B>13:return
    if kind in ('silo','tank') and A/B<1.23 and B>=3:
        s.uz_farm='works/'+kind
        return
    if area<.86*4*A*B:return
    # An industrial plot often has plain building=yes outlines. Match a large
    # hall to its planned module only where the two footprints would overlap.
    primary=False
    if kind in ('silk','textile','grain','thermal','cement','cotton') and area>=500 and s.floors<=3:
        module='elevator' if kind=='grain' else kind
        for Y,X,tag,*_ in nearby('equipment',y,x,.0026,.0036):
            if tag!=module:continue
            d=np.array([(X-x)*111195*math.cos(math.radians(y)),(Y-y)*111195])
            dx=max(0.,abs(d@u)-A);dy=max(0.,abs(d@np.array([-u[1],u[0]]))-B)
            # Grain receiving yards also need a few metres for the loading apron.
            apron=5 if tag=='elevator' else 0
            if math.hypot(dx,dy)<min(30.,apron+math.hypot(*SIZES[tag][:2])):
                primary=True
                break
    if kind in ('silk','textile') and A>9 and B>4 and (works or primary):
        s.uz_farm=kind
        return
    if kind=='pump' and A>=5 and B>=3:module='pump'
    elif kind=='farm' and A>24 and B>5 and (works or s.cls in ('barn','farm_auxiliary','stable','cowshed','agricultural')):
        module='collective'
    elif kind=='thermal' and primary and A>=20 and B>=9 and A/B<6 and s.cls!='warehouse':module='thermal'
    elif kind=='cotton' and A>=12 and B>=6 and (works or primary) and s.cls!='warehouse':module='cotton'
    elif kind=='grain' and A>=17 and B>=8 and A/B<5 and (works or primary) and s.cls!='warehouse':module='elevator'
    elif kind=='cement' and A>=16 and B>=9 and (works or primary) and s.cls!='warehouse':module='cement'
    elif kind in ('gas','refinery','thermal','grain','cotton','bales','depot','mine') and works and A>=12 and B>=5:
        module='barn' if s.cls=='warehouse' else 'factory'
    else:return
    s.uz_farm='works/'+module

def render(m,s,box,lo,hi,lite,mats,tok):
    c,u,A,B=box(s.ring)
    kind=s.uz_farm.split('/')[1]
    h=max(s.height,min(SIZES[kind][2],B*2.8),5.)+hi-lo
    if kind=='thermal':h=55.+hi-lo
    draw(m,mats,kind,c,u,lo,int(s.seed*1000000007),lite,tok,size=(A*.97,B*.97,h))

def draw(m,mats,kind,c,u,g,k,lite=False,tok=None,length=0,dz=0,size=None):
    if kind in ('silk','textile'):
        import ferganaart
        from types import SimpleNamespace
        A,B,H=SIZES[kind]
        s=SimpleNamespace(uz_farm=kind,uz_hall=(c,u,A,B-1.2),height=H-2,seed=(k%1000000007)/1000000007)
        return ferganaart.model(m,s,None,g,g,lite,mats,tok)
    if kind=='pumpjack':kind='jack'
    if kind in tj.SIZES:return tj.draw(m,mats,kind,c,u,g,k,lite,tok,length,dz,size)
    if kind in WIDTH:size=(length/2,WIDTH[kind],2.6 if kind=='gaspipe' else .63)
    def kit(a,box,tube,silo,*args):
        shape(a,box,tube,silo,*args)
        if size and kind=='thermal':
            for i,(p,t,col) in enumerate(a.faces):
                a.faces[i]=(np.asarray(p,float)*np.divide(size,SIZES[kind]),t,col)
        if dz and kind in WIDTH:
            for i,(p,t,col) in enumerate(a.faces):
                p=np.asarray(p,float);p[:,2]+=p[:,0]*dz/length
                a.faces[i]=(p,t,col)
    oil.draw(m,mats,kind,c,u,g,k,lite,tok,size=SIZES[kind] if kind=="thermal" else size or SIZES[kind],custom=kit)

def shape(a,box,tube,silo,kind,A,B,H,k,lite,solid,paint,metal):
    if kind=='gaspipe':
        count=max(1,math.ceil(A/3.8))
        for i in range(count):
            x=A*(2*(i+.5)/count-1)
            box(x-.19,x+.19,-.22,.22,-.65,1.45,8,1)
            box(x-.23,x+.23,-.64,.64,1.41,1.58,0)
        tube((-A,0,1.94),(A,0,1.94),.435,4,6 if lite else 10)
        if not lite:
            tube((-A,0,1.94),(-A+.14,0,1.94),.48,0,10)
            for x in (-A,A):silo_cap(a,x,1.94,.435)
        return
    if kind in ('canal','widecanal'):
        # Shallow raised trapezoidal flume, anchored below the terrain at each side.
        for side in (-1,1):
            edge=sorted([side*B,side*(B-.27)])
            box(-A,A,*edge,-.52,.49,2,1)
            if not solid:box(-A,A,edge[0]-.025,edge[1]+.025,.49,.57,5,1)
            Y=side*(B-.27)
            pts=[(-A,Y*.62,.09),(A,Y*.62,.09),(A,Y,.47),(-A,Y,.47)]
            a.q(pts if side>0 else pts[::-1],1,2)
        box(-A,A,-(B-.27)*.65,(B-.27)*.65,-.46,.115,6)
        if not solid:
            for x in (-A*.52,A*.52):
                for side in (-1,1):
                    y=side*(B-.14)
                    box(x-.028,x+.028,y-.15,y+.15,.57,.579,1)
        return
    if kind=='solar':
        for i in range(5):
            y=(i-2)*6.05
            if solid:
                box(-A,A,y-1.94,y+1.94,.72,2.72,10)
                for x in (-12,-4,4,12):box(x-.13,x+.13,y-.13,y+.13,-.5,1.82,0)
                continue
            def sheet(x,X,b,t,col,lift=0):
                def pt(x,d):return (x,y+d,1.84+.46*d+lift)
                a.q([pt(x,b),pt(X,b),pt(X,t),pt(x,t)],7,col)
            sheet(-A,A,-1.95,1.95,10 if k%3 else 0)
            sheet(-A,A,1.95,-1.95,8,-.025)
            for x in (-12,-4,4,12):box(x-.068,x+.068,y-.072,y+.072,-.5,1.84,8)
            if not lite:
                for x in range(-16,17,2):sheet(x-.025,x+.025,-1.95,1.95,2,.029)
                for d in (-1.92,0,1.92):sheet(-A,A,d-.03,d+.03,2,.038)
                tube((-A,y-1.95,.91),(A,y-1.95,.91),.068,2)
        return
    if kind=='pit':
        # Raised benches give the appearance of an open cut without moving the
        # terrain mesh. Keep a clear view over the lower lip on the haul side.
        n=16 if lite else 24
        angles=np.arange(n)*math.tau/n
        r=.94+.04*np.sin(3*angles+k%7)+.02*np.cos(5*angles)
        xy=np.column_stack((A*r*np.cos(angles),B*r*np.sin(angles)))
        def ring(f,z):
            return np.column_stack((xy*f,[z if f<=.24 else z*(.74+.26*math.sin(t)) for t in angles]))
        def join(p,q,col,tex):
            for i in range(n):a.q([p[i-1],p[i],q[i],q[i-1]],tex,col)
        last=ring(1,-1.8)
        for f,z,col in ((.91,6,13),(.84,10,11),(.79,10,2),(.74,8,1),(.68,8,11),
                        (.63,6,13),(.56,6,2),(.51,4,1),(.44,4,11),(.38,2,13),(.31,2,2),(.24,.34,0)):
            nxt=ring(f,z)
            join(last,nxt,col,1 if col in (1,13) else 7)
            last=nxt
        oil.lid(a,xy*.24,.34,0)
        return
    if kind=='truck':
        box(-4.8,5.,-2.65,2.65,1.,2.13,4)
        box(-5.35,-2.46,-2.64,2.64,2.13,3.48,4,0)
        box(-4.97,-2.65,-2.46,.08,3.48,4.92,0,4)
        box(-5.1,-2.49,-2.65,.19,4.92,5.15,4)
        box(-2.43,5.37,-3,3,2.13,2.61,4)
        box(-2.47,-2.,-3,3,2.6,5.2,4)
        for side in (-1,1):
            y=side*2.88
            box(-2.38,5.34,y-.12,y+.12,2.61,4.67,4,0)
            for x in (-3.6,1.1,3.85):
                tube((x,side*1.85,1.21),(x,side*3.17,1.21),1.36,12,10)
                if not solid:
                    for Y,R,col in [(3.17,1.36,12),(3.19,.73,4)]:
                        wheel=oil.ring(np.array([x,1.21]),np.array([1.,0.]),R,10)
                        for i in range(10):
                            pts=[(X,side*Y,Z) for X,Z in (wheel[i-1],wheel[i],(wheel[i]+[x,1.21])*.5,(wheel[i-1]+[x,1.21])*.5)]
                            a.q(pts if side<0 else pts[::-1],7,col)
                    box(x-.42,x+.42,min(side*3.1,side*3.22),max(side*3.1,side*3.22),.79,1.63,0)
        return
    if kind=='gaswell':
        box(-3.6,3.6,-2.7,2.7,-.58,.22,2,1)
        silo(0,0,.36,4.22,6,7,.22)
        for z in (.61,1.11,1.94,3.05,3.96):silo(0,0,.56,z+.15,4,7,z)
        for side in (-1,1):
            x=side*2.86
            tube((0,0,2.62),(x,0,2.62),.24,6,8)
            tube((x,0,2.62),(x,0,.2),.24,4,8)
            tube((x*.52,0,2.62),(x*.52,0,3.17),.1,0)
            silo(x*.52,0,.43,3.26,3,7,3.17)
        return
    if kind=='gas':
        box(-A,A,-B,B,-.65,.25,2,1)
        for i in range(4):
            x=-13+i*8.6;h=H-i%3*4
            silo(x,4,2.24,h-1,5,1,.25)
            silo(x,4,2.24,h,2,7,h-1,.9)
            for z in (4.,h-3.):
                silo(x,4,2.54,z+.3,4,7,z)
            tube((x,1.5,h-.8),(x,1.5,2.),.24,8,6)
            tube((x,1.5,2.),(x,-4,2.),.24,4,6)
            if not lite and not solid:
                for z in np.arange(6,h-4,3.5):silo(x,4,2.32,z+.16,8,7,z)
        for y in (-7.,-4.):
            tube((-17,y,2),(17,y,2),.49,4 if y==-4 else 8,8)
            for x in range(-16,17,8):box(x-.2,x+.2,y-.61,y+.61,.25,1.69,0)
        for x in (-17,17):tube((x,-4,2),(x,-7,2),.49,8,8)
        return
    if kind=='thermal':
        box(-A,A,-B,4,-.9,17,2,1)
        box(-A,A,-B-.15,4.15,17,18,6,0)
        box(-A*.82,A*.82,-5,9,18,23,8,0)
        box(-A*.82,A*.82,3.9,9,-.52,18,8,0)
        for x in (-15.,15.):
            for i in range(7):
                silo(x,12,2.58-.155*i,7.8*(i+1),3 if i%2==0 else 5,1,7.8*i if i else -.75,2.425-.155*i)
            silo(x,12,1.54,54.91,12,7,54.6)
        if solid:return
        for x in range(-24,25,4):
            box(x-1.6,x+1.6,-B-.1,-B,4,15.35,10,4)
            box(x-1.62,x+1.62,-B-.16,-B-.1,8,8.36,2)
        for x in range(-18,19,6):box(x-1.61,x+1.61,-5.09,-5.,18,22,5,4)
        return
    raise ValueError(kind)

def silo_cap(a,x,z,r):
    loop=oil.ring(np.array([0.,z]),np.array([1.,0.]),r,10)
    for i,p in enumerate(loop):
        pts=[(x,y,Z) for y,Z in (p,(p+loop[(i+1)%10])/2,(0,z),(p+loop[i-1])/2)]
        a.q(pts if x>0 else pts[::-1],7,4)

def apply(bld,frame,box,lines,near,rings,props,park,access,ground,bands,wells,sea,turbines):
    import azoil,uzguides
    if not uzguides.interior(frame,box):return bld,[]
    profile=sys.modules[__name__]
    def bounds(rows):
        return [np.array([[r[0],r[1]],[r[3],r[4]]]) for r in rows if len(r)>=6]
    boxes=bld[1] if bld else []
    planned,_=azoil.prepare(frame,box,lines,near,list(rings)+bounds(boxes),props,park,
                           access,ground,bands,wells,sea,profile)
    jobs=list(kz.filter_jobs(planned,props,turbines or ()))
    # Retry with fewer jobs if the exporter vertex budget is exceeded.
    while jobs:
        result=azoil.attach(bld,jobs,box,wells,[],profile)
        if result is not bld:return result,bounds(result[1][len(boxes):])
        if bld and len(bld[0])>=azoil.roads.BLD_PARTS_MAX:break
        jobs=jobs[:len(jobs)//2]
    return bld,[]
