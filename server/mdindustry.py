"""Moldovan production sites and farm compounds. Dimensions are half-width, half-depth and full height."""
from functools import lru_cache
from pathlib import Path
import sys,gzip,json,math
import numpy as np
import uzindustry as shared,azoilart as oil,moldova
CC='MD'
region=moldova
SIZES={k:shared.SIZES[k] for k in ('factory','barn','collective','machinery','ruin','elevator','silo','silos',
      'grid','pylon','thermal','cooling','stack','hydro','crusher','crane','containers','tank')}
SIZES.update(terminal=(10,10,22),winery=(20,11,12),vats=(8,4,9),cannery=(21,10,12),sugar=(23,13,29),
             limestone=(11,7,6),freight=(13,5,7),warehouse=(19,9,10),cases=(4,3,4),
             gantry=(9,4,15),loader=(12,4,15),intake=(8,4,9),press=(6,4,6))
WIDTH={}

@lru_cache(1)
def data():
    return json.loads(gzip.decompress((Path(__file__).parent/'data/md_industry.bin').read_bytes()))

@lru_cache(3)
def records(layer):
    rows=data()[layer]
    return rows,np.array([r[0] for r in rows])

def nearby(layer,y,x,dy,dx):
    rows,ys=records(layer)
    lo,hi=np.searchsorted(ys,[y-dy,y+dy])
    return [r for r in rows[lo:hi] if abs(r[1]-x)<dx]

@lru_cache(1)
def zones():
    out={}
    for kind,key,shell,holes in data()['areas']:
        p=np.asarray(shell);x,y=p.min(0);X,Y=p.max(0)
        region=(kind,p,[np.asarray(h) for h in holes])
        for i in range(int(y*100),int(Y*100)+1):
            for j in range(int(x*100),int(X*100)+1):
                out.setdefault((i,j),[]).append(region)
    return out

def use(y,x):
    import rusigns
    hits=nearby('sites',y,x,.000057,.000081)
    site=min(hits,key=lambda r:(r[0]-y)**2+(.69*(r[1]-x))**2)[2] if hits else ''
    if site and site not in ('works','warehouse','farm'):return site
    for kind,p,holes in zones().get((int(y*100),int(x*100)),()):
        if rusigns.in_ring((x,y),p) and not any(rusigns.in_ring((x,y),h) for h in holes):return kind
    return site

WORKS={'industrial','factory','workshop','production','manufacture','works','industrial_building','warehouse','hangar','winery','wine_production'}
AG={'barn','farm_auxiliary','cowshed','stable','machinery_shed','agricultural','livestock','farm_building'}

def assign(s,attrs,area,box,y,x):
    if (not moldova.zone(y,x) or s.md_culture or s.md_form or s.south_form or s.dn_form not in (None,'','works')
        or s.north_form not in (None,'','mill','hall','workshop','depot') or s.min_h or s.deck or s.portal
        or s.holes or s.fr_house or s.steeple or attrs.get('religion') or attrs.get('portal') or attrs.get('_piece')
        or attrs.get('subtype') in ('residential','mixed_use','medical','education','commercial','religious','military')
        or s.height>62 or area<20):return
    cls=s.cls
    if cls not in WORKS|AG|{'yes','building','shed','silo','storage_tank','ruins','abandoned',None,''}:return
    kind=use(y,x)
    if cls=='silo':kind='silo'
    if kind=='silo' and 45.465<y<45.478 and 28.19<x<28.22 and area>=340:kind='terminal'
    if cls in ('winery','wine_production') or attrs.get('craft')=='winery':kind='wine'
    if cls in AG:kind='farm'
    if cls in WORKS and not kind:kind='works'
    if cls=='warehouse' and kind not in ('abandoned','freight','silo','tank','terminal'):kind='warehouse'
    if not kind:return
    if kind=='warehouse' and s.north_form=='depot':return
    _,_,A,B=box(s.ring)
    if B<2.55 or A>136 or A/B>11:return
    if kind in ('tank','silo','terminal') and A/B<1.24 and area>=.69*4*A*B:model=kind
    elif area<.865*4*A*B or A<7 or B<3.45 or (s.floors or 0)>6:return
    elif kind=='abandoned' and A>=9:model='ruin'
    elif kind=='farm':model='machinery' if cls=='machinery_shed' else 'collective' if A>=22 else 'barn'
    elif kind=='hydro' and A>=11.5 and B>=4.5:model='hydro'
    elif kind=='thermal' and area>3900 and A>=22 and B>=10 and A/B<4.5:model='thermal'
    elif kind in ('wine','grain','sugar','food','hydro','thermal') and A>=12 and B>=6 and A/B<5:
        model={'wine':'winery','grain':'elevator','sugar':'sugar','food':'cannery','hydro':'hydro','thermal':'thermal'}[kind]
        # Keep the tallest equipment to large process halls, not ancillary sheds.
        if kind in ('sugar','thermal','grain') and (A<19 or B<8 or not any(
            j[2]==model and math.hypot((j[0]-y)*111195,(j[1]-x)*76000)<min(50.,A+9.)
            for j in nearby('jobs',y,x,.0005,.00072))):model='factory'
    elif kind in ('warehouse','freight','cargo','portgrain','liquid'):model='warehouse'
    elif kind=='works' and (cls in WORKS or area>=370):
        if s.north_form or s.dn_form:return
        model='factory' if A>=13 and B>=5 else 'warehouse'
    else:return
    s.md_industry=model
    s.md_zone=s.north_form=s.dn_form=''
    s.roof='flat';s.hf=s.shop=False;s.skel=s.eave=s.tank=None

