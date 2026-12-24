"""Azerbaijani housing and stone courtyards. Local metres, +x along the facade."""
from functools import lru_cache
import numpy as np
import armenia as shared,arcade,gehomes,russian,yards
MAT='bne_az_homes'
HOUSES=('parapet','villa','arcade','veranda','brick','gable','farm','garden')
FLATS=('panel','refaced','loggia','bay','glass','terrace','frame','classic')
# The base pools keep occasional out-of-region styles. Extra entries bias the mix.
REGIONS={
 'Baku':('villa arcade parapet villa','glass bay terrace classic refaced'),
 'Absheron':('parapet parapet villa garden','refaced panel frame loggia'),
 'Sumqayit':('parapet brick farm','panel panel loggia refaced'),
 'Ganja':('brick brick arcade garden','classic loggia refaced'),
 'North':('gable gable veranda farm','panel loggia bay'),
 'Caspian':('veranda garden gable farm','loggia terrace refaced'),
 'Nakhchivan':('brick parapet arcade','classic refaced loggia'),
 'Plains':('farm garden veranda brick','panel loggia frame')}
STONE='f0dfbd f7ecd6 e1c394 e7d5b2 d2bb99 c9b394 d3cfbf b6b5ad f0e9db c37755 a9573d cd9468 b49878 a58a72'.split()

@lru_cache(8192)
def zone(y,x):
    if y is None or x is None or not (38.32<y<41.94 and 44.65<x<50.95):return ''
    if russian.borders().at(float(y),float(x))!='AZ':return ''
    if y<39.82 and x<46.18:return 'Nakhchivan'
    if 40.3<y<40.47 and 49.73<x<49.99:return 'Baku'
    if 40.5<y<40.67 and 49.53<x<49.78:return 'Sumqayit'
    if x>49.46 and 40.1<y<40.78:return 'Absheron'
    if 40.56<y<40.81 and 46.19<x<46.55:return 'Ganja'
    if y>40.82:return 'North'
    if y<39.32 and x>48.35:return 'Caspian'
    return 'Plains'

