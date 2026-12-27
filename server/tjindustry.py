"""Tajik industrial land, buildings and hydroelectric corridors."""
from pathlib import Path
from functools import lru_cache
import gzip,json,math,sys
import numpy as np
import azoilart as oil,kzindustry as kz,tajikistan as tj
CC='TJ'
SIZES=dict(kz.SIZES,hydro=(24,10,19),potline=(38,10,14),cement=(22,12,36),
           cotton=(18,10,12),bales=(7,4,4),pump=(6,4,7),machinery=(14,6,7),
           heap=(9,6,5),crusher=(15,7,13),pylon=(4,6,42),dam=(5,2,8))

@lru_cache(1)
def data():
    return json.loads(gzip.decompress((Path(__file__).parent/'data/tj_industry.bin').read_bytes()))

@lru_cache(2)
def records(layer):
    rows=data()[layer]
    return rows,np.array([r[0] for r in rows])

def nearby(layer,y,x,dy,dx):
    rows,ys=records(layer)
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

def building(s,at,area,box,y,x):
    y,x=at.get('_tj_xy',(y,x))
    if (not tj.zone(y,x) or s.tj_form or s.tj_north or s.pam_use or s.deck or s.min_h or s.fr_house
        or at.get('_piece') or at.get('_holes') or at.get('portal') or s.tj_residential or s.floors>4):return ''
    _,_,A,B=box
    if A<5 or B<3 or A>450 or abs(area)/(4*A*B)<.88 or s.height>24:return ''
    kind=use(y,x)
    # TALCO's long parallel potrooms are far longer than normal workshop modules.
    if kind=='potline' and s.cls in ('industrial','factory','manufacture','yes','building') and 20<=A and 6<=B<=35 and 2.45<=A/B<39:
        return 'potline'
    if A>175 or A/B>12:return ''
    if s.cls in ('barn','cowshed','farm_auxiliary','agricultural','stable'):
        return 'collective' if A>21 or s.cls=='cowshed' else 'machinery' if s.seed<.55 else 'barn'
    works=s.cls in ('industrial','factory','works','warehouse','manufacture','workshop','hangar')
    if not works and s.cls not in ('yes','building','power','generator','ruins','shed'):return ''
    if s.cls=='ruins':return 'ruin' if kind and A>=12 and B>=5 else ''
    if kind=='farm' and (works or s.cls=='shed' or A>=14):return 'collective' if A>22 else 'machinery'
    if kind=='pump':return 'pump'
    if A<8 or B<4:return ''
    if kind=='ruin' and A>=12 and B>=5:return 'ruin'
    if kind=='cotton' and A>=12 and B>=6:return 'cotton'
    if kind=='hydro' and A>=13 and B>=6 and tj.zone(y,x) not in tj.PAMIR:return 'hydro'
    if kind=='cement' and A>=15 and B>=9:return 'cement'
    if works or kind in ('factory','cement','mine','quarry','potline','cotton'):
        return 'factory' if A>13 and B>5 and s.cls!='warehouse' else 'barn'
    return ''

def render(m,s,lo,hi,lite,mats,tok=None):
    import buildings
    c,u,A,B=buildings.oriented_box(s.ring)
    kind=s.tj_industry
    H=max(float(s.height),min(SIZES[kind][2],B*2.9),5.)+hi-lo
    draw(m,mats,kind,c,u,lo,int(s.seed*1000000007),lite,tok,size=(A,B,H))

def draw(m,mats,kind,c,u,g,k,lite=False,tok=None,length=0,dz=0,size=None):
    if kind in kz.SIZES and kind!='ruin':
        return kz.draw(m,mats,kind,c,u,g,k,lite,tok,length,dz,size)
    if kind=='dam':size=(length/2,1.55,8)
    if kind=='pylon':size=(4,6,length)
    def kit(a,box,tube,silo,*args):
        shape(a,box,tube,silo,*args)
        if kind=='dam' and dz:
            for i,(p,t,col) in enumerate(a.faces):
                p=np.array(p,float);p[:,2]+=p[:,0]*(dz/length)
                a.faces[i]=(p,t,col)
    oil.draw(m,mats,kind,c,u,g,k,lite,tok,size=size or SIZES[kind],custom=kit)