def render(m,s,lo,hi,lite,mats,tok=None):
    import buildings
    c,u,A,B=buildings.oriented_box(s.ring)
    kind=s.md_industry
    h=max(s.height,min(SIZES[kind][2],B*3.),5.)+hi-lo
    draw(m,mats,kind,c,u,lo,int(s.seed*1000000007),lite,tok,size=(A*.965,B*.965,h))

def draw(m,mats,kind,c,u,g,k,lite=False,tok=None,length=0,dz=0,size=None):
    if kind in shared.SIZES:
        return shared.draw(m,mats,kind,c,u,g,k,lite,tok,length,dz,size)
    def model(a,box,tube,silo,*args):
        shape(a,box,tube,silo,*args)
        if size:
            scale=np.divide(size,SIZES[kind])
            for i,(p,t,col) in enumerate(a.faces):
                a.faces[i]=(np.asarray(p,float)*scale,t,col)
    oil.draw(m,mats,kind,c,u,g,k,lite,tok,size=SIZES[kind],custom=model,material="bne_md_industry")

def shape(a,box,tube,silo,kind,A,B,H,k,lite,solid,paint,metal):
    detail=not lite and not solid
    def hall(x,y,w,d,h,roof,skin=0):
        box(x-w,x+w,y-d,y+d,-.6,h,7 if skin else 2,skin)
        box(x-w-.12,x+w+.12,y-d-.12,y+d+.12,h,h+.31,roof)
        if solid:return
        for side in (-1,1):
            Y=y+d*side
            n=max(2,round(w/(4.1 if lite else 2.45)))
            for i in range(n):
                X=x+w*(2*i+1-n)/n
                box(X-w/n+.31,X+w/n-.31,Y-.08,Y+.08,h*.47,h*.82,7,4)
                if detail:
                    u=X-w/n
                    box(u-.14,u+.14,Y-.16,Y+.16,-.4,h,8,1)
            box(x-w,x+w,Y-.125,Y+.125,.01,.58,1,1)
        for X in (x-w,x+w):
            box(X-.09,X+.09,y-d*.42,y+d*.42,-.09,h*.77,paint,5)
    def emblem(x,y,z,r,slot):
        if not solid:
            box(x-r-.1,x+r+.1,y-.18,y+.08,z-r-.1,z+r+.1,5)
            a.panel(x-r,x+r,-y+.202,z-r,z+r,slot,7)
    def vat(x,y,r,h):
        silo(x,y,r,h,metal if solid else 5,1)
        if solid:return
        silo(x,y,r*1.018,h+.45,8,7,h-.11,r*.14)
        if detail:
            for z in (.21,h*.64,h-.28):silo(x,y,r*1.025,z+.09,8,7,z)
            tube((x,y-r-.05,.4),(x,y-r-.05,h-.27),.058,8)
            box(x-.21,x+.21,y-r-.26,y-r,.84,1.23,3)
    def cases(x,y,n):
        box(x-1.05,x+1.05,y-.87,y+.87,-.35,.22,1)
        for i in range(n):
            z=.22+i*.96
            box(x-1,x+1,y-.81,y+.81,z,z+.88,11 if i%2 else 1,0)
            if detail:
                for dx in (-.7,.7):box(x+dx-.05,x+dx+.05,y-.85,y+.85,z,z+.92,0)
                box(x-.98,x+.98,y-.79,y+.79,z+.88,z+.93,(4,3,6)[k%3])
    if kind=='terminal':
        # A tight grain terminal can carry its headhouse and transfer gallery on the silo itself.
        silo(0,0,9.59,15.2,5,0)
        silo(0,0,9.69,18.7,8,7,15.2,1.75)
        box(-9.76,9.76,-1.14,1.14,18.64,20.24,6,0)
        box(-2.26,2.26,-2.23,2.23,18.67,21.83,5,4)
        for x in (-9.39,9.39):
            box(x-.34,x+.34,-.63,.63,2.,18.75,8)
        if not solid:
            for z in (1.,7.,14.8):silo(0,0,9.72,z+.18,8,7,z)
            tube((-8.8,0.,19.),(-8.8,-3.8,7.),.44,4,6)
            emblem(0,-2.26,20.29,1.18,15)
    elif kind=='winery':
        hall(-6,1,13.6,9.6,6.9,9,12)
        # Two long red gables, with raised cellar entry and tiled parapet.
        for y in (-3.8,5.8):
            roof=oil.rectangle(np.array([-6.,y]),np.array([1.,0.]),13.81,4.77)
            top=oil.rectangle(np.array([-6.,y]),np.array([1.,0.]),13.81,.13)
            oil.band(a,roof,7.19,top,9.57,0,9)
            oil.lid(a,top,9.57,9)
        box(-10,-2,-10.6,-7.,-.43,8.,7,13)
        box(-10.25,-1.75,-10.77,-7.,8.,8.4,9)
        if not solid:
            box(-8.46,-3.54,-10.71,-10.6,-.06,4.6,1,5)
            for i in range(9):
                t,T=i*math.pi/9,(i+1)*math.pi/9
                a.q([(-6+r*math.cos(b),-10.8,3.36+r*math.sin(b)) for r,b in
                     [(2.5,t),(2.9,t),(2.9,T),(2.5,T)]],12,7)
        emblem(-6,-10.68,7.15,.87,9)
        for i in range(4):vat(10.7+i%2*5.8,-4.9+9.6*(i//2),2.52,9.7+.52*((k+i)%3))
        if not solid:
            for x in (10.7,16.5):tube((x,-6,7.3),(x,6,7.3),.16,8)
    elif kind=='vats':
        for i in range(4):vat((i-1.5)*3.85,0,1.76,7.8-.47*((k+i)%3))
        if not solid:
            tube((-6.8,-2.12,5.61),(6.8,-2.12,5.61),.12,8)
            for x in (-5.78,-1.93,1.93,5.78):tube((x,-2.12,5.61),(x,-1.45,5.61),.09,8)
    elif kind=='press':
        for x in (-3.9,0,3.9):
            box(x-1.6,x+1.6,-2,2,-.44,1.95,8,1)
            silo(x,0,1.,4.6,2,0,1.95,1.81)
            silo(x,0,1.81,4.92,6,7,4.6)
        tube((-5.5,-2.15,1.),(5.5,-2.15,1.),.31,4,6)
    elif kind=='cannery':
        hall(0,2.8,20.6,6.85,7.45,6,12)
        box(-20.7,20.7,-9.52,-4.,-.55,1.08,8,1)
        box(-20.7,20.7,-9.65,-4.,5.75,6.06,6,0)
        for x in range(-18,19,6):
            box(x-.11,x+.11,-9.36,-9.12,1.,5.76,6)
            if not solid:
                box(x-2.23,x+2.23,-4.28,-4.,1.06,5.39,paint,5)
                for i in (-1,1):box(x+i*2.26-.09,x+i*2.26+.09,-4.43,-4.18,1.1,1.9,4)
        for x in (-15,-7,8):box(x-2.4,x+2.4,1,4.7,7.76,9.53,8,5)
        for x in (-18,-15,-6,6,9,18):
            if not solid:
                box(x-1.2,x+1.2,-8.61,-6.3,1.08,2.49+(x+k)%3*.57,11,0)
                if detail:box(x-1.2,x+1.2,-8.66,-8.62,1.83,2.06,4 if x<0 else 6)
        emblem(0,-4.36,8.48,2.3,10)
    elif kind=='sugar':
        hall(-5,1.5,17.5,10.85,11.9,8,13)
        hall(-9,3.,8.,7.3,18.5,6,12)
        for x in (-13.,-7.):
            for z in (18.81,22.,25.2):
                silo(x,3.,1.72,z+3.2,3 if z==22 else 5,1,z)
        for y in (-7.9,.4,8.47):vat(17.95,y,3.45,15.5)
        for x in (-19,-9,1,9):vat(x,-10.93,1.69,7.11)
        emblem(-9,-9.56,8.52,2.34,14)
        if not solid:
            for z in (6.4,7.75):
                tube((-19,-11.,z),(18.,-11.,z),.31,8,6)
                tube((18.,-11.,z),(18.,10.,z),.31,8,6)
            for x in (-17.,-5.,5.):box(x-.17,x+.17,-11.25,-10.85,-.44,7.9,8)
    elif kind=='warehouse':
        hall(0,0,A-.34,B-.31,7.,paint,13 if k%3 else 0)
        for x in (-12,0,12):
            box(x-3.34,x+3.34,-8.86,-8.59,-.22,5.34,paint,5)
            box(x-3.6,x+3.6,-9,-8.52,5.33,5.68,8)
        box(-16.,16.,-2,2,7.24,9.25,7,4)
        box(-16.1,16.1,-2.23,2.23,9.25,9.58,paint)
    elif kind=='freight':
        box(-12.8,12.8,-4.8,4.8,-.45,1.12,8,1)
        for x in (-11,-4,4,11):box(x-.16,x+.16,-.16,.16,1.,6.23,1)
        box(-12.9,12.9,-4.91,4.91,6.2,6.63,paint,0)
        for i in range(6):
            x=(i-2.5)*3.9
            if (k+i)%4!=0:
                box(x-1.71,x+1.71,-3.92,-.31,1.12,2.52+((i+k)%3)*.94,metal,0)
                if detail:box(x-.8,x+.8,-3.99,-3.91,1.64,1.93,4,6)
    elif kind=='cases':
        for i in range(3):
            for j in range(2):cases((i-1)*2.36,j*2.31-1.14,1+(k+j+i)%3)
    elif kind=='gantry':
        for x in (-7.7,7.7):
            box(x-.86,x+.86,-3.7,3.7,-.45,.97,0)
            for y in (-3.,3.):tube((x,y,.7),(x*.88,y*.39,12.2),.48,4)
        for y in (-1.22,1.22):box(-8.91,8.91,y-.43,y+.43,11.89,13.37,4)
        box(-2.5,2.5,-1.85,1.85,13.36,14.15,8)
        if not solid:
            box(4.32,6.6,-2.41,-1.3,9.71,12.18,7,4)
            for x in (-2.,2.):tube((x,0,13.6),(x,0,6.7),.05,0)
            box(-2.7,2.7,-.76,.76,6.52,6.86,4,6)
            emblem(-5.,-1.69,12.56,.59,15)
    elif kind=='loader':
        for x in (-9.,4.):
            for y in (-1.9,1.9):
                box(x-.25,x+.25,y-.25,y+.25,-.48,12.5,8)
                tube((x,-y,.3),(x,y,10.91),.18,6)
        box(-11.92,11.92,-2.31,2.31,11.67,13.01,5,0)
        box(-11.91,11.91,-2.39,2.39,12.68,13.16,6)
        box(-11.2,-6.78,-2.84,2.84,10.,14.24,7,4)
        tube((10.,0.,12.),(10.,0.,4.8),.54,4,8)
        emblem(-9.,-2.91,12.,1.36,15)
    elif kind=='intake':
        for x in (-7.25,-2.42,2.42,7.25):
            box(x-.63,x+.63,-3.9,3.9,-.65,7.21,2,1)
        for x in (-4.84,0.,4.84):
            box(x-1.82,x+1.82,-.41,.41,-.61,5.9,10,5)
            box(x-.62,x+.62,-.86,.86,7.42,8.66,6)
        box(-8.,8.,-1.71,1.71,7.,7.52,8)
        if not solid:
            for y in (-1.55,1.55):
                for x in range(-7,8,2):box(x-.03,x+.03,y-.03,y+.03,7.45,8.38,4)
                tube((-7.,y,8.38),(7.,y,8.38),.054,4)
    elif kind=='limestone':
        for i in range(5):
            x=(i-2)*4.26;top=3.48+(i+k)%3*.92
            box(x-2.09,x+2.09,-.81,6.1,-.51,top,7,12)
            box(x-2.07,x+2.07,-3.91,-.76,-.47,top*.61,5,12)
            for j in (-1,1):
                if (i+j+k)%4:box(x+j- .93,x+j+.93,-6.71,-4.2,-.36,1.04,2 if j<0 else 5,12)
    else:raise ValueError(kind)

def apply(bld,frame,box,lines,near,rings,props,park,access,ground,bands,wells,sea,wires,turbines,*,fuel=(),items=()):
    import tmindustry
    mid=frame.enu_to_geodetic((box[0]+box[2])/2,(box[1]+box[3])/2,0.)
    # Small border tiles at the port and hydro plants still have per-object checks.
    if not (45.35<mid[0]<48.6 and 26.48<mid[1]<30.28):return bld
    if not moldova.zone(*mid[:2]) and not nearby('jobs',*mid[:2],.002,.003):return bld
    return tmindustry.apply(bld,frame,box,lines,near,rings,props,park,access,ground,bands,wells,sea,wires,turbines,
                            fuel=fuel,items=items,profile=sys.modules[__name__])
