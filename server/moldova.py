"""Moldovan residential profiles. Country boundaries own sites, zones only bias the style mix."""
from functools import lru_cache
import sys,math
import numpy as np
import armenia as shared, russian, tajikistan as tj, yards

MAT='bne_md_homes'
HOUSES=('lime','porch','pastel','stone','brick','villa','aged')
FLATS=('panel','glazed','limestone','color','modern','shop','frame','court')
REGIONS={
 'Chișinău':('villa pastel brick lime','modern modern glazed panel limestone color shop'),
 'Bălți':('brick pastel porch','panel glazed limestone panel color shop'),
 'North':('brick brick pastel lime porch','panel panel glazed limestone'),
 'Orhei':('stone stone pastel porch porch lime','limestone panel color shop'),
 'Codrii':('lime porch porch pastel stone','panel limestone color glazed'),
 'West':('porch brick pastel lime','color limestone panel glazed'),
 'South':('lime lime pastel brick porch','panel limestone shop color'),
 'Gagauzia':('lime brick pastel porch brick','panel glazed limestone shop'),
 'Dniester':('stone lime pastel brick','panel panel glazed limestone shop')}
CITY={'Chișinău','Bălți'}
DESERT=()  # No arid weathering in the shared balcony renderer.

@lru_cache(8192)
def zone(y,x):
    if y is None or x is None or not (45.4<y<48.55 and 26.55<x<30.22):return ''
    if russian.borders().at(float(y),float(x))!='MD':return ''
    if ((y-47.018)/.098)**2+((x-28.845)/.145)**2<1:return 'Chișinău'
    if ((y-47.76)/.062)**2+((x-27.93)/.095)**2<1:return 'Bălți'
    import dniester
    if dniester.inside(y,x):return 'Dniester'
    if 47.18<y<47.55 and 28.68<x<29.18:return 'Orhei'
    if y>47.57:return 'North'
    if y<46.78:
        import mdsouth
        return 'Gagauzia' if mdsouth.district(y,x)=='Gagauzia' else 'South'
    return 'West' if x<28.1 else 'Codrii'

def inside(lat,lon):
    return all(c=='MD' for c in russian.borders().codes_at(np.column_stack((lat,lon))))

def assign(s,attrs,y,x):
    s.md_zone=zone(y,x)
    if not s.md_zone:return
    s.md_mixed=attrs.get('subtype')=='mixed_use' or s.cls in ('mixed_use','residential_commercial')
    s.md_residential=s.md_mixed or attrs.get('subtype')=='residential'
    import mdcentral
    if s.md_zone in ('Gagauzia','South'):
        import mdsouth
        s.south_local=mdsouth.district(y,x)
    s.md_hill=s.md_zone=='North' and mdcentral.hillside(y,x)
    s.md_pitch=not attrs.get('roof_shape')
    s.md_props=()
    if s.md_pitch and (s.floors or 0)>=4 and choose(s,0,0):
        s.roof='flat'
        s.skel=s.eave=None
        s.hf=False

