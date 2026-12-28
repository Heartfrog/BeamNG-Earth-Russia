"""Tajik residential scenery. Fit bays to real edges and share decisions between both LODs."""
from functools import lru_cache
import numpy as np
import arcade,armenia as shared,gehomes,russian,yards

MAT='bne_tj_homes'
HOUSES=('lime','mud','brick','veranda','manor','stone','aged','terrace')
FLATS=('panel','pastel','screen','glazed','rosette','gold','frame','shop','court')
# Approximate architectural regions. They do not define international boundaries.
REGIONS={
 'Dushanbe':('manor brick veranda lime terrace manor','gold gold glazed screen pastel court shop'),
 'Hisor':('lime veranda brick terrace manor','pastel panel rosette glazed'),
 'Sughd':('brick veranda brick terrace lime','screen pastel rosette glazed shop'),
 'Khatlon':('mud lime mud veranda brick','pastel screen panel rosette'),
 'Zeravshan':('stone brick terrace lime','panel rosette glazed'),
 'Rasht':('lime stone veranda terrace','panel glazed pastel'),
 'West Pamir':('stone terrace stone lime','panel rosette pastel'),
 'East Pamir':('stone lime lime mud','panel pastel glazed')}
PAMIR=('West Pamir','East Pamir')
ART=(14,20,21,22)
SIGNS=(12,13,16,17,18,19)
UV=np.concatenate([gehomes.UV,gehomes.UV]).copy()
UV[:,:,0]=(UV[:,:,0]+(np.arange(32)[:,None]>=16))*.5
# Turn and crop the chipped plaster within its own cell to vary exposed brick.
damage=UV[15].copy()
UV=np.concatenate([UV,np.array([damage[[1,0,3,2]],damage[[2,3,0,1]],damage[[3,2,1,0]]])])


@lru_cache(8192)
def zone(y,x):
    if y is None or x is None or not (36.5<y<41.2 and 67.2<x<75.3):return ''
    if russian.borders().at(float(y),float(x))!='TJ':return ''
    if 38.46<y<38.69 and 68.65<x<68.91:return 'Dushanbe'
    if y>=39.78:return 'Sughd'
    if y>=39.13 and x<69.34:return 'Zeravshan'
    if x>70.24 and y<39.49:
        import pamirland
        if district:=pamirland.district(y,x):return district
    if y<38.4 or (y<38.62 and x>69.37):return 'Khatlon'
    if x>69.57 or y>39.04:return 'Rasht'
    return 'Hisor'


def inside(lat,lon):
    return all(c=='TJ' for c in russian.borders().codes_at(np.column_stack((lat,lon))))


