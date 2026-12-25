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
    material=MAT
    def flush(self,m,mats,colors):
        if not self.faces:return
        p,t,c=zip(*self.faces)
        m.quads(np.asarray(p,float),gehomes.UV[np.where(np.asarray(t)==51,7,t)],np.asarray(c,np.int64),
            [(mats.index(self.material),tuple(bytes.fromhex(x))+(255,)) for x in colors])

def draw(m,s,r,z0,top,lite,mats,kind):
    a=Kit(lite);k=shared.seed(s);n=s.floors;home=kind in HOUSES
    colors=palette(s.az_zone,kind,k)+['f5bc16','1d6991']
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
    elif len(r)==4 and min(lengths)>5.5 and not lite and s.roof=='flat':
        center=r.mean(0)
        normals=np.column_stack((-edges[:,1],edges[:,0]))/lengths[:,None]
        if np.min(np.sum((center-r)*normals,axis=1))>2.:
            a.wall(center,edges[front]/lengths[front])
            if home and k//13%100<42:water(a,-.85,top,k)
            if k//137%100<(36 if home else 64):dish(a,.92,top,k)
    a.flush(m,mats,colors)
    return pitched

def in_country(frame,origin,yard,country='AZ'):
    pts=np.vstack([c+origin+np.linspace(-w/2,w/2,5)[:,None]*u for c,u,w,*_ in [yard[:7],*yard[7]]])
    lat,lon,_=frame.enu_to_geodetic(pts[:,0],pts[:,1],0.)
    return all(c==country for c in russian.borders().codes_at(np.column_stack((lat,lon))))