def shape(a,box,tube,silo,kind,A,B,H,k,lite,solid,paint,metal):
    def taper(x,y,w,d,W,D,z,Z,col,t=1):
        def ring(w,d):return oil.rectangle(np.array([x,y]),np.array([1.,0.]),w,d)
        oil.band(a,ring(w,d),z,ring(W,D),Z,t,col)
        oil.lid(a,ring(W,D),Z,col)
    def hall(x,y,w,d,h,col=2):
        box(x-w,x+w,y-d,y+d,-.55,h*.82,col,1)
        taper(x,y,w,d,w,.13*d,h*.82,h,metal,0)
    def panes(w,y,z,Z,count):
        if solid:return
        N=2 if lite else count
        for i in range(N):
            x=w*((2*i+1)/N-1)
            box(x-.87*w/N,x+.87*w/N,y-.052,y+.052,z,Z,7,4)
    if kind=='dam':
        # A battered retaining face with its walkable crest on the road side.
        taper(0,0,A,1.52,A,.72,-10.,.08,2)
        box(-A,A,-.8,.8,.08,.39,8,1)
        if solid:return
        for s in (-1,1):
            box(-A,A,.57*s-.06,.57*s+.06,1.24,1.34,4)
            for x in (-A*.92,0.,A*.92):
                box(x-.065,x+.065,.57*s-.068,.57*s+.068,.38,1.27,0)
            # Match the incline of the concrete apron so the gate remains visible.
            def face(x,z):return (x,s*(.743+(.08-z)*.80/10.08),z)
            a.q([face(s*.65*A,-8.9),face(-s*.65*A,-8.9),face(-s*.65*A,-1.15),face(s*.65*A,-1.15)],0,10)
            if not lite:
                for z in (-7.4,-5.4,-3.4,-1.4):
                    tube(face(-A*.65,z),face(A*.65,z),.095,0)
        for x in (-A+.23,A-.23):box(x-.2,x+.2,-1.51,1.51,-9.9,.13,13,1)
        if k%5 in (1,2) and A>2.8:
            # Paired sluice controls and a yellow service gantry over the gate.
            for x in (-.76*A,.76*A):
                box(x-.22,x+.22,-.63,.63,.31,3.52,2,1)
                box(x-.32,x+.32,-.71,.71,3.43,3.71,10)
            box(-.93*A,.93*A,-.32,.32,3.69,4.03,4)
            box(-.44,.44,-.46,.46,3.12,3.69,0)
            if not lite:
                for x in (-.27,.27):tube((x,0,.4),(x,0,3.12),.048,12)
        if k%5==0:
            box(-.83,.83,-.65,.65,.36,2.22,5,1)
            box(-.91,.91,-.73,.73,2.22,2.43,10)
            for y in (-.67,.67):panes(.78,y,1.31,2,2)
        return
    if kind=='pylon':
        # Match each native insulator tip to the original scaled transmission span.
        import powerlines
        scale=H/powerlines.PYLON_H
        if solid:
            for s in (-1,1):
                for t in (-1,1):box(2.75*s-.33,2.75*s+.33,2.75*t-.33,2.75*t+.33,-2.,1.3,2)
            return
        corners=((-1,-1),(1,-1),(1,1),(-1,1))
        levels=[(-2.,2.95),(1.,2.75),(8.*scale,1.9),(15.*scale,1.32),(22.*scale,.96),(28.*scale,.74),(37.*scale,.14)]
        def pt(i,j):
            z,r=levels[j];x,y=corners[i%4];return x*r,y*r,z
        for i in range(4):
            x,y,_=pt(i,1)
            box(x-.48,x+.48,y-.48,y+.48,-2.3,.9,2,1)
            for j in range(len(levels)-1):
                tube(pt(i,j),pt(i,j+1),.165,0)
                tube(pt(i,j+1),pt(i+1,j+1),.09,8)
                tube(pt(i,j),pt(i+1,j+1),.088,8)
                if not lite:tube(pt(i+1,j),pt(i,j+1),.088,0)
        for lateral,z,*_ in powerlines.ARMS:
            y=lateral*scale;z*=scale
            tube((0,0,z+1.8),(0,y,z+1.8),.19,0)
            tube((0,0,z+3.55),(0,y,z+1.8),.13,8)
            tube((0,y,z),(0,y,z+1.8),.105,6)
            if not lite:
                for j in range(4):
                    t=z+.22+j*.38;tube((0,y,t),(0,y,t+.13),.18,5,6)
        return
    if kind=='ruin':
        for i in range(8):
            x=A*(i/3.5-1)*.95
            for y in (-B*.91,B*.91):
                box(x-.21,x+.21,y-.21,y+.21,-.65,H*.78,13,1)
                if i not in (2,5):tube((x,y,H*.77),(x,0,H*.96),.22,9)
                if i<7 and (y>0 or i in (0,5,6)):
                    box(x,x+A*1.9/7,y-.14,y+.14,-.55,H*(.2+.07*((i*3+k)%7)),1,1)
        tube((-A*.5,-B*.86,.27),(.1*A,-B*.86,H*.75),.29,8)
        return
    if kind=='heap':
        for x,y,r,col in [(-.35*A,-.17*B,.58,1),(.45*A,.14*B,.51,8)]:
            taper(x,y,A*r,B*r*1.45,A*r*.23,B*r*.18,-.56,H*r*1.67,col,13)
        return
    if kind=='crusher':
        box(-A,-A*.46,-.67*B,.67*B,-.51,H*.47,metal,0)
        taper(-A*.73,0,A*.15,B*.34,A*.26,B*.65,H*.47,H*.68,3,0)
        for s in (-1,1):
            for x in (.32*A,.84*A):box(x-.18,x+.18,s*2-.18,s*2+.18,-.6,H*.8,0)
            tube((-.58*A,1.3*s,H*.54),(.63*A,1.3*s,H*.9),.16,4)
        tube((-.58*A,0,H*.54),(.63*A,0,H*.9),1.28,0)
        box(.28*A,.94*A,-2.36,2.36,H*.76,H,paint,0)
        return
    if kind=='cement':
        for i in (-1,0,1):
            x=.45*A+i*.34*A;r=min(.16*A,.38*B)
            silo(x,.38*B,r,.72*H,5,1)
            silo(x,.38*B,r*1.02,H*.75,paint,0,H*.72,r*.35)
        box(-A,-.53*A,-B*.53,B*.59,-.8,H*.91,13,1)
        box(-.99*A,-.54*A,-B*.56,B*.61,H*.91,H,metal,0)
        box(-.61*A,.81*A,.29*B,.47*B,H*.751,H*.793,8,0)
        for h in (.22,.43,.65,.88):
            box(-A,-.5*A,-B*.59,B*.63,H*h,H*h+.25,4)
        kiln=min(1.85,.19*B)
        tube((-.72*A,-B*.71,3.),(.73*A,-B*.71,4.4),kiln,1,10)
        for x in (-.4*A,.37*A):box(x-.51,x+.51,-B*.9,-B*.53,-.43,3.4,2)
        return
    if kind=='bales':
        for i in range(5):
            for j in range(2):
                x=(i-2)*2.64;y=(j-.5)*3.6
                h=1.54+1.53*((i+j+k)%3!=0)
                box(x-1.24,x+1.24,y-1.66,y+1.66,-.25,h,5,1)
                if not lite:
                    for s in (-1,1):box(x+s*.67-.044,x+s*.67+.044,y-1.69,y+1.69,0,h+.026,1)
        return
    if kind=='machinery':
        box(-A,A,B*.87,B,-.68,H*.75,metal,0)
        taper(0,0,A,B,A,.08*B,H*.75,H,paint,0)
        N=max(3,min(10,int(A/3.25)))
        for i in range(N+1):
            x=(A-.11)*(2*i/N-1)
            box(x-.105,x+.105,-.95*B,-.85*B,-.55,H*.77,0)
            if i==N:continue
            X=x+2*(A-.11)/N
            if (k+i)%3==1:box(x,X,-B*.86,-B*.81,-.35,H*.75,8,5)
            elif solid:
                c=(X+x)*.5
                box(c-.92,c+.92,-2.,1.76,.05,2.42,0)
            elif not lite:
                # Park a compact tractor well behind the opening.
                c=(X+x)*.5
                box(c-.74,c+.74,-2.04,1.65,.52,1.39,paint,0)
                box(c-.82,c+.82,0.,1.69,1.39,2.53,7,4)
                box(c-.93,c+.93,-.15,1.81,2.53,2.71,paint)
                for side in (-1,1):
                    for y,r in ((1.1,.86),(-1.58,.55)):
                        tube((c+side*.64,y,r),(c+side*1.08,y,r),r,12,8)
                        box(c+side*.84-.22,c+side*.84+.22,y-.37,y+.37,.18,1.02,0)
        return
    if kind=='pump':
        hall(-.19*A,.12*B,.79*A,.82*B,H*.94,5)
        panes(.58*A,-.70*B,H*.39,H*.66,4)
        box(-.92*A,-.67*A,-.72*B,-.69*B,-.08,H*.55,10,5)
        box(-.94*A,-.65*A,-.91*B,-.69*B,H*.56,H*.60,10)
        for j in (-1,1):
            y=B*j*.43
            tube((.59*A,y,1.49),(.88*A,y,1.49),.39,10,8)
            tube((.88*A,y,-.45),(.88*A,y,1.49),.39,10,8)
            tube((.72*A,y,1.49),(.72*A,y,2.23),.096,0)
            silo(.72*A,y,.36,2.28,3,7,2.19)
        return
    if kind in ('potline','hydro','cotton'):
        hydro=kind=='hydro'
        top=.83*H if hydro else .75*H
        hall(0,0,A*.985,B*.98,top,5 if hydro else 2)
        count=max(4,min(48 if not lite else 10,round(A/3.6)))
        for s in (-1,1):
            y=s*.98*B
            panes(.95*A,y,.23*top,.73*top,count)
            if not solid:
                for x in np.linspace(-A*.96,A*.96,count+1):
                    box(x-.14,x+.14,y-.15,y+.15,-.46,top*.81,8 if not hydro else 5,1)
                for x in np.linspace(-A*.75,A*.75,round(A/55)+1) if A>55 else [0.]:
                    door=min(5.,.29*A)
                    box(x-door,x+door,y-.21,y+.21,.025,.42*top,10 if hydro else paint,5)
        if hydro:
            for x in (-.72*A,-.24*A,.24*A,.72*A):
                box(x-1.23,x+1.23,-B*.8,B*.8,top*.91,H,10,0)
            box(-A*.97,A*.97,-.29*B,.29*B,.94*H,H,4,0)
        if kind=='potline':
            box(-.94*A,.94*A,-.2*B,.2*B,.94*top,H*.89,8,0)
            box(-.96*A,.96*A,-.23*B,.23*B,H*.89,H*.93,13,1)
            for x in np.linspace(-.83*A,.83*A,min(count,20)):
                if not lite:
                    for side in (-1,1):
                        tube((x,side*.75*B,.79*top),(x,side*.16*B,.94*top),.27,8)
                silo(x,0,.46,H,0,0,H*.93)
        if kind=='cotton':
            for x in (-.65*A,0.,.65*A):
                silo(x,0,1.42,.98*H,paint,0,top*.87,.65)
                tube((x,0,H*.93),(x,0,H),.34,0)
            tube((-.84*A,0,H*.97),(.84*A,0,H*.97),.34,2,6)
        return
    raise ValueError(kind)

