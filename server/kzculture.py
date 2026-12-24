"""Kazakh places of worship, cultural halls and mapped monuments."""
import gzip,json,math
from pathlib import Path
from functools import lru_cache
import numpy as np
import armenia,azculture as az,kazakhstan as kz
from geheritage import prism,rectangle,cross
MAT='bne_kz_culture'
# Parent footprint centres and sizes. Override nested parts only on close matches.
LANDMARKS={'yasawi':(43.2977079,68.2709531,2901,40),
           'grand':(51.0729026,71.4104368,34528,130),
           'hazrat':(51.1254256,71.4721928,8361,77),
           'ascension':(43.2587859,76.9531145,1236,52)}
MOSQUES=('village','azure','twin','metro','hazrat','grand')
TOMBS=('octagon','cupola','portal','yasawi')
HALLS=('club','palace')
CHURCHES=('chapel','orthodox','ascension')
@lru_cache(1)
def data():
    d=json.loads(gzip.decompress((Path(__file__).parent/'data/kz_culture.bin').read_bytes()))
    d['ys']=np.array([row[0] for row in d['sites']])
    return d

def match(lat,lon):
    rows=data()
    return az.match(lat,lon,(rows['sites'],rows['ys']))

def assign(s,at,area,box,y,x):
    if s.min_h or s.fr_house or s.deck or at.get('_piece') or at.get('_holes') or at.get('portal'):return
    cls=s.cls
    if cls not in az.PLAIN+('church','cathedral','chapel','mosque','mausoleum','tomb','monument',
        'museum','civic','community_centre','arts_centre','theatre','cultural','government'):return
    tag=at.get('_kz_site')
    religion=str(at.get('religion') or '').lower()
    denomination=str(at.get('denomination') or '').lower()
    name=str(at.get('name') or '').lower()
    if not tag:
        if cls=='mosque' or (religion=='muslim' and cls in ('religious','place_of_worship')):tag='mosque'
        elif cls in ('mausoleum','tomb') or at.get('tomb')=='mausoleum':tag='tomb'
        elif denomination in ('orthodox','russian_orthodox','eastern_orthodox'):tag='orthodox'
        elif any(w in name for w in ('мәдениет үй','мәдениет сарай','дом культуры','дворец культуры','сельский клуб')):tag='hall'
    if not tag and cls in ('museum','historic','arts_centre') and 43.284<y<43.31 and 68.25<x<68.29:
        tag='silk'
    if not tag:return
    if tag in ('mosque','hazrat','grand') and (religion not in ('','muslim','islam') or cls in ('church','chapel','cathedral')):return
    if tag in ('orthodox','ascension') and (religion not in ('','christian') or denomination not in ('','orthodox','russian_orthodox','eastern_orthodox') or cls=='mosque'):return
    s.kz_zone=s.kz_form=s.kz_local=''
    _,_,A,B=box(s.ring)
    k=armenia.seed(s)
    if B<1.4 or A/B>4.2 or area<.52*4*A*B:return
    if tag in LANDMARKS:
        if not .55*LANDMARKS[tag][2]<area<1.45*LANDMARKS[tag][2]:return
        form=tag
    elif tag=='mosque' and 2.7<=B and A<=95:
        form='village' if B<6 or area<155 else 'metro' if B>15 else ('azure','twin','twin','azure')[k%4]
    elif tag=='orthodox' and 2<=B and A<48:form='chapel' if B<6 else 'orthodox'
    elif tag=='tomb' and A<26:
        form='portal' if 43.24<y<43.36 and 68.18<x<68.36 else TOMBS[k%3]
    elif tag=='silk' and 4<=B and A<=48:form='silk'
    elif tag=='hall' and B>=4 and A<=71:form='club' if A<16 else 'palace'
    else:return
    s.kz_culture=form
    s.roof='flat';s.skel=None;s.hf=False;s.eave=None
    if form in LANDMARKS:s.height=LANDMARKS[form][3]

def eligible(s,lo,hi):
    return s.kz_culture and not (s.portal or s.min_h or s.holes) and hi-lo<=(8 if s.kz_culture in LANDMARKS else 4.5)

class Kit(az.Kit):
    material=MAT