def choose(s,lo,hi):
    if not s.md_zone or s.south_form:return ''
    courtyard=bool(s.holes)
    if courtyard and (s.floors<3 or s.roof!='flat' or sum(map(len,s.holes))>72):return ''
    if s.md_hill:
        import mdcentral
        if mdcentral.mansion(s,lo,hi,shared.seed(s)):return 'villa'
    family=shared.family(s,lo,hi,s.md_residential,courtyard=courtyard)
    if not family:return ''
    if courtyard:return 'court'
    houses,flats=REGIONS[s.md_zone]
    k=shared.seed(s)
    if family=='house':
        if s.floors==1 and s.md_zone not in CITY and k//41%100<3:return 'aged'
        if s.md_zone in ('Orhei','Codrii') and k//71%100<(66 if s.md_zone=='Orhei' else 32):return 'stone'
        pool=houses.split()*5+['porch','pastel','brick','lime','stone']
        if s.floors==1:pool=[v for v in pool if v!='villa']
        else:pool+=['villa']*(27 if s.md_zone in CITY else 15)
    elif s.md_mixed or s.shop:return 'shop'
    elif s.floors>=4 and k//43%100<(5 if s.md_zone=='Chișinău' else 2):return 'frame'
    elif s.md_zone=='Bălți':
        pool=['panel']*5+['glazed']*4+['limestone']*2+['color','shop','shop']
        if s.floors>9:pool+=['modern','color']
    elif s.md_zone=='Dniester':
        pool=['panel']*6+['glazed']*4+['limestone','shop','color']
        if s.floors>=9:pool+=['glazed','panel','modern']
    elif s.floors>16:pool=['modern','modern','glazed','color']
    else:
        pool=flats.split()*4+['color','modern','limestone','shop','panel','glazed']
        if 4<=s.floors<=5:pool+=['panel','glazed','limestone']*3
        if s.floors>=9:pool+=['glazed','modern','panel']*3
    return pool[k//101%len(pool)]

def palette(region,kind,k):
    p=tj.palette('',kind,k)
    if kind=='gold':kind='modern'
    p[0]=('fff9ee','fffaf2','faf3db','fffcfa')[k//89%4]
    if kind in ('pastel','porch'):
        p[0]=('86bfe2','72cabe','ffe3a1','f2afb0','aed890','e0f3ee')[k//37%6]
    if kind=='brick':p[0]=('ba6245','eb9c67','c5845b','be7254')[k//83%4]
    if kind in ('stone','limestone','shop'):p[0]=('f4e3bc','faefdb','e9d7b6')[k//23%3]
    if kind=='aged':p[0]=('c7b69d','c5c5a5','bbccca')[k//73%3]
    p[1]=('2878a2','2d7369','723e32','304d65','376451','975648')[k//73%6]
    p[2]='fff7dc'
    p[5]=('bc5330','df7344','944835','a4a3a1','727d89','416c73','803a3a')[k//59%7]
    if kind=='aged':p[5]='817b73'
    if kind in ('modern','court','villa'):
        p[0],p[1],p[13]=('fffaf4','674638','b8a696') if k%2 else ('fafbfc','424a53','969fa6')
    if kind=='color':
        p[1]=('238b96','dc7042','4785b4','9bac3a')[k//89%4]
        p[13]='fed774'
    return p

def parapet(s,kind,k):return False
def flush_murals(a,m,mats):pass

def mural(a,L,base,top,h,kind,k,j,region):
    if region=='Bălți' and kind in ('panel','glazed','limestone') and 7<L<21 and k//113%3==0:
        for f in range(round((top-base)/h)):
            z=base+h*f
            a.panel(0,L,0,z,z+h,3,0)
            a.panel(L*.31,L*.69,.042,z,z+h,30+k%2,4)
            for x in (.155*L,.845*L):a.panel(x-.67,x+.67,.05,z+.74,z+h-.39,4,4)
        return True
    if kind not in ('panel','glazed','color') or L<6 or L>20 or k//31%3:return False
    count=max(2,round(L/3.1))
    n=round((top-base)/h)
    for i in range(count):
        x,X=L*i/count,L*(i+1)/count
        for f in range(n):
            z=base+f*h
            a.panel(x,X,0,z,z+h,3,1 if kind=='color' and i==1 else 0)
            if i in (0,count-1):
                c=(x+X)*.5
                a.panel(c-.54,c+.54,.04,z+.83,z+h-.38,4 if f%3 else 6,4)
    return True

def rooftop(a,s,r,edges,lengths,top,k,kind):
    if a.lite or kind=='frame' or s.roof!='flat' or len(r)!=4 or min(lengths)<5:return
    import azerbaijan,geurban
    if not geurban.rectangle(r):return
    j=int(lengths.argmax())
    a.wall(np.mean(r,axis=0),edges[j]/lengths[j])
    if k%5:
        for i in range(1+int(lengths[j]>25 and k%2)):
            azerbaijan.dish(a,(-1 if i else 1)*lengths[j]*.32,top,k+i)
    a.box(-1.65,1.65,-1.32,1.32,top,top+1.77,3,7,True)
    a.box(-1.78,1.78,-1.46,1.46,top+1.77,top+1.94,7,11,True)

def porch(a,x,X,h,z,k,villa):
    d=1.39 if villa else 1.14
    a.box(x,X,0,d+.07,z-.32,z+.025,28,7,True)
    high=z+h-.28
    a.box(x-.10,X+.10,0,d+.19,high,high+.17,7,1,True)
    count=max(1,round((X-x)/2.65))
    for i in range(count):
        l=x+i*(X-x)/count
        a.panel(l,l+(X-x)/count,d+.205,high,high+.17,14 if k%2 else 20,4)
    for p in np.linspace(x+.15,X-.15,count+1):
        r=.112 if villa else .078
        a.box(p-r,p+r,d-.2,d,z+.025,high,7,2,True)
        if not a.lite:
            for low,H,width in ((z+.025,.31,r+.06),(high-.17,.17,r+.07),(high-.29,.075,r+.024)):
                a.box(p-width,p+width,d-.1-width,d-.1+width,low,low+H,7,1 if H<.1 else 2,True)
    if not villa:
        Z=high+.17
        pts=[a.pt(p,q,t) for p,q,t in [(x-.12,d+.28,Z),(X+.12,d+.28,Z),(X+.12,0,Z+.34),(x-.12,0,Z+.34)]]
        a.q(pts,11,5)
        a.q(pts[::-1],7,2)

def draw(m,s,r,z0,top,lite,mats,kind):
    import mdnorth,mdcentral,mdsouth
    if kind not in HOUSES:
        style='gold' if kind=='modern' else kind
        profile=sys.modules[__name__]
        if s.md_zone in ('Dniester','Bălți'):
            import dniester
            from types import SimpleNamespace
            profile=SimpleNamespace(MAT=dniester.MAT if s.md_zone=='Dniester' else mdnorth.MAT,palette=palette,mural=mural,DESERT=DESERT,
                parapet=parapet,rooftop=rooftop,flush_murals=flush_murals)
        return tj.draw(m,s,r,z0,top,lite,mats,style,profile,s.md_zone)
    k=shared.seed(s)
    a=tj.Kit(lite)
    colors=palette(s.md_zone,kind,k)
    grand=s.md_hill and kind=='villa' and mdcentral.mansion(s,0.,0.,k)
    carved=s.md_zone in ('Orhei','Codrii') and kind=='stone'
    if carved or grand:mdcentral.palette(colors,k,grand)
    north=mdnorth.village(s,kind,k)
    if north:mdnorth.paint(colors,kind,k)
    warm=s.south_local and kind not in ('villa','aged') and k//111%10<9
    if warm:mdsouth.palette(colors,s.south_local,k,kind)
    edges=np.roll(r,-1,axis=0)-r
    Ls=np.linalg.norm(edges,axis=1)
    front=s.front if s.front in range(len(r)) and Ls[s.front]>=4.2 else int(Ls.argmax())
    base=top-s.height+.22
    h=(top-base)/s.floors
    tex={'brick':29,'stone':28,'villa':1}.get(kind,7)
    for j,(p,v,L) in enumerate(zip(r,edges,Ls)):
        if L<.1:continue
        a.wall(p,v/L)
        main=j==front
        a.panel(0,L,0,z0,base,28,7)
        a.box(0,L,0,.16,top-.15,top+.035,7,1)
        bays=max(1,round(L/(2.58+.13*(k//11%6))))
        w=L/bays
        entry=bays//2 if k%3 else max(0,bays//2-1)
        if warm:
            a.box(0,L,.014,.091,base-.41,base+.072,28,12)
            if main and L>4.4:mdsouth.porch(a,L,base,h,k,w,entry,s.south_local)
        elif carved or grand:
            mdcentral.frontage(a,L,base,top,h,k,entry,w,main,grand)
        elif north:
            a.box(0,L,.012,.066,base-.49,base+.088,7,12)
            for x in (.086,L-.086):
                if L>.48:a.box(x-.085,x+.085,.017,.105,base+.09,top-.15,7,1)
            if main and L>4.2:mdnorth.gallery(a,L,base,h,k,entry,w)
        elif main and L>4.2 and kind!='aged' and (kind in ('porch','villa') or k//29%5<3):
            x,X=(.12,L-.12) if kind=='porch' or k%2 else (max(.10,(entry-.72)*w),min(L-.10,(entry+1.72)*w))
            porch(a,x,X,h,base,k,kind=='villa')
        for i in range(bays):
            x=i*w;X=x+w;c=x+w*.5
            for f in range(s.floors):
                v=(k//43+i*29+f*73+j*7)%97
                z=base+f*h
                a.panel(x,X,0,z,z+h,(15,32,33,34)[v%4] if kind=='aged' else tex,0)
                if w<1.5:continue
                cap=z+h-.49
                if main and not f and i==entry:
                    a.panel(c-.55,c+.55,.056,z,cap,10,4)
                    continue
                sill=z+(.52 if kind=='villa' else .70)
                d=min(w*.29,.88 if kind=='villa' else .65)
                a.panel(c-d,c+d,.05,sill,cap,(4,6,9,4)[v%4],8 if v%5==0 else 4)
                if lite:continue
                if warm:
                    mdcentral.surround(a,c,d,sill,cap,w,k,False)
                    continue
                if carved or grand:
                    mdcentral.surround(a,c,d,sill,cap,w,k,grand)
                    continue
                if north:
                    mdnorth.window(a,c,d,sill,cap,w,k)
                    continue
                for side in (-1,1):
                    mid=c+side*(d+.053)
                    a.panel(mid-.051,mid+.051,.067,sill,cap,7,1 if kind!='pastel' else 2)
                a.box(c-d-.14,c+d+.14,.02,.18,sill-.105,sill,7,2)
                a.box(c-d-.13,c+d+.13,.02,.15,cap,cap+.115,7,1)
                if main and kind not in ('villa','aged'):
                    a.panel(c-d-.09,c+d+.09,.16,cap+.01,cap+.11,21 if k%2 else 22,4)
                    if k//13%3 and w>2.28:
                        for side in (-1,1):
                            mid=c+side*(d+.236)
                            a.panel(mid-.117,mid+.117,.045,sill,cap,0,1)
                            for low in (sill+.14,cap-.18):
                                a.panel(mid-.12,mid+.12,.060,low,low+.055,7,2)
                if kind=='aged' and (v%3!=0 or main):
                    for zz in (sill+.09,cap-.26):a.panel(c-d,c+d,.12,zz,zz+.16,0,6)
    pitched=len(r)==4 and min(Ls)>3 and (s.roof in ('hipped','gabled') or
             (s.md_pitch and s.roof=='flat' and max(abs((edges*np.roll(edges,1,axis=0)).sum(1)/(Ls*np.roll(Ls,1))))<.1))
    if pitched:
        hip=s.roof=='hipped' or s.roof=='flat' and (kind=='villa' or k//19%3!=0)
        steep=not hip and k%3==1
        russian.pitched(a,r,top,hip,27 if k//59%7<3 and kind!='aged' else 11,tex,0,steep,roof_col=5)
        if kind!='villa' and k//17%5 and max(abs((edges*np.roll(edges,1,axis=0)).sum(1)/(Ls*np.roll(Ls,1))))<.1:
            j=int(Ls.argmax())
            a.wall(r.mean(axis=0),edges[j]/Ls[j])
            p=Ls[j]*(.18 if k%2 else -.18)
            q=-Ls.min()*.09
            Z=top+min(4.5,Ls.min()*(.42 if steep else .24))+.54
            a.box(p-.23,p+.23,q-.21,q+.21,top,Z,29,10,True)
            a.box(p-.30,p+.30,q-.26,q+.26,Z,Z+.14,7,3,True)
    if grand:mdcentral.crown(a,r,edges,Ls,front,top,k,colors,m,mats,lite)
    a.flush(m,mats,colors,mdnorth.MAT if north else MAT)
    return pitched

def wall_height(s):
    return 1.16+.095*(s.ps_yard[5]//17%5)

def front_objects(s,c,u,n,w,gap,off,opened,k,clear):
    """Fit a roofed well alongside a gate and a pergola over a clear drive."""
    out=[]
    def fits(p,W,D):
        return clear(np.array([p+x*u+y*n for x in np.linspace(-W/2,W/2,math.ceil(W/.55)+1)
                              for y in np.linspace(-D/2,D/2,math.ceil(D/.55)+1)]))
    if w>7 and k//47%100<(5 if s.md_zone in CITY else 24):
        side=-1 if off>0 else 1
        along=side*(w*.5-1.24)
        if abs(along-off)>yards.HALF_SPAN+1.1:
            for dist in (-1.02,1.09):
                if dist>0 and gap<3.4:continue
                p=c+u*along+n*dist
                if fits(p,1.72,1.53):
                    out.append(('md_well',p,u,1.72,1.53,k))
                    break
    if opened and gap>4.55 and k//73%100<(74 if s.south_local else 48) and abs(off)+2.5<w/2:
        p=c+u*off+n*1.96
        if fits(p,4.42,2.94):out.append(('md_vine',p,u,4.42,2.94,k))
    return out

def layout(s):
    c,u,w,off,angle,k,profile,sides=s.ps_yard[:8]
    out=list(s.md_props or ())
    if len(sides)<3 or w<8 or k//67%6==0:return out
    n=np.array([-u[1],u[0]])
    depth=sides[0][2]
    available=depth-max((s.ring-c)@n)-.92
    if available<1.86:return out
    for i in range(2 if w>11.5 and k//159%3 else 1):
        kind=('kitchen','shed','md_cellar')[(k//97+i)%3]
        if s.south_local and not i and k//53%5<2:kind='md_cellar'
        W=min(w*.38,2.6 if kind=='md_cellar' else 4.25)
        D=min(available,2.85)
        side=(1 if k%2 else -1)*(1 if not i else -1)
        p=c+u*side*(w/2-.54-W/2)+n*(depth-.46-D/2)
        out.append((kind,p,u,W,D,k+i))
    return out

def well(a,c,u,w,d,k,z):
    a.wall(c,u)
    # Octagonal open stone drum, recessed water and a raised coping.
    for i in range(8):
        t,T=math.tau*i/8,math.tau*(i+1)/8
        def pt(r,v,h):return a.pt(r*math.cos(v),-r*math.sin(v),z+h)
        for r,h,H,col in [(.59,-.19,.77,0),(.65,.77,.92,2)]:
            a.q([pt(r,t,h),pt(r,T,h),pt(r,T,H),pt(r,t,H)],28,col)
        a.q([pt(.65,t,.92),pt(.65,T,.92),pt(.43,T,.92),pt(.43,t,.92)],7,2)
        a.q([pt(.43,T,.57),pt(.43,t,.57),pt(.43,t,.92),pt(.43,T,.92)],7,7)
    a.box(-.43,.43,-.43,.43,z+.51,z+.57,7,11,True)
    for sign in (-1,1):
        x=sign*.651
        a.box(x-.054,x+.054,-.064,.064,z-.15,z+2.26,7,1,True)
        a.box(x-.095,x+.095,-.098,.098,z+1.94,z+2.11,7,2,True)
        gable=[a.pt(.836*sign,q,Z+z) for q,Z in ((.721,2.),(-.721,2.),(-.012,2.535),(.012,2.535))]
        a.q(gable if sign>0 else gable[::-1],7,1)
        a.q(gable[::-1] if sign>0 else gable,7,6)
        y=sign*.75
        pts=[a.pt(p,q,h) for p,q,h in [(-.85,y,z+2.01),(.85,y,z+2.01),(.85,0,z+2.55),(-.85,0,z+2.55)]]
        a.q(pts,11,5);a.q(pts[::-1],7,6)
        a.box(-.85,.85,y-.035,y+.035,z+1.94,z+2.03,7,2,True)
        a.panel(-sign*.85,sign*.85,y+sign*.043,z+1.94,z+2.03,20,4)
    a.box(-.86,.86,-.04,.04,z+2.51,z+2.60,7,5,True)
    a.box(-.77,.83,-.085,.085,z+1.52,z+1.66,0,6,True)
    if not a.lite:
        a.box(.78,.83,-.027,.027,z+1.29,z+1.55,7,3,True)
        a.box(-.016,.016,-.016,.016,z+1.19,z+1.52,7,6,True)
        a.box(-.115,.115,-.115,.115,z+.96,z+1.2,7,12,True)
        a.box(-.13,.13,-.13,.13,z+1.19,z+1.23,7,3,True)
        a.box(.74,.79,-.027,.027,z+1.27,z+1.33,7,6,True)

def annex(a,kind,c,u,w,d,k,z):
    if kind=='md_well':return well(a,c,u,w,d,k,z)
    if kind=='kitchen':return tj.kitchen(a,c,u,w,d,k,z)
    if kind=='md_vine':
        import oshart
        oshart.vine(a,c,u,w,d,k,z)
        # Raise the vine canopy for vehicles and retain the post feet.
        a.faces=[([(x,y,h+.86 if h>z+1 else h) for x,y,h in pts],t,col) for pts,t,col in a.faces]
        return
    a.wall(c,u)
    x=w/2;y=d/2
    if kind=='shed':
        a.box(-x,x,-y,y,z-.23,z+2.01,29,10,True)
        a.box(-x-.12,x+.12,-y-.10,y+.10,z+2.01,z+2.18,11,5,True)
        a.panel(-.83,.83,y+.03,z,z+1.86,0,6)
        if not a.lite:
            for i in (-1,1):a.panel(i*.42-.38,i*.42+.38,y+.045,z+.42,z+.52,7,3)
    else:
        # Earth-covered cellar with a stepped stone portal and inclined double hatch.
        a.box(-x,x,-y,y,z-.24,z+.57,28,0,True)
        a.box(-x,x,-y,.05,z+.57,z+1.06,28,0,True)
        a.box(-x+.12,x-.12,-y,-.4,z+1.06,z+1.35,7,15,True)
        for i in (-1,1):
            a.box(i*(x-.14)-.14,i*(x-.14)+.14,-y,y,z+.57,z+.74,28,2,True)
            X=i*(x-.31)
            a.q([a.pt(p,q,t) for p,q,t in [(min(0,X),y,z+.59),(max(0,X),y,z+.59),
                   (max(0,X),-.4,z+1.38),(min(0,X),-.4,z+1.38)]],0,6 if i==1 else 1)
        a.box(-x,x,-.47,-.35,z+1.31,z+1.48,7,2,True)

def courtyard(m,s,g,lite,mats):
    yard=s.ps_yard
    k=yard[5];h=wall_height(s)
    colors=palette(s.md_zone,'stone',k)
    colors[3]=('243c43','2d4240','452b2c','384459')[k//137%4]
    gate=23+k//71%4
    for j,run in enumerate([yard[:7],*yard[7]]):
        a=tj.Kit(lite)
        w,off,angle=run[2:5]
        def post(x,d,H):
            a.box(x-d,x+d,-d,d,-.19,H,28,0,True)
            a.box(x-d-.04,x+d+.04,-d-.04,d+.04,H,H+.09,7,2,True)
        def span(l,r):
            if r-l<.01:return
            count=max(1,round((r-l)/2.88))
            iron=k//31%3!=0 and not j and not (s.md_zone in ('Orhei','Codrii') and k//113%4)
            for i in range(count):
                x=l+(r-l)*i/count;X=l+(r-l)*(i+1)/count
                z=h*.42 if iron else h
                a.box(x,X,-.065,.07,-.19,z,28,0,True)
                a.box(x,X,-.094,.092,z,z+.055,7,2,True)
                if i:post(x,.087,h+.016)
                if not iron:continue
                for H in (z+.12,h-.06):a.box(x,X,-.032,.032,H,H+.04,7,3,True)
                n=max(2,round((X-x)/(.43 if lite else .21)))
                for p in np.linspace(x,X,n,endpoint=False)+(X-x)/n*.5:
                    a.box(p-.018,p+.018,-.018,.018,z+.055,h+.04,7,3,True)
                if not lite:
                    for p in np.linspace(x,X,4,endpoint=False)+(X-x)/8:
                        R=min(.18,(X-x)/10);Z=(z+h)/2+.05
                        for side in (-1,1):
                            for dy in (-.18,.18):
                                a.q([a.pt(u,.042,v) for u,v in [(p-.024,Z+dy),(p+.024,Z+dy),
                                     (p+side*R+.024,Z),(p+side*R-.024,Z)]],7,3)
        if j:span(-w/2,w/2)
        else:
            gap=yards.HALF_SPAN
            span(-w/2,off-gap);span(off+gap,w/2)
            for sign in (-1,1):
                x=off+sign*gap
                if s.md_zone in ('Orhei','Codrii') and k//97%3:
                    post(x,yards.PILLAR,h+.54)
                    a.box(x-.15,x+.15,-.15,.15,h+.63,h+.79,28,0,True)
                    a.box(x-.09,x+.09,-.09,.09,h+.79,h+.9,7,2,True)
                else:post(x,yards.PILLAR,h+.24)
                a.wall((x-sign*yards.PILLAR,0),(0.,1.) if angle else (-sign,0.))
                L=gap-yards.PILLAR-.022
                a.box(0,L,-.054,.054,.035,h+.125,gate,4,True)
                if not lite:
                    for p in (.03,L-.09):
                        a.box(p,p+.06,-.072,.072,.035,h+.14,7,3,True)
                    a.box(L-.18,L-.11,-.088,.088,h*.53,h*.7,7,9,True)
                a.wall((0.,0.),(1.,0.))
        pts=yards.transform(np.array([f[0] for f in a.faces],float),run,g)
        a.faces=[(p,t,col) for p,(_,t,col) in zip(pts,a.faces)]
        a.flush(m,mats,colors,MAT)
    import oshart
    for kind,*args in yard[8] if len(yard)>8 else ():
        a=tj.Kit(lite)
        annex(a,kind,*args)
        palette_yard=colors.copy()
        if kind=='md_well':palette_yard[5]=('2379a1','963a37','1f6f62','395996')[k//19%4]
        a.flush(m,mats,oshart.COLORS if kind=='md_vine' else palette_yard,MAT)