def crests(frame,box,lines,rings,props,obstacles,ground,bands):
    """Trace matched dam-top roads, preserving access at every crossing."""
    import azinfra,exitsigns as ex,furniture
    x,y,X,Y=box
    la,lo,_=frame.enu_to_geodetic((x+X)*.5,(y+Y)*.5,0.)
    jobs=[];free=None
    for key,path in data()['crests']:
        if abs(path[0][0]-la)>.026 or abs(path[0][1]-lo)>.035:continue
        if free is None:free=azinfra.clearance(lines,rings,props,obstacles,bands)
        p=np.column_stack(frame.geodetic_to_enu(*np.array(path).T,0.)[:2])
        for j,(a,b) in enumerate(zip(p,p[1:])):
            length=np.linalg.norm(b-a)
            if length<4:continue
            count=math.ceil(length/10);w=length/count;u=(b-a)/length
            for i in range(count):
                mid=a+u*(i+.5)*w
                if not (x-20<mid[0]<X+20 and y-20<mid[1]<Y+20):continue
                hit=ex._nearest(mid,lines)
                if not hit or hit[0]>9 or abs(hit[7]@u)<.95 or hit[2].link:continue
                _,_,sp,_,_,_,q,d=hit
                if getattr(sp,'tunnel',False):continue
                for side in (-1,1):
                    c=q+side*np.array([-d[1],d[0]])*(sp.width/2+2.12)
                    if not furniture._owns(box,*c):continue
                    samples=c+np.linspace(-w/2,w/2,7)[:,None]*d
                    if not all(free(p,1.64) for p in samples):continue
                    if not tj.inside(*frame.enu_to_geodetic(*samples.T,0.)[:2]):continue
                    z=ground(samples-(c-q))
                    if not np.isfinite(z).all() or np.ptp(z)>1.5:continue
                    if any(np.linalg.norm(c-r[1])<(w+r[5])*.5-.24 for r in jobs):continue
                    jobs.append(('dam',c,d,float((z[0]+z[-1])/2),key+j+i,w,float(z[-1]-z[0])))
                    if len(jobs)>=64:return jobs
    return jobs