def palette(form,k):
    colors=az.palette(k,'brick' if form in TOMBS else 'stone')
    colors[3]=('11b3bd','137dae','15778f','3367b0','4ab9c8','1e93b5')[k//31%6]
    if form in MOSQUES:colors[0]='fffef7' if form!='azure' else ('ede5cf','fffaf1','d5c4a9')[k%3]
    if form in CHURCHES:
        colors[0]='ffe190' if form=='ascension' else ('fff7da','cc7d5e','c3dfdc')[k%3]
        colors[3]='edb53e' if form=='ascension' or k%2 else '3877a8'
    if form in TOMBS or form=='silk':colors[0]=('daa778','e8bd8e','cf9467')[k%3]
    if form=='yasawi':colors[3]='08a8a9'
    return colors

def portal(a,c,u,w,z0,g,h,depth,solid):
    a.wall(c,u)
    a.box(-w,w,-depth,.1,z0,g+h,2,0,True)
    if solid:return
    a.panel(-w*.86,w*.86,.13,g+.06,g+h*.91,11,4)
    a.panel(-w*.32,w*.32,.17,g,g+h*.42,5,4)
    for side in (-1,1):
        x=side*w*.9
        a.box(x-w*.1,x+w*.1,.11,.34,g,g+h,14,4,True)
    a.box(-w,w,.1,.36,g+.91*h,g+h,9,4,True)

def timurid(a,c,u,A,B,z0,g,solid,trim):
    # Long axis runs towards the entry, transverse axis follows the portal.
    if u[0]<0:u=-u
    v=np.array([-u[1],u[0]])
    az.hall(a,c-u*.1*A,v,B*.92,A*.84,z0,g,15,solid,2,trim)
    portal(a,c+u*.97*A,v,.55*B,z0,g,31,.29*A,solid)
    for side in (-1,1):
        p=c+u*.69*A+v*(side*.78*B)
        az.lathe(a,p,u,10,[(z0,3.3,2,0),(g+14,3.3,2,0),(g+17,3.05,14,4)])
    if solid:return
    for dist,r,z in ((.22,9.1,20.),(-.52,7.25,18.)):
        p=c+u*A*dist
        az.lathe(a,p,u,16,[(g+15,r*1.1,2,0),(g+z,r*1.1,10,4)])
        az.dome(a,p,u,g+z,r,1,trim)
    a.wall(c,-v)
    for j in range(6):
        a.panel(-.9*B+j*.3*B,-.9*B+(j+1)*.3*B,.94*A+.17,g+1,g+13,14,4)

def onion(a,c,u,z,r):
    az.lathe(a,c,u,8 if a.lite else 14,[(z,r*.72,0,0),(z+r,r*.72,0,0),
        (z+1.1*r,.8*r,7,1),(z+1.62*r,r,3,3),(z+2*r,r*.88,3,3),
        (z+2.48*r,.24*r,3,3),(z+2.78*r,.04*r,3,3)])
    for axis in (u,np.array([-u[1],u[0]])):
        cross(a,c,axis,z+2.76*r,.94*r)
        a.box(-.16*r,.16*r,-.04,.04,z+3.54*r,z+3.6*r,7,6,True)

def church(a,c,u,A,B,z0,g,form,solid):
    v=np.array([-u[1],u[0]])
    big=form=='ascension'
    h=16 if big else min(12,1.4*B+1.8)
    az.hall(a,c+u*.17*A,u,A*.8,B*.76,z0,g,h,solid,0,1)
    r=min(B*.41,A*.24)
    bell=c-u*(A-r*1.2)
    top=g+(34 if big else h*1.39)
    prism(a,rectangle(bell,u,r,r),z0,top,0)
    if solid:return
    for axis in (u,-u,v,-v):
        a.wall(bell,axis)
        a.panel(-.63*r,.63*r,r+.04,top-2.3*r,top-.23*r,4,4)
        a.box(-r-.17,r+.17,r-.02,r+.2,top-.23*r,top,7,1,True)
    onion(a,bell,u,top,r*.82)
    mid=c+.2*A*u
    onion(a,mid,u,g+h,B*.47)
    if form!='chapel':
        for i in (-1,1):
            for j in (-1,1):onion(a,mid+i*.49*A*u+j*.55*B*v,u,g+h,B*.18)

def mosque(a,c,u,A,B,z0,g,form,solid,trim):
    grand=form=='grand'
    large=form in ('grand','hazrat','metro')
    if grand and u[0]<0:u=-u
    v=np.array([-u[1],u[0]])
    R=min(B*.13,3.5)
    width=A-2.72*R;depth=B*.78
    h=31 if grand else 23 if form=='hazrat' else min(20,max(4.2,B*1.1))
    mid=c
    if grand:
        # Preserve the open forecourt between the prayer hall and the entrance wing.
        width=.46*A;mid=c-u*A*.45
        for side in (-1,1):
            az.hall(a,c+u*A*.49+side*v*B*.77,u,A*.47,.12*B,z0,g,11,solid,0,trim)
        az.hall(a,c+u*A*.895,v,.65*B,A*.065,z0,g,12,solid,0,trim)
    az.hall(a,mid,u,width,depth,z0,g,h,solid,0,trim,entry=True)
    if large:portal(a,mid-v*(depth+min(.13*B,4)),u,min(width*.33,h*.45),z0,g,h*1.21,min(.13*B,4),solid)
    count=4 if large else 2 if form=='twin' else 1
    height=130 if grand else 77 if form=='hazrat' else h*(3.4 if large else 2.57)
    for i in range(count):
        p=c+u*(A-1.4*R)*(-1 if i%2==0 else 1)+v*(B-1.4*R)*(-1 if i<2 else 1)
        az.spire(a,p,u,z0,g,height,R,trim,large)
    if solid:return
    size=min(width,depth)
    az.dome(a,mid,u,g+h,size*(.58 if large else .72),1 if form=='azure' else 0,trim)
    if large or form=='twin':
        for side in (-1,1):
            for end in (-1,1):
                az.dome(a,mid+u*width*.73*side+v*depth*.72*end,u,g+h,.19*size,2,trim,True)

def hall(a,c,u,A,B,z0,g,form,solid):
    h=6 if form=='club' else 10
    r=rectangle(c,u,A,.82*B)
    prism(a,r,z0,g+h,1,0)
    if not solid:
        for i,p,d,L in az.edges(r):
            a.wall(p,d)
            a.box(0,L,.01,.2,g+h-.35,g+h+.08,7,1,True)
            bays=max(1,round(L/3.6))
            for j in range(bays):
                x=L*j/bays;X=L*(j+1)/bays
                if i or abs((x+X)/2-L/2)>1.6:
                    a.panel(x+.4,X-.4,.05,g+1.25,g+h*.72,15,4)
                a.box(x,x+.21,.01,.34,z0,g+h-.36,7,1,True)
    if solid:return
    a.wall(c,u)
    w=min(A*.72,15.)
    a.box(-w,w,B*.82,B,g+h*.75,g+h+.54,7,1,True)
    a.panel(-w*.78,w*.78,B+.04,g+h*.8,g+h+.22,12,4)
    for p in np.linspace(-w+.23,w-.23,4 if form=='club' else 8):
        a.box(p-.18,p+.18,B-.47,B-.06,z0,g+h*.75,7,1,True)
    for d in (-1,1):a.panel(d*w*.78-.88,d*w*.78+.88,.82*B+.2,g+.26,g+.7*h,8,4)
    a.panel(-1.24,1.24,B*.82+.17,g,g+3.1,15,4)

def draw(m,s,box,z0,g,lite,mats,tok=None):
    c,u,A,B=box
    form=s.kz_culture;k=armenia.seed(s)
    a=Kit(lite);solid=tok is not None;trim=8+k%3
    if form in MOSQUES:mosque(a,c,u,A,B,z0,g,form,solid,trim)
    elif form in HALLS:hall(a,c,u,A,B,z0,g,form,solid)
    elif form in CHURCHES:church(a,c,u,A,B,z0,g,form,solid)
    elif form=='silk':
        az.hall(a,c,u,A,.81*B,z0,g,7.,solid,2,trim)
        v=np.array([-u[1],u[0]])
        portal(a,c-v*.97*B,u,min(A*.41,4.6),z0,g,10.,.22*B,solid)
        if not solid:
            for i in (-1,1):
                az.dome(a,c+u*i*.67*A,u,g+7.,min(A*.24,B*.49),2,trim,True)
                for j in range(4):
                    prism(a,rectangle(c+u*i*A*(.47+.16*j)-v*.93*B,u,.17,.17),z0,g+6.,2,0)
            a.wall(c,u)
            a.box(-A,A,B*.78,B,g+5.93,g+6.48,9,4,True)
    elif form=='yasawi':timurid(a,c,u,A,B,z0,g,solid,trim)
    elif form=='portal':
        v=np.array([-u[1],u[0]])
        az.hall(a,c,u,A*.94,B*.82,z0,g,B*1.45,solid,2,trim)
        portal(a,c-v*B,u,B*.67,z0,g,B*2.18,B*.26,solid)
        if not solid:az.dome(a,c,u,g+B*1.45,B*.77,1,trim)
    else:az.tomb(a,c,u,B,z0,g,form,solid,trim)
    a.export(m,mats,palette(form,k),tok)

@lru_cache(256)
def cell(i,j):
    return json.loads(data()['cells'].get(f'{i}:{j}','[]'))

def plan(frame,box,lines,obstacles,rings,props,park,ground,bands):
    import azinfra,fast,furniture,russian
    x,y,X,Y=box
    la,lo,_=frame.enu_to_geodetic(np.array([x,X,x,X]),np.array([y,y,Y,Y]),0.)
    free=azinfra.clearance(lines,rings,list(props)+[('park',*p[:2]) for p in park or ()],obstacles,bands)
    roads=fast.Others([(fid,sp.width/2,p) for fid,sp,p,_ in lines])
    jobs=[]
    for i in range(int(la.min()*100),int(la.max()*100)+1):
        for j in range(int(lo.min()*100),int(lo.max()*100)+1):
            if len(jobs)>=48:break
            for kind,lat,lon,k in cell(i,j):
                c=np.array(frame.geodetic_to_enu(lat,lon,0.)[:2])
                if not furniture._owns(box,*c):continue
                r=3.3 if kind=='plot' else 2.
                if not free(c,r) or (kind=='stele' and roads.clear(c,None,38)):continue
                if any(np.linalg.norm(c-p)<6.2 for p,*_ in jobs):continue
                if russian.borders().at(lat,lon)!='KZ':continue
                jobs.append((c,kind,k,r))
                if len(jobs)>=48:break
    if not jobs:return []
    xy=np.vstack([c+r*np.array([[0.,0.],[.7,.7],[.7,-.7],[-.7,.7],[-.7,-.7]]) for c,_,_,r in jobs])
    zs=np.asarray(ground(xy)).reshape(-1,5)
    return [(c,kind,k,float(z[0])) for (c,kind,k,_),z in zip(jobs,zs) if np.isfinite(z).all() and np.ptp(z)<.53]

def stone(a,c,u,z,k,kind,solid):
    a.wall(c,u)
    def box(x,X,y,Y,h,H,t,col):
        a.box(x,X,y,Y,z+h,z+H,t,col,True)
    if kind=='plot':
        w=1.54+.17*(k%4);d=1.44+.13*(k%3);h=.72+.15*(k%5)
        for side in (-1,1):
            b=side*w
            box(b-.1,b+.1,-d,d,-.32,h,2,0)
            for p in (-d,d):
                box(b-.19,b+.19,p-.19,p+.19,-.35,h+.26,1,2)
                if not solid:box(b-.22,b+.22,p-.22,p+.22,h+.26,h+.36,7,1)
        box(-w,w,-d-.09,-d+.09,-.31,h,2,0)
        for l,r in ((-w,-.47),(.47,w)):box(l,r,d-.09,d+.09,-.31,h,2,0)
        if not solid:
            for i in ((-.68,.68) if k%2 else (0.,)):
                box(i-.36,i+.36,-.96,-.76,-.21,h+.51,7,5)
                box(i-.43,i+.43,-.92,.76,-.18,.23,1,2)
        return
    for i in range(3):
        r=1.32-i*.26
        box(-r,r,-r,r,-.34 if i==0 else .23*i,.23*(i+1),7,5 if i%2 else 2)
    height=4.5+.54*(k%5)
    if kind=='war':
        box(-.76,.76,-.42,.42,.69,height,7,5)
        if not solid:
            for side in (-1,1):
                a.panel(-side*.57,side*.57,side*.44,z+height-1.48,z+height-.34,13,4)
            box(-.84,.84,-.52,.52,height,height+.15,7,6)
            box(-.32,.32,.7,1.05,.5,.66,7,7)
    else:
        az.lathe(a,c,u,6,[(z+.69,.78,7,1),(z+height,.37,1,0),(z+height+.86,.025,7,6)])

def attach(bld,jobs,box):
    import buildings as b,roads
    if not jobs:return bld
    pieces,boxes,collision=bld or ([],[],None)
    if len(pieces)>=roads.BLD_PARTS_MAX:return bld
    def mesh(lite,solid):
        m=b.Mesh()
        for c,kind,k,z in jobs:
            a=Kit(lite)
            stone(a,c-np.array(box[:2]),np.array([1.,0.]),z,k,kind,solid)
            a.export(m,b.MATERIALS,palette('cupola' if k%3 else kind,k),
                     (b.MATERIALS.index(b.PANEL),(128,128,128,255)) if solid else None)
        p,u,t,i,col=m.arrays()
        return p,u,t,i,b.MATERIALS,col
    close=mesh(False,False);far=mesh(True,False);extra=mesh(True,True)
    guards=[[*(c-2.3),z-.6,*(c+2.3),z+(2.1 if kind=='plot' else 8)] for c,kind,k,z in jobs]
    return [*pieces,close+(far,)],[*boxes,*guards],b._concat([collision,extra]) if collision is not None else extra
