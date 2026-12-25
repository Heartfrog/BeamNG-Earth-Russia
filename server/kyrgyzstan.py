"""Kyrgyz residential modules. Map geometry and the same seed drive both LODs."""
from functools import lru_cache
import numpy as np
import armenia as shared
import azerbaijan as az
import kazakhstan as kz
import russian

MAT='bne_kg_homes'
HOUSES=('lime','adobe','brick','veranda','manor','timber','farm','porch')
FLATS=('panel','screen','glazed','worn','court','bay','frame','terrace')
# Weighted architectural catchments, not administrative boundaries.
REGIONS={
    'Bishkek': ('brick manor veranda lime manor', 'court screen glazed panel bay bay'),
    'Chuy': ('lime brick veranda farm adobe', 'panel glazed worn court'),
    'Talas': ('lime farm porch brick farm', 'worn panel glazed'),
    'South': ('adobe veranda brick veranda manor', 'screen terrace panel screen bay'),
    'Batken': ('adobe lime brick adobe veranda', 'screen worn terrace'),
    'Naryn': ('farm porch lime porch farm', 'panel worn glazed'),
    'Issyk-Kul': ('veranda timber lime manor veranda', 'terrace bay glazed panel'),
    'Karakol': ('timber porch timber veranda timber', 'glazed panel worn court'),
}

@lru_cache(8192)
def zone(y,x):
    if y is None or x is None or not (39.1<y<43.3 and 69.1<x<80.4):return ''
    if russian.borders().at(float(y),float(x))!='KG':return ''
    if 42.77<y<42.97 and 74.43<x<74.76:return 'Bishkek'
    if 42.32<y<42.67 and 78.14<x<78.81:return 'Karakol'
    if y>41.91 and x>75.8:return 'Issyk-Kul'
    if y>42.17:return 'Talas' if x<73.05 else 'Chuy'
    if x<72.13 and y<40.45:return 'Batken'
    if x>74.5 or (x>73.5 and y>41.7):return 'Naryn'
    return 'South'

def inside(lat,lon):
    return all(c=='KG' for c in russian.borders().codes_at(np.column_stack((lat,lon))))