def courtyard(m,s,g,lite,mats,kit=Kit,wall_colors=None,finish=None):
    # Same hinge axes, terrain samples and gate travel as yards.solids.
    yard=s.ps_yard
    seed=yard[5];height=yards.finish(seed)[3]
    colors=wall_colors or palette(s.az_zone,'brick' if s.az_zone=='Ganja' and seed%2 else 'garden',seed)
    colors[3]=('28363b','2d443e','422f2b','4d2c31','273545','3a3733')[seed//23%6]
    style=seed//11%4
    gate=seed//47%6
    if wall_colors and getattr(s,'kz_zone','') and seed%3:
        colors[3],colors[9]='145782','efbd4b'
        gate=(0,2,4,5)[seed//47%4]
    if finish:
        style,gate,colors[3],colors[9]=finish
    colors.extend(['f5bc16','1d6991'])
    for idx,run in enumerate([yard[:7],*yard[7]]):
        _,_,w,offset,angle,_,_=run
        a=kit(lite)
        def box(x,X,y,Y,z,Z,col,t=7):
            a.box(x,X,y,Y,z,Z,t,col,True)
        def pier(x,h,b):
            box(x-b,x+b,-b,b,-.19,h,1,1)
            box(x-b-.04,x+b+.04,-b-.04,b+.04,h,h+.09,2)
            if not lite:box(x-b+.03,x+b-.03,-b+.03,b-.03,h+.09,h+.15,1)
        def panel(l,r):
            cuts=[l]+[p for p in (-w/4,0,w/4) if l+.05<p<r-.05]+[r]
            for left,right in zip(cuts,cuts[1:]):
                if lite and finish:
                    # One closed span per terrain interval at distance.
                    box(left,right,-.075,.045,-.19,height,2,(0,2,1,3)[style])
                    continue
                n=max(1,round((right-left)/3.1))
                for j in range(n):
                    x=left+(right-left)*j/n;X=left+(right-left)*(j+1)/n
                    box(x,X,-.075,.045,-.19,height-.07,2 if wall_colors else 0,(0,2,1,3)[style])
                    box(x,X,-.11,.08,height-.07,height+.035,1 if style%2 else 2)
                    if not lite and X-x>.6:
                        a.panel(x,X,.058,.01,.26,3,7)
                        if style==2:a.panel(x+.08,X-.08,.059,height-.55,height-.13,14,2)
                        if style==3:a.panel(x+.14,X-.14,.063,.39,height-.24,1 if wall_colors else 0,2)
                    if x>l+.22 and (not lite or not idx):pier(x,height,.1)
        if idx:panel(-w/2,w/2)
        else:
            gap=yards.HALF_SPAN
            panel(-w/2,offset-gap);panel(offset+gap,w/2)
            if (not wall_colors or getattr(s,'kz_zone','')) and seed//29%100<39 and min(w/2-offset,w/2+offset)>gap+.55:
                # Raise the utility line above the full swing of both gate leaves.
                z=max(4.45,height+2.1)
                for side in (-1,1):
                    x=offset+side*(gap+.38)
                    box(x-.059,x+.059,.14,.26,-.27,z+.055,12)
                    box(x-.10,x+.10,.11,.29,.28,.39,3)
                    box(x-.10,x+.10,.11,.29,z-.29,z-.18,3)
                    l,r=sorted((x,side*w/2))
                    box(l,r,.14,.26,1.35,1.47,12)
                box(offset-gap-.45,offset+gap+.45,.14,.26,z-.06,z+.06,12)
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
                    if gate>=4:
                        for sign in (-1,1):
                            mid=length/2
                            for radius in (.33,.53):
                                for i in range(8):
                                    pts=[]
                                    for j,rho in ((i,radius),(i+1,radius),(i+1,radius+.038),(i,radius+.038)):
                                        t=j*np.pi/4+(np.pi/8 if gate==5 else 0)
                                        pts.append(a.pt(mid+rho*np.cos(t),sign*.098,H*.52+rho*np.sin(t)))
                                    a.q(pts if sign<0 else pts[::-1],7,9)
                        box(mid-.09,mid+.09,-.102,.102,H*.52-.09,H*.52+.09,9)
                        for x in np.linspace(.13,length-.13,6):
                            box(x-.034,x+.034,-.05,.05,H,H+.13+.11*np.sin(np.pi*x/length),9)
                    if gate in (0,3):
                        for sign in (-1,1):
                            mid=length/2
                            a.panel(mid-sign*.4,mid+sign*.4,sign*.085,.58,1.38,14,9)
                a.wall((0.,0.),(1.,0.))
        p=yards.transform(np.array([f[0] for f in a.faces],float),run,g)
        a.faces=[(q,t,c) for q,(_,t,c) in zip(p,a.faces)]
        a.flush(m,mats,colors)

def water(a,x,z,k):
    """Ribbed polyethylene tank on a roof stand."""
    a.box(x-.65,x+.65,-.65,.65,z-.04,z+.23,7,7,True)
    for low,high,r,R,col in [(.23,.36,.49,.61,13),(.36,1.39,.61,.61,13),
                            (1.39,1.57,.61,.28,13),(1.57,1.59,.28,.02,13),
                            (.52,.59,.635,.635,11),(1.13,1.2,.635,.635,11)]:
        for i in range(12):
            def point(j,w,h):
                t=j*np.pi/6
                return a.pt(x+w*np.cos(t),w*np.sin(t),z+h)
            a.q([point(i+1,r,low),point(i,r,low),point(i,R,high),point(i+1,R,high)],7,
                11 if k%3==1 and col==13 else col)
    a.box(x-.22,x+.22,-.22,.22,z+1.56,z+1.66,7,11,True)
    a.box(x+.57,x+.67,-.05,.05,z,z+.55,7,7,True)

def dish(a,x,z,k):
    a.box(x-.24,x+.24,-.24,.24,z-.04,z+.12,7,7,True)
    a.box(x-.038,x+.038,-.045,.045,z+.12,z+.94,7,11,True)
    sign=1 if k%2 else -1
    for i in range(12):
        def point(j,r,d):
            t=j*np.pi/6
            return a.pt(x+r*np.cos(t),sign*(d-.43*r*np.sin(t)),z+.92+.9*r*np.sin(t)+.43*d)
        q=[point(i,.04,0),point(i,.49,.13),point(i+1,.49,.13),point(i+1,.04,0)]
        a.q(q,7,8)
        a.q(q[::-1],7,2)
    a.box(x-.024,x+.024,-.03 if sign>0 else -.58,.58 if sign>0 else .03,z+.88,z+.93,7,11,True)
    a.box(x-.063,x+.063,sign*.55-.055,sign*.55+.055,z+.88,z+1.03,7,7,True)