def choose(s,lo,hi):
    if not s.az_zone:return ''
    family=shared.family(s,lo,hi,s.az_residential)
    if not family:return ''
    k=shared.seed(s)
    home=family=='house'
    pool=(HOUSES if home else FLATS)+tuple(REGIONS[s.az_zone][not home].split())
    if not home:
        if s.floors>12:pool=('glass','terrace','bay','classic','glass','refaced')
        elif s.floors<5:pool=tuple(i for i in pool if i!='glass')
        if k//113%100>=7:pool=tuple(i for i in pool if i!='frame')
    return pool[k//101%len(pool)]

def palette(zone,kind,k):
    tones=(0,1,2,3,4,5,6,8,12,13)
    if kind=='brick' or (zone=='Ganja' and k%3==0):tones=(9,10,11)
    elif kind in ('villa','classic','refaced','arcade'):tones=(0,1,2,3,4,8)
    elif kind=='panel':tones=(4,5,6,7,8,13)
    elif kind=='glass':tones=(6,7,8,1)
    elif zone=='North':tones=(4,5,9,11,12,13)
    return [STONE[tones[k//17%len(tones)]],('846348','ab8661','d1ab74','77685e')[k//41%4],
            'fff2d5','333334','ffffff',('893f38','437361','455960','aa5538','773535')[k//53%5],
            ('543128','784733','a26537')[k//29%3],'898680','c2d5d5','d6a552','b26648','373e42']

class Kit(arcade.Kit):
    def flush(self,m,mats,colors):
        if not self.faces:return
        p,t,c=zip(*self.faces)
        m.quads(np.asarray(p,float),gehomes.UV[np.where(np.asarray(t)==51,7,t)],np.asarray(c,np.int64),
            [(mats.index(MAT),tuple(bytes.fromhex(x))+(255,)) for x in colors])

def draw(m,s,r,z0,top,lite,mats,kind):
    a=Kit(lite);k=shared.seed(s);n=s.floors;home=kind in HOUSES
    colors=palette(s.az_zone,kind,k)
    edges=np.roll(r,-1,axis=0)-r;lengths=np.linalg.norm(edges,axis=1)
    front=s.front if s.front in range(len(r)) and lengths[s.front]>4.8 else int(lengths.argmax())
    base=top-s.height+.16;h=(top-base)/n
    brick=kind in ('brick','frame','gable')
    formal=kind in ('classic','refaced','villa','arcade')
    for j,L in enumerate(lengths):
        if L<.001:continue
        a.wall(r[j],edges[j]/L)
        main=j==front
        feature=main or (not home and L>11 and L>=max(lengths)*.64)
        bays=max(1,round(L/((2.8 if home else 3.4)+((k//43)%5-2)*.1)))
        w=L/bays
        a.panel(0,L,0,z0,base,3,7)
        a.box(0,L,0,.22 if formal else .13,top-.12,top+.08,7,2 if formal else 1)
        if formal or kind in ('garden','parapet'):
            a.box(0,L,0,.14,top-.37,top-.16,1,1)
            if main and formal:a.panel(0,L,.15,top-.35,top-.18,14,2)
        if kind in ('classic','terrace','glass','frame','panel','loggia'):
            for f in range(1,n):
                z=base+h*f
                a.box(0,L,0,.13,z-.11,z+.04,7,7 if kind in ('panel','frame') else 2)
        if kind=='parapet' and s.roof=='flat':
            a.box(0,L,0,.12,top+.08,top+.48,0,0,True)
            a.box(0,L,-.03,.15,top+.48,top+.57,7,2,True)
        if main and kind in ('villa','classic'):
            span=min(2.6,L*.33)
            for i in range(3):
                t=span-i*.21
                a.box(L/2-t,L/2+t,-.12,.24,top+.08+i*.16,top+.24+i*.16,7,2 if i%2 else 1,True)
        for i in range(bays):
            x=i*w;X=x+w;c=x+w/2;doorbay=main and i==bays//2
            key=(k+347*i+157*j)&0xffffffff
            edge=i in (0,bays-1)
            if w>2 and (formal or kind in ('frame','glass')):
                for p in ([x,X-.17] if i==bays-1 else [x]):
                    a.box(p,p+.17,.005,.15,base,top-.12,7,7 if kind=='frame' else 2)
            if main and home and kind in ('arcade','villa','veranda') and w>2:
                reach=.98 if kind!='villa' else 1.26
                col=6 if kind=='veranda' else 2
                a.box(x,X,.015,reach,base+h-.28,base+h-.12,7,col,True)
                for p in ([x+.04,X-.24] if i==bays-1 else [x+.04]):
                    a.box(p,p+.2,reach-.22,reach,z0,base+h-.27,7,col,True)
                    if not lite:a.box(p-.05,p+.25,reach-.26,reach+.04,base+h-.47,base+h-.28,7,1,True)
                if kind=='arcade':
                    # Fill the stonework between the curved opening and the porch beam.
                    t=np.linspace(-np.pi/2,np.pi/2,5 if lite else 9)
                    lip=[a.pt(c+(w/2-.2)*np.sin(v),reach,base+h-.95+.61*np.cos(v)) for v in t]
                    for l,rgt in zip(lip,lip[1:]):
                        a.q([l,rgt,(*rgt[:2],base+h-.28),(*l[:2],base+h-.28)],0,2)
            if kind=='farm' and main and doorbay and w>2:
                a.box(x,X,0,1.1,base+h-.51,base+h-.38,7,5,True)
                for post in (x+.08,X-.18):
                    a.box(post,post+.1,.9,1,z0,base+h-.51,7,6,True)
            for f in range(n):
                lo=base+f*h;hi=lo+h
                v=(key+f*269+k//701)%103
                door=doorbay and not f
                retail=s.shop and main and not f and not door
                tile=2 if brick else 1 if formal else 0 if kind!='panel' else 3
                col=10 if kind=='frame' else 1 if (edge and kind in ('garden','refaced','bay')) else 0
                a.panel(x,X,0,lo,hi,tile,col)
                if w<1.5:continue
                if kind=='frame' and not door:
                    a.panel(x+.22,X-.22,.025,lo+.53,hi-.41,7,11)
                    if not lite and v%3==1:a.panel(x+.21,X-.21,.036,lo+.53,lo+1.14,2,10)
                    continue
                mode=''
                if feature and f and w>2.05:
                    rhythm=(i+k//31)%3
                    if kind=='panel' and rhythm==1:mode=('iron','solid','enclosed','glass')[v%4]
                    elif kind=='refaced' and rhythm==2:mode='enclosed'
                    elif kind=='bay' and (edge or rhythm==0):mode='bay'
                    elif kind=='glass' and not rhythm==1:mode='glass'
                    elif kind=='loggia' and not edge:mode='solid' if v%4 else 'enclosed'
                    elif kind=='terrace' and (f//3+i)%4!=0:mode='iron' if f%3 else 'solid'
                    elif kind in ('veranda','gable'):mode='wood'
                    elif kind in ('villa','classic','arcade','brick') and (doorbay or rhythm==1):mode='iron'
                if mode:
                    margin=.035 if kind in ('terrace','veranda','loggia') else .17
                    shared.balcony(a,x+margin,X-margin,lo,hi,.78+.12*(key%4),mode,v)
                    if mode in ('enclosed','bay','glass'):continue
                span=min(w*.32,1.22 if kind=='glass' else .86)
                cap=hi-(.89 if retail else .64)
                if door:
                    a.panel(c-span,c+span,.045,lo-.14,cap,10,4)
                    if kind in ('classic','garden','parapet','brick'):
                        start=len(a.faces)
                        shared.arch(a,c-span,c+span,.12,cap,.41,2)
                        for face,_,_ in a.faces[start:]:face.reverse()
                    elif kind not in ('villa','arcade','veranda','farm'):a.box(c-span-.13,c+span+.13,.015,.66,cap,cap+.12,7,1)
                elif retail:
                    a.panel(x+.15,X-.15,.04,lo+.12,cap,8,4)
                    a.panel(x+.12,X-.12,.07,cap+.03,hi-.27,12+key%2,4)
                else:
                    sill=lo+(.08 if mode or kind=='glass' else .67)
                    pane=8 if kind=='glass' else 5 if kind in ('farm','veranda','gable') else (4,6,4,9)[v%4]
                    a.panel(c-span,c+span,.043,sill,cap,pane,8 if v%5==0 else 4)
                    if not lite and not mode:
                        if n<=8 or f<3:a.box(c-span-.07,c+span+.07,.01,.18,sill-.09,sill,7,2)
                        if formal and w>2.4:a.box(c-span-.09,c+span+.09,.01,.18,cap,cap+.14,7,2)
                        if not home and v%12==0 and f:a.box(c-.4,c+.4,.01,.35,lo+.13,lo+.59,15,4)
    pitched=False
    if home and len(r)==4 and min(lengths)>3:
        pitched=s.roof in ('hipped','gabled') or (s.az_pitch and s.roof=='flat' and kind not in ('parapet','arcade') and
            max(abs((edges*np.roll(edges,1,axis=0)).sum(1)/(lengths*np.roll(lengths,1))))<.08)
    if pitched:
        russian.pitched(a,r,top,s.roof=='hipped' or (s.roof=='flat' and kind not in ('farm','gable')),
                         11,2 if brick else 0,0,kind=='gable',roof_col=5)
    a.flush(m,mats,colors)
    return pitched

def in_country(frame,origin,yard):
    pts=np.vstack([c+origin+np.linspace(-w/2,w/2,5)[:,None]*u for c,u,w,*_ in [yard[:7],*yard[7]]])
    lat,lon,_=frame.enu_to_geodetic(pts[:,0],pts[:,1],0.)
    return all(c=='AZ' for c in russian.borders().codes_at(np.column_stack((lat,lon))))

def courtyard(m,s,g,lite,mats):
    # Same hinge axes, terrain samples and gate travel as yards.solids.
    yard=s.ps_yard
    seed=yard[5];height=yards.finish(seed)[3]
    colors=palette(s.az_zone,'brick' if s.az_zone=='Ganja' and seed%2 else 'garden',seed)
    colors[3]=('28363b','2d443e','422f2b','4d2c31','273545','3a3733')[seed//23%6]
    style=seed//11%4
    gate=seed//47%4
    for idx,run in enumerate([yard[:7],*yard[7]]):
        _,_,w,offset,angle,_,_=run
        a=Kit(lite)
        def box(x,X,y,Y,z,Z,col,t=7):
            a.box(x,X,y,Y,z,Z,t,col,True)
        def pier(x,h,b):
            box(x-b,x+b,-b,b,-.19,h,1,1)
            box(x-b-.04,x+b+.04,-b-.04,b+.04,h,h+.09,2)
            if not lite:box(x-b+.03,x+b-.03,-b+.03,b-.03,h+.09,h+.15,1)
        def panel(l,r):
            cuts=[l]+[p for p in (-w/4,0,w/4) if l+.05<p<r-.05]+[r]
            for left,right in zip(cuts,cuts[1:]):
                n=max(1,round((right-left)/3.1))
                for j in range(n):
                    x=left+(right-left)*j/n;X=left+(right-left)*(j+1)/n
                    box(x,X,-.075,.045,-.19,height-.07,0,(0,2,1,3)[style])
                    box(x,X,-.11,.08,height-.07,height+.035,1 if style%2 else 2)
                    if not lite and X-x>.6:
                        a.panel(x,X,.058,.01,.26,3,7)
                        if style==2:a.panel(x+.08,X-.08,.059,height-.55,height-.13,14,2)
                        if style==3:a.panel(x+.14,X-.14,.063,.39,height-.24,0,2)
                    if x>l+.22 and (not lite or not idx):pier(x,height,.1)
        if idx:panel(-w/2,w/2)
        else:
            gap=yards.HALF_SPAN
            panel(-w/2,offset-gap);panel(offset+gap,w/2)
            for side in (-1,1):
                post=offset+side*gap
                pier(post,height+.21,yards.PILLAR)
                hinge=post-side*yards.PILLAR
                length=gap-yards.PILLAR-.022
                a.wall((hinge,0),(0.,1.) if angle else (-side,0.))
                H=height+.13
                box(0,length,-.055,.055,.035,H,3,11 if gate==1 else 7)
                if not lite:
                    for sign in (-1,1):
                        a.panel(0 if sign>0 else length,length if sign>0 else 0,sign*.062,.28,H-.23,
                                14 if gate==2 else 7,9 if gate==2 else 6 if gate==1 else 3)
                    for z in (.18,H-.19):
                        box(.03,length-.03,-.075,.075,z,z+.06,9 if gate!=1 else 3)
                    for x in np.linspace(.11,length-.11,7 if gate==3 else 2):
                        box(x-.023,x+.023,-.078,.078,.07,H,1 if gate==3 else 9)
                    if gate in (0,3):
                        for sign in (-1,1):
                            mid=length/2
                            a.panel(mid-sign*.4,mid+sign*.4,sign*.085,.58,1.38,14,9)
                a.wall((0.,0.),(1.,0.))
        p=yards.transform(np.array([f[0] for f in a.faces],float),run,g)
        a.faces=[(q,t,c) for q,(_,t,c) in zip(p,a.faces)]
        a.flush(m,mats,colors)
