"""Kazakhstan residential modules. Keep the mapped outline, roof and inner courts."""
from functools import lru_cache
import numpy as np
import armenia as shared,azerbaijan as az,russian

MAT='bne_kz_homes'
HOUSES=('lime','adobe','metal','manor','timber','farm','veranda')
FLATS=('panel','ornament','glazed','worn','cream','colour','court','frame')
REGIONS={
 'Astana':('metal manor lime manor','cream colour court glazed cream'),
 'Almaty':('veranda manor metal lime','glazed cream panel court colour'),
 'North':('timber timber farm lime metal','panel glazed worn ornament'),
 'East':('timber metal veranda farm timber','panel worn glazed ornament'),
 'South':('adobe adobe lime veranda metal','ornament panel colour glazed'),
 'West':('lime metal adobe manor','cream panel colour ornament'),
 'Caspian':('lime lime manor metal','cream glazed colour court'),
 'Steppe':('farm lime metal farm adobe','worn panel glazed worn ornament')}

@lru_cache(8192)
def zone(y,x):
    if y is None or x is None or not (40.5<y<55.6 and 46.4<x<87.5):return ''
    if russian.borders().at(float(y),float(x))!='KZ':return ''
    if 50.96<y<51.31 and 71.19<x<71.76:return 'Astana'
    if 43.08<y<43.42 and 76.68<x<77.22:return 'Almaty'
    if y<45.4 and x<52.9:return 'Caspian'
    if x<58.8:return 'West'
    if x>79.6 and y>45:return 'East'
    if y>=51.6:return 'North'
    if y<45.6:return 'South'
    return 'Steppe'