def choose(s,lo,hi):
    region=s.tj_zone
    if not region:return ''
    court=bool(s.holes)
    if court and (s.floors<3 or s.roof!='flat' or sum(map(len,s.holes))>72):return ''
    # Thick stone plinths can span the downhill side of a compact hillside house.
    relief=lo
    if s.pam_use=='chid' and hi-lo<=6 and s.floors<=2:
        relief=max(lo,hi-3.)
    family=shared.family(s,relief,hi,s.tj_residential,courtyard=court)
    if not family:return ''
    if court:return 'court'
    k=shared.seed(s)
    houses,flats=REGIONS[region]
    if family=='house':
        if s.tj_rural and region!='Dushanbe' and k//41%100<5:return 'aged'
        options=houses.split()*3+['lime','brick','veranda']
        if s.floors==2:
            options=[p for p in options if p!='mud']
            if region not in PAMIR:options+=['manor']*(7 if region in ('Dushanbe','Hisor','Sughd') else 3)
        else:
            options=[p for p in options if p!='manor']
            if s.tj_rural and region in ('Khatlon','Hisor','Sughd'):options+=['mud']*3
    else:
        if s.tj_mixed:return 'shop'
        if not s.shop and s.floors>=4 and k//47%100<4:return 'frame'
        if s.floors>=12:options=['gold','glazed','court','gold','screen']
        else:options=flats.split()*3+['panel','pastel','screen','glazed','rosette']
    return options[k//101%len(options)]


class Kit(arcade.Kit):
    def flush(self,m,mats,colors,material=MAT):
        if not self.faces:return
        p,t,c=zip(*self.faces)
        m.quads(np.asarray(p,float),UV[np.where(np.asarray(t)==51,7,t)],np.asarray(c,np.int64),
                [(mats.index(material),tuple(bytes.fromhex(j))+(255,)) for j in colors])


def palette(region,kind,k):
    wall=('f7e8c8','ffc6a0','f7dc8e','efb7bf')[k//37%4]
    trim=('296969','934535','306490','865f42','687d5c')[k//73%5]
    if kind in ('lime','terrace'):wall=('fffdf2','fff4d7','f7f2e8')[k//113%3]
    if kind in ('manor','gold','court'):wall,trim=('fff2d4','f8ebcc','f5e4ca')[k//29%3],'bb8339'
    if kind=='frame':trim='8f8980'
    if kind in ('panel','aged'):wall=('d1c6b8','e0d1b9','c7c4bb','e0dfd6')[k//67%4]
    if kind=='brick':wall=('b8573c','df8059','ce6a4a','bb603f')[k//71%4]
    if kind=='mud':wall=('dbb88b','c99868','e3c49c')[k//61%3]
    if kind=='stone':wall=('b2a38e','c2b4a4','9d948c')[k//53%3]
    if kind=='veranda':wall=('fff6d9','ffdfa9','eed2bd')[k//83%3]
    if region in PAMIR and kind in HOUSES:trim=('497280','7d503d','406255')[k//11%3]
    roof=('25669f','2b7350','90323e','b4bec3')[k//59%4]
    return [wall,trim,'fff5db','283235','ffffff',roof,'72412c','938e84','b2cdd6',
            'e5ba64','cb7550','303338','809ba7','e6c8ab','d0ab80','68894b']


def veranda(a,L,base,h,kind,k):
    """One continuous carved porch, with a taller central portico on villas."""
    manor=kind=='manor'
    centre=manor or kind=='terrace'
    span=min(L-.46,5.4 if manor else L*(.66 if centre else .94))
    x=(L-span)*.5
    d=1.22 if manor else 1.02
    top=base+(2 if manor else 1)*h-.32
    count=4 if manor and span>=4.6 else 2 if manor else max(3,round(span/3)+1)
    col=2 if manor else 6
    a.box(x,x+span,.02,d+.15,top,top+.19,11,1 if manor else 5,True)
    a.box(x,x+span,.02,d+.09,base-.24,base-.105,1,7,True)
    for p in np.linspace(x+.16,x+span-.16,count):
        a.box(p-.094,p+.094,d-.18,d,base-.11,top,7,col,True)
        if not a.lite:
            for z,w in ((base-.1,.14),(base+.17,.117),(top-.47,.115),(top-.28,.15)):
                a.box(p-w,p+w,d-.09-w,d-.09+w,z,z+.14,7,1 if manor else 13,True)
            a.panel(p-.08,p+.08,d+.012,base+.37,top-.53,31,4)
    for i in range(count-1):
        w=span/(count-1)
        a.panel(x+w*i,x+w*(i+1),d+.16,top-.12,top+.18,31 if not manor else 7,4 if not manor else 9)
    if manor:
        a.box(x+.26,x+span-.26,.08,d+.17,top+.19,top+.39,7,2,True)
        if not a.lite:a.panel(L/2-.45,L/2+.45,d+.18,top-.48,top+.41,ART[k//97%4],4)


def screen(a,x,X,z,Z,k):
    a.panel(x,X,.28,z,Z,30,4)
    if a.lite:return
    for p in (x,X):a.box(p-.055,p+.055,.035,.37,z,Z,7,2)
    a.box(x,X,.02,.37,z,z+.14,7,2)
    if k%2:
        p=(x+X)/2
        a.box(p-.045,p+.045,.28,.36,z,Z,7,2)


def draw(m,s,r,z0,top,lite,mats,kind,profile=None,region=None,pitch=False):
    a=Kit(lite)
    k=shared.seed(s)
    colors=profile.palette(region,kind,k) if profile else palette(s.tj_zone,kind,k)
    turkmen=bool(getattr(s,'tm_zone',None))
    home=kind in HOUSES
    n=s.floors
    base=top-s.height+.16
    h=(top-base)/n
    edges=np.roll(r,-1,axis=0)-r
    lengths=np.linalg.norm(edges,axis=1)
    front=s.front if s.front in range(len(r)) and lengths[s.front]>4.5 else int(lengths.argmax())
    porch=kind in ('veranda','manor','terrace')
    gold=kind in ('gold','court')
    shop=not home and (kind=='shop' or s.shop or s.tj_mixed)
    tile={'mud':27,'stone':28,'limestone':28,'brick':29,'panel':3,'glazed':3,'manor':1,'gold':1,'frame':7}.get(kind,7)
    motif=ART[k//127%4]
    for ring in [r]+list(s.holes or ()):
        for j,vec in enumerate(np.roll(ring,-1,axis=0)-ring):
            L=np.linalg.norm(vec)
            if L<.1:continue
            a.wall(ring[j],vec/L)
            main=ring is r and j==front
            end=ring is r and not main and (L<max(lengths)*.66 or abs(vec@edges[front])<.24*L*lengths[front])
            bays=max(1,round(L/((2.85 if home else 3.35)+.115*(k//23%5-2))))
            w=L/bays
            entry=bays//2 if bays<4 or porch else (1 if k%2 else bays-2)
            a.panel(0,L,0,z0,base,28,7)
            a.box(0,L,0,.14,top-.15,top+.015,7,5 if home else 1)
            if profile and end and profile.mural(a,L,base,top,h,kind,k,j,region):continue
            if main and gold and not turkmen and L>9:
                # A framed central bay extends above the roofline on newer blocks.
                width=min(L*.30,7.4)
                x=(L-width)/2
                a.box(x,x+width,-.21,.26,top-.3,top+.7,1,2,True)
                a.box(x-.14,x+width+.14,-.3,.35,top+.7,top+.87,7,1,True)
                a.panel(x+.1,x+width-.1,.274,top+.03,top+.58,31,4)
            if home:
                a.panel(0,L,.016,base,base+.33,28,7)
                if main and porch:veranda(a,L,base,h,kind,k)
            if gold or kind=='manor':
                a.box(0,L,.008,.23,top-.33,top-.16,7,2)
            if kind in ('panel','glazed','frame','gold','manor','court','shop','green'):
                for f in range(1,n):
                    z=base+f*h
                    if kind=='frame' or f==1 or (not lite and (not gold or f%3==0)):
                        a.box(0,L,.006,.13,z-.12,z+.035,7,7 if kind=='frame' else 1 if gold else 2)
            for i in range(bays):
                x=i*w;X=x+w;c=x+.5*w
                key=k//43+j*97+i*41
                entrance=main and (i==entry if home or bays<10 else i%6==2)
                accent=gold and (i==0 or i==bays-1 or (i+k//103)%6==2)
                if kind=='frame' or accent:
                    a.box(x,x+min(.18,w*.3),.015,.18,base,top-.15,7,7 if not gold else 1)
                for f in range(n):
                    z=base+f*h;Z=z+h
                    v=(key+f*269+k//701)%103
                    door=entrance and f==0
                    store=main and shop and f==0 and not door
                    worn=(kind=='aged' and v%4!=0) or (kind=='panel' and v%5==0)
                    col=7 if kind=='frame' else 13 if accent else 0
                    if kind=='color':
                        col=(0,1,1,0,13,0)[(i//2+j+k//37+f//4)%6]
                    if kind=='pastel' and (i+k//11)%6==2:col=2
                    if profile and region in profile.DESERT and kind=='panel':worn=v%5<3
                    if worn:
                        wear=(15,32,33,34)[(key//3+v//5+f)%4]
                        a.panel(x,X,0,z,Z,wear,col)
                    else:a.panel(x,X,0,z,Z,tile,col)
                    if w<1.5:continue
                    if kind=='frame':
                        a.panel(x+.18,X-.17,.023,z+.13,Z-.19,7,11)
                        if v%5 and not door:
                            a.panel(x+.18,X-.17,.05,z+.13,z+.36+(v%4)*.38,29,10)
                        continue
                    if not home and not (store or door) and w>2.05:
                        if not profile and end and i==bays//2 and (kind in ('rosette','screen','court') or k%4==0):
                            a.panel(x+.17,X-.17,.19,z+.08,Z-.18,motif,4)
                            continue
                        if profile and region=='Tashkent' and kind in ('screen','rosette','panel') and f and not end and (i+k//61)%5 in (1,2):
                            profile.lattice(a,x+.09,X-.09,z+.06,Z-.08,k)
                            continue
                        if kind=='screen' and (i+k//67)%4==1:
                            screen(a,x+.17,X-.17,z+.075,Z-.18,key)
                            continue
                    mode=''
                    if not home and f and not end and w>2.25:
                        rhythm=(i+k//41)%4
                        if kind=='glazed' and rhythm!=3:mode='enclosed'
                        elif kind=='color' and rhythm in (1,2):mode='glass' if key%2 else 'enclosed'
                        elif (gold or kind=='green') and rhythm in (1,2):mode='bay' if key%2 else 'glass'
                        elif rhythm==0 or (kind=='panel' and rhythm==1):
                            mode=('enclosed','solid','enclosed','iron')[v%4]
                    if mode:
                        depth=.72+.11*(key%4)
                        shared.balcony(a,x+.15,X-.15,z,Z,depth,mode,v)
                        if mode=='enclosed' and not lite:
                            window=(v//3+key//7+f)%4
                            a.panel(x+.19,X-.19,depth-.011,z+1.05,Z-.17,(4,8,6,9)[window],(4,8,12,13)[v//4%4])
                            if window!=2:
                                split=c+(.12*w if window==1 else -.14*w)
                                a.panel(split-.03,split+.03,depth+.005,z+1.025,Z-.13,7,6 if window==0 else 2)
                        if mode in ('bay','enclosed','glass'):continue
                    span=min(w*.29,.97 if gold or kind=='manor' else .77)
                    cap=Z-(.86 if store else .52)
                    if door:
                        a.panel(c-span,c+span,.055,z-.16,cap,10,4)
                        if not porch:a.box(c-span-.13,c+span+.13,.02,.7,cap,cap+.13,7,5 if home else 1)
                    elif store:
                        a.panel(x+.18,X-.16,.055,z+.15,cap,8,4)
                        t=SIGNS[(i//2+k//79)%6] if i%2==0 or bays==2 else 7
                        a.panel(x+.13,X-.11,.1,cap+.04,Z-.18,t,4 if t!=7 else 1)
                        if not lite:a.box(x+.15,X-.13,.06,.49,cap-.085,cap+.025,7,1,True)
                    else:
                        sill=z+(.16 if mode else .57 if gold else .77)
                        a.panel(c-span,c+span,.052,sill,cap,(4,6,9,4)[v%4],8 if v%6==0 else 4)
                        if not lite and (home or f<2):
                            a.box(c-span-.08,c+span+.08,.02,.16,sill-.1,sill,7,2)
                            if home and kind not in ('mud','aged'):
                                a.box(c-span-.1,c+span+.1,.02,.16,cap,cap+.13,7,1)
                            if kind=='aged' and v%3==0:
                                for z_ in (sill+.1,cap-.27):a.panel(c-span,c+span,.082,z_,z_+.18,0,6)
                        if not lite and f and not home and not mode and w>2.6 and v%(8 if profile else 14)==1:
                            a.box(c+span-.24,c+span+.29,.07,.34,sill-.4,sill-.06,11,2,True)
                            if turkmen:
                                # Grille and compressor bracket on existing clear window bays.
                                for row in range(3):
                                    low=sill-.335+.075*row
                                    a.panel(c+span-.18,c+span+.13,.346,low,low+.035,7,3)
                                a.box(c+span-.26,c+span+.31,0,.35,sill-.44,sill-.4,7,7,True)
    flat=profile.parapet(s,kind,k) if profile else s.tj_zone in PAMIR
    pitched=home and len(r)==4 and min(lengths)>3 and (s.roof in ('hipped','gabled') or
        ((pitch if profile else s.tj_pitch) and s.roof=='flat' and not flat and
         max(abs((edges*np.roll(edges,1,axis=0)).sum(1)/(lengths*np.roll(lengths,1))))<.08))
    if (turkmen and kind=='green' and pitch and s.roof=='flat' and not s.holes and len(r)==4
            and min(lengths)>5 and max(abs((edges*np.roll(edges,1,axis=0)).sum(1)/(lengths*np.roll(lengths,1))))<.09):
        pitched=True
    if pitched:
        hip=s.roof=='hipped' or (s.roof=='flat' and (kind in ('manor','green') or k//19%3!=0))
        russian.pitched(a,r,top,hip,11,tile,0,s.tj_zone=='Rasht' and not hip,roof_col=5)
    elif home and s.roof=='flat' and flat:
        for p,v,L in zip(r,edges,lengths):
            a.wall(p,v/L)
            a.box(0,L,-.17,.02,top+.02,top+.32,tile,0,True)
    if profile and not (turkmen and pitched):profile.rooftop(a,s,r,edges,lengths,top,k,kind)
    if profile:profile.flush_murals(a,m,mats)
    a.flush(m,mats,colors,profile.MAT if profile else MAT)
    return pitched


def wall_height(s):
    if not getattr(s,'tj_zone',None) or s.ps_yard is None:return None
    return 2.10+.13*(s.ps_yard[5]//61%4)


def finish(region,k):
    if region in PAMIR:
        return 28,23+k//47%4,('aa9780','c1b199','91897d','b5a490')[k//81%4]
    if region in ('Sughd','Zeravshan') and k//31%4<3:
        return 29,25+k//47%2,('e5b280','c5825d','e3bb88')[k//81%3]
    warm=region in ('Khatlon','Hisor','Rasht')
    texture=((28,28,7) if region in PAMIR else (7,27,27,29) if warm else (7,29,1,27))[k//73%(3 if region in PAMIR else 4)]
    gate=23+k//47%4
    color={1:'ebd3af',7:'f5e5c8',27:'d7ac80',28:'b4aa99',29:'da9064'}[texture]
    return texture,gate,color


def outbuildings(s,c,u,n,width,depth,available,seed):
    if s.tj_zone in PAMIR or available<1.94 or width<8:return []
    # Allocate from opposite rear corners. Both use gardens.fit's sampled terrain.
    count=2 if width>=11.4 and available>2.3 and seed//59%100<49 else 1
    result=[]
    for i in range(count):
        side=(1 if seed%2 else -1)*(1 if not i else -1)
        kind='kitchen' if (seed//31%3==0)^bool(i) else 'vine'
        w=min(width*.41,4.35 if kind=='kitchen' else 5.75)
        d=min(available,2.6 if kind=='kitchen' else 3.55)
        pos=c+u*(width/2-.55-w/2)*side+n*(depth-.45-d/2)
        result.append((kind,pos,u,w,d,seed+i))
    return result


def kitchen(a,c,u,w,d,k,z):
    a.wall(c,u)
    x=w/2;y=d/2
    a.box(-x,x,-y,-y+.15,z-.18,z+2.05,29,10,True)
    for xx in (-x,x-.1):
        a.box(xx,xx+.1,y-.1,y,z-.19,z+2.05,7,6,True)
    a.box(-x,x,-y,-y+.58,z-.15,z+.9,27,13,True)
    a.box(-x,x,-y+.15,-y+.6,z+.9,z+.97,7,2,True)
    a.box(-x-.05,x+.05,-y-.05,y+.05,z+2.05,z+2.23,11,5,True)
    a.box(-x+.19,-x+.61,-y+.16,-y+.55,z+.97,z+2.77,29,10,True)
    if not a.lite:
        a.box(-x+.1,-x+.69,-y+.1,-y+.61,z+2.77,z+2.86,7,7,True)
        a.panel(-x+.25,-x+.56,-y+.56,z+1.03,z+1.3,7,11)
        a.panel(-x+.72,x-.13,-y+.16,z+1.,z+1.41,31,4)


def courtyard(m,s,g,lite,mats,profile=None,region=None):
    yard=s.ps_yard
    k=yard[5]
    h=profile.wall_height(s) if profile else wall_height(s)
    tex,gate,wall=profile.finish(region,k) if profile else finish(s.tj_zone,k)
    colors=profile.palette(region,'lime',k) if profile else palette(s.tj_zone,'lime',k)
    material=profile.MAT if profile else MAT
    colors[0]=wall
    colors.append('f4bc22')  # Above-ground gas line
    colors[1]=('96634a','b78554','754333','bb9679')[k//97%4]
    colors[3]=('21565a','512532','25394c','324a41')[k//137%4]
    if getattr(s,'tm_zone',None):
        colors[1]=('d6bc92','d6b578','e6cd9e','eddfbd')[k//97%4]
        colors[3]='164a3c'
    for index,run in enumerate([yard[:7],*yard[7]]):
        a=Kit(lite)
        _,_,w,offset,angle,_,_=run
        def post(x,width,H):
            a.box(x-width,x+width,-width,width,-.19,H,1,1,True)
            a.box(x-width-.04,x+width+.04,-width-.04,width+.04,H,H+.11,7,2,True)
        def span(left,right):
            cuts=[left]+[p for p in (-w/4,0,w/4) if left+.05<p<right-.05]+[right]
            for lo,hi in zip(cuts,cuts[1:]):
                count=1 if lite else max(1,round((hi-lo)/3.6))
                for q in range(count):
                    x=lo+(hi-lo)*q/count
                    X=lo+(hi-lo)*(q+1)/count
                    a.box(x,X,-.075,.045,-.19,h,tex,0,True)
                    if not lite:
                        a.box(x,X,-.095,.09,h-.06,h+.045,7,1,True)
                        a.panel(x,X,.054,0,.24,28,7)
                        if x>left+.2:post(x,.095,h+.045)
        if index:span(-w/2,w/2)
        else:
            gap=yards.HALF_SPAN
            span(-w/2,offset-gap)
            span(offset+gap,w/2)
            for side in (-1,1):
                x=offset+side*gap
                post(x,yards.PILLAR,h+.22)
                if not lite:a.panel(x-.11,x+.11,.135,h-.16,h+.06,ART[k//71%4],4)
                a.wall((x-side*yards.PILLAR,0),(0.,1.) if angle else (-side,0.))
                length=gap-yards.PILLAR-.022
                a.box(0,length,-.054,.054,.035,h+.125,gate,4,True)
                if not lite:
                    for p in (.04,length-.095):
                        a.box(p,p+.055,-.074,.074,.045,h+.14,7,6 if gate<25 else 3,True)
                    for z in (.12,h-.055):
                        a.box(.10,length-.10,-.074,.074,z,z+.065,7,6 if gate<25 else 9,True)
                    a.box(length-.19,length-.11,-.089,.089,.98,1.18,7,9,True)
                    # Paired inset rosettes and fine brass borders on the gate panels.
                    if k//19%3:
                        for face in (-1,1):
                            a.panel(length*.5-face*.235,length*.5+face*.235,.082*face,
                                    h*.69-.24,h*.69+.24,ART[k//17%4],4)
                a.wall((0.,0.),(1.,0.))
            # Raise the pipe over the opening. Supports stay on the masonry piers.
            if profile:profile.entrance(a,run,h,k)
            if (profile or s.tj_zone not in PAMIR) and k//31%5<3 and abs(offset)+gap+(.52 if profile else .22)<w/2:
                if profile:gap+=.26  # Clear the full arch and keep the double gate open.
                z=h-.31;H=max(4.82,max(h+.48,3.18)+.57*gap+.25) if profile else 4.68
                def pipe(x,X,b,t):
                    a.box(x,X,.228 if profile else .198,.354 if profile else .324,b,t,7,16,True)
                pipe(offset-gap-.064,offset+gap+.064,H,H+.128)
                for side in (-1,1):
                    x=offset+side*gap
                    pipe(x-.064,x+.064,z,H)
                    left,right=sorted((x,side*(w/2-.09)))
                    pipe(left,right,z,z+.128)
                    if not lite:
                        for Z in (z+.2,H-.26):a.box(x-.084,x+.084,.18,.34,Z,Z+.062,7,11,True)
                        a.box(x-.05,x+.05,.1,.26,z+.36,z+.44,7,11,True)
                        end=side*(w/2-.16)
                        pipe(end-.064,end+.064,-.18,z)
        points=yards.transform(np.asarray([face[0] for face in a.faces],float),run,g)
        a.faces=[(p,t,col) for p,(_,t,col) in zip(points,a.faces)]
        a.flush(m,mats,colors,material)
    if not profile and s.tj_zone in ('Sughd','Zeravshan') and k//37%5<3:
        import sughdart
        sughdart.gate(m,mats,yard[:7],g,k,h,lite)
    if len(yard)>8:
        import oshart
        for kind,*args in yard[8]:
            a=Kit(lite)
            if kind in ('shed','tm_yurt') and getattr(s,'tm_zone',None):
                profile.annex(a,kind,*args)
                a.flush(m,mats,colors,material)
            elif kind=='vine':
                oshart.vine(a,*args)
                a.flush(m,mats,oshart.COLORS,material)
            else:
                kitchen(a,*args)
                a.flush(m,mats,colors,material)