def towers(frame,box,props,region=tj):
    import powerlines,furniture
    jobs=[];replace=set()
    for i,p in enumerate(props):
        if p[0]!=powerlines.G_PYLON or len(p)<7 or not furniture._owns(box,*p[1:3]):continue
        c=np.array(p[1:3]);g,yaw,_,h=p[3:7]
        if not (np.isfinite([g,yaw,h]).all() and 30<=h<=64):continue
        corners=c+np.array([[-9.,-9.],[9.,9.],[-9.,9.],[9.,-9.]])
        if not region.inside(*frame.enu_to_geodetic(*corners.T,0.)[:2]):continue
        u=np.array([math.cos(math.radians(yaw)),math.sin(math.radians(yaw))])
        jobs.append(('pylon',c,u,g,i,h,0.))
        replace.add(i)
        if len(jobs)>=12:break
    return jobs,replace

def apply(bld,frame,box,lines,near,rings,props,park,access,ground,bands,wells,sea,wires,turbines):
    import azoil
    profile=sys.modules[__name__]
    kz.bundle(frame,wires,CC)
    equipment,_=azoil.prepare(frame,box,lines,near,rings,props,park,access,ground,bands,wells,sea,profile)
    jobs=list(kz.filter_jobs(equipment,props,turbines or ()))
    dams=crests(frame,box,near,rings,props,access,ground,bands)
    jobs=[j for j in jobs if not any(np.linalg.norm(j[1]-r[1])<math.hypot(*SIZES[j[0]][:2])+6 for r in dams)]
    pylons,replace=towers(frame,box,props)
    # All jobs are already cleared. Keep native pylons if the tile has no mesh slot.
    result=azoil.attach(bld,pylons+dams+jobs,box,wells,[],profile)
    if replace and result is not bld:
        props[:]=[r for i,r in enumerate(props) if i not in replace]
    return result