def choose(s,lo,hi):
    region=s.kg_zone
    if not region:return ''
    court=bool(s.holes)
    if court and (s.floors<3 or s.roof!='flat' or sum(map(len,s.holes))>72):return ''
    family=shared.family(s,lo,hi,s.kg_residential,courtyard=court)
    if not family:return ''
    if court:return 'court'
    k=shared.seed(s)
    homes,flats=REGIONS[region]
    if family=='house':
        pool=list(HOUSES)+homes.split()*3
        if region not in ('Karakol','Issyk-Kul','Naryn','Talas'):pool.remove('timber')
        if s.floors==1:pool=[p for p in pool if p!='manor']
        else:pool=[p for p in pool if p not in ('adobe','farm','porch')]
        if not s.kg_rural or region=='Bishkek':pool=[p for p in pool if p not in ('farm','adobe')]
        if region in ('Naryn','Issyk-Kul'):pool+=['timber','timber','porch','timber','veranda']
        if region in ('South','Batken'):
            pool+=['brick','brick','veranda','brick','lime']
            if s.floors==1 and s.kg_rural:pool+=['adobe']*5
    elif s.floors>12:pool=['bay','glazed','court','bay']
    elif s.floors>=4 and k//31%100<3:return 'frame'
    else:pool=[p for p in FLATS if p!='frame']+flats.split()*3
    return pool[k//101%len(pool)]

class Kit(az.Kit):
    material=MAT

def palette(region,kind,k):
    wall=('fcf2d9','e4d0b8','f5e3be','d4e0e2','e7d6bd')[k//37%5]
    trim=('206878','903d35','355c85','527061','ad653c')[k//43%5]
    if kind=='lime':wall=('fffdf4','fff7e0','f3f5ee')[k//17%3]
    if kind in ('brick','farm','adobe'):
        wall=('d78a62','dfa56f','f4cc88','e6b978')[k//79%4] if kind=='brick' else ('dcb689','eac693','cda176')[k//47%3]
    if kind=='timber':wall=('aa7955','b5c9bd','95c4dc','d6b289')[k//53%4]
    if kind in ('manor','bay','court'):trim=('82503b','563b32','8c693f','475769')[k//79%4]
    if kind in ('worn','frame'):wall=('cfc4b2','c8bfa9','ded6be')[k//53%3]
    if region=='Karakol' and kind in HOUSES:trim=('2777a2','17857d','34725e')[k//31%3]
    roof=('245e94','2c6852','84313b','a9b5ba','336ea0','657477')[k//71%6]
    return [wall,trim,'fff5df','2d353c','ffffff',roof,'794931','93928a',
            'a9bfcb','e8c17a','c27a56','303338','8ba2ac','decab3']

def entry(a,x,X,lo,h,kind):
    # Projected storm lobby or a columned portico, within the yard setback.
    depth=1.06 if kind in ('porch','manor') else .72
    z=lo+(2*h if kind=='manor' else h)-.29
    if kind=='porch':
        a.box(x+.13,X-.13,.01,depth,lo-.21,z,0,0,True)
        a.panel(x+.36,X-.36,depth+.025,lo-.15,z-.09,10,4)
    else:
        for p in (x+.18,X-.18):
            a.box(p-.085,p+.085,depth-.18,depth,lo-.23,z,7,2 if kind=='manor' else 6,True)
            if kind=='manor' and not a.lite:
                for Z in (lo-.12,z-.23):a.box(p-.145,p+.145,depth-.24,depth+.06,Z,Z+.23,1,2,True)
    a.box(x,X,.01,depth+.13,z,z+.14,11,5 if kind!='manor' else 2,True)
    if not a.lite and kind in ('manor','veranda'):
        a.panel(x,X,depth+.15,z-.12,z+.12,14,4)

def sunscreen(a,x,X,z,Z):
    # Projecting folded concrete fins over a dark stairwell.
    a.panel(x,X,.04,z,Z,8,8)
    bay=(X-x)/3
    for i in range(3):
        p=x+bay*(i+.5)
        r=bay*.32
        mid=(z+Z)*.5
        for l,h,shift in ((z,mid,r),(mid,Z,-r)):
            left=p-r/2 if shift>0 else p+r/2
            right=left+shift
            a.q([a.pt(left-.092,.35,l),a.pt(left+.092,.35,l),
                 a.pt(right+.092,.35,h),a.pt(right-.092,.35,h)],7,2)
            if not a.lite:
                a.q([a.pt(left+.092,.35,l),a.pt(left+.092,.08,l),
                     a.pt(right+.092,.08,h),a.pt(right+.092,.35,h)],7,7)
    a.box(x,X,.05,.37,z,z+.12,7,2)


def bay_count(length,home,k):
    return max(1,round(length/((2.85 if home else 3.3)+.12*(k//13%5-2))))

def draw(m,s,r,z0,top,lite,mats,kind):
    a=Kit(lite)
    k=shared.seed(s)
    colors=palette(s.kg_zone,kind,k)
    home=kind in HOUSES
    alpine=home and s.kg_zone in ('Issyk-Kul','Karakol','Naryn') and not s.shop and kind in ('timber','veranda','porch','farm','lime')
    if alpine and kind=='timber':
        colors[0]=('d5a676','906747','bb8359','e7c391')[k//83%4] if s.kg_zone!='Karakol' else ('c4d6da','edc092','cef0e2','d8e4ef')[k//83%4]
    district=s.kg_suburb
    painted=district is not None and kind in ('lime','brick','veranda','manor','bay','court','panel') and k//113%5<3
    if painted:
        colors[0]=('ffcab2','bfdfca','afd6ef','ffdd99','f5c5be')[(district+k//227%2)%5]
        colors[1]=('ac4934','267267','31698a','a45e29','75516b')[district]
    n=s.floors
    base=top-s.height+.16
    h=(top-base)/n
    edges=np.roll(r,-1,axis=0)-r
    lengths=np.linalg.norm(edges,axis=1)
    front=s.front if s.front in range(len(r)) and lengths[s.front]>4 else int(lengths.argmax())
    tile={'timber':0,'brick':2,'farm':2,'manor':1,'panel':3,'glazed':3,'screen':3,'frame':2}.get(kind,7)
    for ring in [r]+list(s.holes or ()):
        for j,vec in enumerate(np.roll(ring,-1,axis=0)-ring):
            L=np.linalg.norm(vec)
            if L<.1:continue
            a.wall(ring[j],vec/L)
            main=ring is r and j==front
            end=not main and L<max(lengths)*.64
            bays=bay_count(L,home,k)
            w=L/bays
            a.panel(0,L,0,z0,base,1,7)
            a.box(0,L,0,.16,top-.16,top+.02,7,5 if home else 1)
            if home:
                a.panel(0,L,.018,base,base+.35,1,1 if kind in ('lime','timber','porch') else 7)
            elif kind in ('panel','frame','glazed','court','terrace'):
                for f in range(1,n):
                    z=base+f*h
                    a.box(0,L,0,.105,z-.085,z+.035,7,7 if kind=='frame' else 2)
            for i in range(bays):
                x=i*w;X=x+w;c=x+w/2
                key=k//47+j*71+i*37
                entrance=main and (i==bays//2 if home or bays<10 else i%6==2)
                lobby=entrance and kind=='porch' and w>2
                if main and w>2 and (kind=='veranda' or (entrance and kind in ('farm','manor','porch'))):
                    entry(a,x,X,base,h,kind)
                if kind in ('bay','frame') and w>1.65:
                    a.box(x,x+.15,.005,.155,base,top-.16,7,7 if kind=='frame' else 2)
                if kind=='adobe' and not lite:
                    a.box(x,x+.12,.01,.12,base,top-.15,7,0)
                for f in range(n):
                    lo=base+f*h;hi=lo+h
                    v=(key+f*269+k//701)%103
                    door=entrance and f==0
                    shop=main and s.shop and not f and not door
                    col=10 if kind=='frame' else 0
                    if kind in ('court','bay') and (not f or (i+k//23)%5<2):col=1
                    if painted and kind=='panel' and (i+district)%6<2:col=1
                    a.panel(x,X,0,lo,hi,15 if kind=='worn' and v%3==0 else tile,col)
                    if w<1.55 or (door and lobby):continue
                    if kind=='frame' and not door:
                        a.panel(x+.2,X-.2,.025,lo+.21,hi-.23,7,11)
                        if v%4:a.panel(x+.18,X-.18,.05,lo+.19,lo+.47+.31*(v%4),2,10)
                        continue
                    if not door and not shop and w>2:
                        if kind=='screen' and (i+k//79)%4==0:
                            sunscreen(a,x+.11,X-.11,lo+.05,hi-.18)
                            continue
                        if end and i==bays//2 and (kind=='court' or (kind=='panel' and k%3==0)):
                            a.panel(x+.12,X-.12,.135,lo+.04,hi-.18,14,4)
                            continue
                    mode=''
                    if f and not end and w>2.1 and not home:
                        rhythm=(i+k//41)%4
                        if kind=='glazed' and rhythm!=1:mode='enclosed'
                        elif kind=='bay' and rhythm in (0,3):mode='bay'
                        elif kind=='terrace' and rhythm!=3:mode='iron' if v%3 else 'solid'
                        elif rhythm==2:mode=('solid','iron','enclosed','enclosed')[v%4]
                    if mode:
                        depth=1.18 if kind=='terrace' else .72+.09*(key%4)
                        shared.balcony(a,x+.14,X-.14,lo,hi,depth,mode,v)
                        if mode=='enclosed' and not lite:
                            a.panel(x+.18,X-.18,depth-.012,lo+1.04,hi-.16,(4,8,9,6)[v%4],(4,8,12,13)[v//4%4])
                        if mode in ('enclosed','bay'):continue
                    span=min(w*.30,1.02 if kind=='bay' else .79)
                    cap=hi-(.84 if shop else .50)
                    if door:
                        a.panel(c-span,c+span,.055,lo-.16,cap,10,4)
                        if kind not in ('veranda','manor','farm'):
                            a.box(c-span-.1,c+span+.1,.01,.68,cap,cap+.13,7,5 if home else 1)
                    elif shop:
                        a.panel(x+.14,X-.14,.055,lo+.12,cap,8,4)
                        # Space shop lettering along a row of display windows.
                        if (i+k//23)%3==0 or i==0:
                            a.panel(x+.09,X-.09,.095,cap+.04,hi-.18,12+(i//3+k//73)%2,4)
                        else:
                            a.panel(x+.09,X-.09,.085,cap+.04,hi-.18,7,1)
                    else:
                        sill=lo+(.14 if mode else .49 if kind=='bay' else .74)
                        a.panel(c-span,c+span,.046,sill,cap,5 if kind=='timber' else (4,6,9,4)[v%4],8 if v%5==0 else 4)
                        if not lite and (home or f<2):
                            a.box(c-span-.07,c+span+.07,.02,.155,sill-.09,sill,7,2)
                            if kind in ('timber','manor','lime','brick'):
                                a.box(c-span-.12,c+span+.12,.02,.16,cap,cap+.14,7,1)
                                if kind=='timber':
                                    for p in (c-span,c+span):a.box(p-.06,p+.06,.025,.11,sill,cap,7,2)
                                    a.panel(c-span,c+span,.17,cap-.035,cap+.19,14,4)
                        if not lite and f and not home and not mode and w>2.45 and v%13==0:
                            a.box(c+span-.23,c+span+.31,.06,.35,sill-.41,sill-.06,11,2,True)
    pitched=home and len(r)==4 and min(lengths)>3 and (s.roof in ('hipped','gabled') or
        (s.kg_pitch and s.roof=='flat' and max(abs((edges*np.roll(edges,1,axis=0)).sum(1)/(lengths*np.roll(lengths,1))))<.08))
    if pitched:
        hip=s.roof=='hipped' or (s.roof=='flat' and not alpine and kind not in ('timber','farm','porch') and k//17%4!=0)
        russian.pitched(a,r,top,hip,11,tile,0,alpine or kind in ('timber','porch'),roof_col=5)
    elif not lite and not home and s.roof=='flat' and not s.holes and len(r)==4 and min(lengths)>6 and kind!='frame':
        # Only use the centre of a convex roof, with clearance for the stand.
        if np.all(edges[:,0]*np.roll(edges[:,1],-1)-edges[:,1]*np.roll(edges[:,0],-1)>0):
            centre=r.mean(0)
            if min(abs(edges[:,0]*(centre-r)[:,1]-edges[:,1]*(centre-r)[:,0])/lengths)>1.5:
                a.wall(centre,(1.,0.))
                if k//13%6==0:az.water(a,0,top,k)
                elif k//37%4==0:az.dish(a,0,top,k)
    a.flush(m,mats,colors)
    if alpine:
        import issykart
        issykart.alpine(m,s,r,base,top,lite,mats,kind,front,pitched and not hip)
    if home and s.kg_zone in ('South','Batken') and kind in ('adobe','brick','veranda','manor','lime'):
        import oshart
        oshart.facade(m,s,r,base,top,lite,mats,kind)
    return pitched

def outbuildings(s,c,u,n,width,depth,available,seed):
    if width>=8 and available>=1.85 and s.kg_zone in ('South','Batken') and seed//73%100<68:
        w=min(width*.55,5.6);d=min(available,3.45)
        pos=c+u*(width/2-w/2-.58)*(1 if seed%2 else -1)+n*(depth-.48-d/2)
        return [('vine',pos,u,w,d,seed)]
    if not s.kg_rural or s.kg_zone=='Bishkek' or width<8:return []
    if available>=4.35 and s.kg_zone in ('Naryn','Talas','Issyk-Kul') and seed//97%100<4:
        kind,w,d='yurt',4.3,4.3
    elif available>=2.1 and (choose(s,0,0)=='farm' or seed//73%100<33):
        kind,w,d='shed',min(5.6,width*.47),min(3.1,available)
    else:return []
    pos=c+u*((width-w)*.5-.66)*(1 if seed%2 else -1)+n*(depth-.49-d/2)
    return [(kind,pos,u,w,d,seed)]

def finish(region,seed):
    styles={'South':(2,2,1,3),'Batken':(2,1,1,2),'Naryn':(0,1,2,0),'Karakol':(0,0,2,3)}
    style=styles.get(region,(0,1,2,3))[seed//11%4]
    gate=seed//47%6
    iron=('264d52','713532','273748','356556','542e2c','293134')[seed//29%6]
    metal=('ffdb8c','ebc99c','d3dadd')[seed//113%3]
    return style,gate,iron,metal

def courtyard(m,s,g,lite,mats):
    seed=s.ps_yard[5]
    colors=palette(s.kg_zone,'brick' if seed%2 else 'lime',seed)
    design=finish(s.kg_zone,seed)
    if design[0]==0:
        colors[2]=('ae937a','8b7154','967d64')[seed//67%3]
    else:colors[2]=colors[0]
    az.courtyard(m,s,g,lite,mats,Kit,colors[:12],design)
    if len(s.ps_yard)>8:
        a=Kit(lite)
        colors[1:3]=['98382e','fff5df']
        for item in s.ps_yard[8]:
            if item[0]=='vine':
                import oshart
                lattice=oshart.Kit(lite)
                oshart.vine(lattice,*item[1:])
                lattice.flush(m,mats,oshart.COLORS)
            else:kz.annex(a,*item)
        a.flush(m,mats,colors)