def choose(s,lo,hi):
    zone=s.kz_zone
    if not zone:return ''
    court=bool(s.holes)
    if court and (s.floors<3 or s.roof!='flat' or sum(map(len,s.holes))>72):return ''
    family=shared.family(s,lo,hi,s.kz_residential,courtyard=court)
    if not family:return ''
    if court:return 'court'
    k=shared.seed(s)
    home=family=='house'
    preferred=REGIONS[zone][not home].split()
    pool=list(HOUSES if home else FLATS)+preferred*3
    if home:
        if zone not in ('East','North'):pool=[p for p in pool if p!='timber']
        if s.floors==1:pool=[p for p in pool if p!='manor']
        else:pool=[p for p in pool if p not in ('adobe','lime')]
        if not s.kz_rural:pool=[p for p in pool if p not in ('farm','adobe')]
    elif s.floors>12:pool=['cream','glazed','colour','court','cream']
    elif len(s.ring)>=6 and s.floors>=4 and k//19%3==0:return 'court'
    elif k//31%100>=5:pool=[p for p in pool if p!='frame']
    return pool[k//101%len(pool)]

class Kit(az.Kit):
    material=MAT

def palette(kind,k):
    base=('ffe79f','ffc6a1','ade3cc','b6dbf4','f7e9bc')[k//19%5]
    accent=('227688','b75742','3d789c','dc9034','588372')[k//43%5]
    if kind in ('lime','manor','cream','court','colour'):base=('fff7e6','f6e6cc','fffdf6')[k//31%3]
    if kind in ('cream','manor'):accent=('664335','795644','966753')[k//71%3]
    if kind in ('worn','frame'):base=('cbc0aa','beae95','dbd8c8')[k//47%3]
    if kind in ('farm','adobe'):base=('d5a979','f4d39c','e2bc92')[k//61%3]
    if kind=='timber':base=('947051','7a5941','806447')[k//23%3]
    roof=('296398','387359','863a45','bbc4cc')[k//53%4]
    return [base,accent,'fff9e3','2d3438','ffffff',roof,'805635','a09e96',
            'b6c7cc','eec26b','be7756','343839','879ca6','decab3']

def draw(m,s,r,z0,top,lite,mats,kind):
    a=Kit(lite)
    k=shared.seed(s)
    colors=palette(kind,k)
    n=s.floors
    home=kind in HOUSES
    edges=np.roll(r,-1,axis=0)-r
    lengths=np.linalg.norm(edges,axis=1)
    front=s.front if s.front in range(len(r)) and lengths[s.front]>4 else int(lengths.argmax())
    base=top-s.height+.16
    h=(top-base)/n
    modern=kind in ('cream','colour','court')
    south=s.kz_zone in ('Almaty','South') and not home and kind!='frame'
    hillside=south and s.kz_foothill
    if south:
        import almaty
        relief=almaty.Kit(lite)
    for ring in [r]+list(s.holes or ()):
        for j,vec in enumerate(np.roll(ring,-1,axis=0)-ring):
            L=np.linalg.norm(vec)
            if L<.1:continue
            a.wall(ring[j],vec/L)
            main=ring is r and j==front
            end=not main and L<max(lengths)*.65 and ring is r
            bays=max(1,round(L/((2.8 if home else 3.35)+.13*(k//13%5-2))))
            w=L/bays
            a.panel(0,L,0,z0,base,3,7)
            a.box(0,L,0,.14,top-.15,top+.04,7,2 if home else 1)
            if south:relief.wall(ring[j],vec/L)
            mountain=hillside and ring is r and vec[0]/L>.52 and L>=7
            if mountain:
                a.box(0,L,.01,.19,z0,base+.42,3,7,True)
            if kind in ('panel','glazed','ornament','worn','frame','court'):
                for f in range(1,n):
                    z=base+h*f
                    a.box(0,L,0,.094,z-.095,z+.025,7,7 if kind!='court' else 2)
            if kind=='adobe':
                a.panel(0,L,.022,base,base+.38,1,6)
            for i in range(bays):
                x=i*w;X=x+w;c=x+w/2
                key=k//47+j*71+i*37
                entrance=main and (i==bays//2 if home or bays<10 else i%6==2)
                pattern=end and w>1.8 and i==bays//2 and (kind=='ornament' or (kind=='panel' and k%3==0))
                if w>1.8 and (modern or kind=='frame'):
                    a.box(x,x+.145,.005,.16,base,top-.15,7,7 if kind=='frame' else 2)
                if main and w>2 and (kind=='veranda' or (entrance and kind in ('manor','farm','metal'))):
                    depth=1.22 if kind=='manor' else .88
                    z=base+h*(2 if kind=='manor' else 1)-.29
                    a.box(x,X,.015,depth,z,z+.13,7,5 if kind!='manor' else 2,True)
                    for p in (x+.18,X-.18):
                        a.box(p-.09,p+.09,depth-.22,depth,z0,z,7,2 if kind=='manor' else 6,True)
                        if kind=='manor':
                            for Z in (base,z-.22):a.box(p-.16,p+.16,depth-.29,depth+.07,Z,Z+.22,1,2,True)
                for f in range(n):
                    lo=base+h*f;hi=lo+h
                    v=(key+f*269+k//701)%103
                    door=entrance and f==0
                    shop=main and s.shop and not f and not door
                    tile=0 if kind=='timber' else 2 if kind in ('lime','frame','farm') else 1 if kind=='manor' else 3 if kind in ('panel','ornament') else 7
                    col=0
                    if kind=='worn' and v%3==0:tile=15
                    if kind=='timber' and not lite:
                        for p in (x+.08,X-.08):
                            a.panel(p-.055,p+.055,.03,lo,hi,7,6)
                    if kind=='frame':col=10
                    if modern and ((i+k//53)%5<2 or f<1 or (kind=='colour' and f//3%3==i%3)):col=1
                    if kind=='court' and (i//4)%2 and f>n-3:col=7
                    a.panel(x,X,0,lo,hi,tile,col)
                    if w<1.5:continue
                    if mountain and f and w>2.1:
                        depth=1.32-.14*((f//3)%3)
                        a.box(x,X,.01,depth,lo,lo+.17,7,2,True)
                        a.panel(x+.12,X-.12,.05,lo+.19,hi-.26,8,4)
                        a.box(x,X,depth-.1,depth,lo+.17,lo+1.05,8,8,True)
                        a.box(x,X,depth-.12,depth+.02,lo+1.05,lo+1.13,7,2,True)
                        continue
                    if south and not modern and not door and not shop and w>2 and ((end and i==bays//2) or (L>15 and (i+k//97)%6==0)):
                        relief.panel(x+.09,X-.09,.144,lo+.04,hi-.19,5 if k%2 else 11,4)
                        continue
                    if pattern:
                        a.panel(x+.1,X-.1,.12,lo+.04,hi-.12,14,4)
                        continue
                    if kind=='frame' and not door:
                        a.panel(x+.2,X-.21,.03,lo+.24,hi-.26,7,11)
                        if (v+i*7)%5<3:a.panel(x+.18,X-.18,.05,lo+.23,lo+.52+.3*(v%4),2,10)
                        continue
                    mode=''
                    if f and not end and w>2.12 and not home:
                        rhythm=(i+k//41)%4
                        if kind=='glazed' and rhythm!=1:mode='enclosed'
                        elif modern and rhythm in (0,3):mode='bay' if kind=='cream' else 'glass'
                        elif rhythm==2:mode=('solid','iron','enclosed','enclosed')[v%4]
                    if mode:
                        depth=.75+.1*(key%4)
                        shared.balcony(a,x+.15,X-.15,lo,hi,depth,mode,v)
                        if mode=='enclosed' and not lite:
                            a.panel(x+.19,X-.19,depth-.012,lo+1.04,hi-.16,(4,8,9,6)[v%4],(4,8,12,13)[v//4%4])
                        if mode in ('enclosed','glass','bay'):continue
                    span=min(w*.31,1.04 if modern else .81)
                    cap=hi-(.9 if shop else .58)
                    if door:
                        a.panel(c-span,c+span,.05,lo-.15,cap,10,4)
                        if not home or kind in ('timber','lime','adobe'):
                            a.box(c-span-.12,c+span+.12,.01,.73,cap,cap+.14,7,5 if home else 1)
                    elif shop:
                        a.panel(x+.15,X-.15,.05,lo+.14,cap,8,4)
                        a.panel(x+.1,X-.1,.09,cap+.04,hi-.18,12+key%2,4)
                    else:
                        sill=lo+(.12 if mode else .52 if modern else .75)
                        a.panel(c-span,c+span,.044,sill,cap,5 if kind=='timber' else (4,6,9,4)[v%4],8 if v%5==0 else 4)
                        if not lite and kind=='manor' and entrance and f:
                            a.box(x+.16,X-.16,.02,.54,lo,lo+.16,7,2,True)
                            a.panel(x+.17,X-.17,.53,lo+.18,lo+.88,14,4)
                        if not lite and (home or f<2):
                            a.box(c-span-.06,c+span+.06,.01,.15,sill-.09,sill,7,2)
                            if kind in ('manor','timber','lime'):
                                a.box(c-span-.09,c+span+.09,.01,.17,cap,cap+.13,7,1 if kind=='lime' else 2)
    pitched=home and len(r)==4 and min(lengths)>3 and (s.roof in ('hipped','gabled') or
             (s.kz_pitch and s.roof=='flat' and max(abs((edges*np.roll(edges,1,axis=0)).sum(1)/(lengths*np.roll(lengths,1))))<.08))
    if pitched:
        hip=s.roof=='hipped' or (s.roof=='flat' and kind not in ('timber','farm'))
        russian.pitched(a,r,top,hip,11,0 if kind=='timber' else 2,0,kind=='timber',roof_col=5)
    a.flush(m,mats,colors)
    if south:relief.flush(m,mats,colors)
    return pitched

def outbuildings(s,c,u,n,width,depth,available,seed):
    if not s.kz_rural or s.kz_zone in ('Almaty','Astana','Caspian') or width<8:return []
    if available>=4.35 and s.kz_zone in ('East','South','Steppe') and seed//97%100<4:
        kind,w,d='yurt',4.3,4.3
    elif available>=2.1 and (choose(s,0,0)=='farm' or seed//73%100<29):
        kind,w,d='shed',min(5.6,width*.47),min(3.1,available)
    else:return []
    pos=c+u*((width-w)*.5-.66)*(1 if seed%2 else -1)+n*(depth-.49-d/2)
    return [(kind,pos,u,w,d,seed)]

def annex(a,kind,c,u,w,d,seed,z):
    a.wall(c,u)
    if kind=='shed':
        x=w/2;y=d/2
        a.box(-x,x,-y,y,z-.23,z+2.15,0,6,True)
        a.box(-x-.13,x+.13,-y-.14,y+.14,z+2.15,z+2.33,11,5,True)
        a.panel(-x+.21,x-.21,y+.024,z,z+1.94,7,11)
        for p in (-x+.24,0,x-.24):a.box(p-.045,p+.045,y+.04,y+.11,z-.15,z+2.1,7,6)
        for h in (.76,1.44):a.box(-x,x,y+.13,y+.2,z+h,z+h+.09,7,6)
        return
    steps=10 if a.lite else 16
    def pt(i,r,h):
        t=2*np.pi*i/steps
        return a.pt(np.sin(t)*r,np.cos(t)*r,z+h)
    R=w/2
    for i in range(steps):
        for h,H,r,t,col in [(-.2,.21,R,R,1),(.21,1.58,R,R,2),(1.58,1.83,R,R,1),
                            (1.83,2.72,R,.53,2),(2.72,2.88,.53,.48,6),(2.88,2.94,.48,.02,11)]:
            a.q([pt(i,r,h),pt(i+1,r,h),pt(i+1,t,H),pt(i,t,H)],14 if h==1.58 else 7,col)
    a.box(-.49,.49,R-.32,R+.035,z-.1,z+1.78,10,4)
    a.panel(-.48,.48,R+.05,z+1.5,z+1.79,14,4)

def courtyard(m,s,g,lite,mats):
    seed=s.ps_yard[5]
    colors=palette('lime' if seed%2 else 'adobe',seed)
    # Shared piers, collision alignment and hinge positions. The shared pipe arch clears both gate leaves.
    az.courtyard(m,s,g,lite,mats,Kit,colors[:12])
    if len(s.ps_yard)>8:
        a=Kit(lite)
        for item in s.ps_yard[8]:annex(a,*item)
        a.flush(m,mats,colors)
