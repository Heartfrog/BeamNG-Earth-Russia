"""Uzbek residential styles. Geometry is fitted to mapped footprints in both detail levels."""
from functools import lru_cache
import math
import numpy as np
import armenia as shared, russian, tajikistan as tj, yards

MAT='bne_uz_homes'
HOUSES=('lime','mud','brick','veranda','manor','terrace','aged')
FLATS=('panel','pastel','screen','glazed','rosette','gold','frame','shop','court','color')
# Approximate architectural zones. National territory always comes from the country index.
REGIONS={
 'Tashkent':('manor veranda lime brick terrace','rosette rosette screen gold court glazed shop color'),
 'Fergana':('brick veranda veranda lime brick','pastel rosette panel screen shop'),
 'Samarkand':('brick terrace veranda lime brick','rosette screen pastel glazed shop'),
 'Bukhara':('mud terrace brick terrace lime','pastel screen court panel'),
 'Khorezm':('mud terrace lime terrace brick','screen panel pastel rosette'),
 'Karakalpakstan':('mud mud mud terrace terrace lime aged','panel panel panel panel panel glazed pastel'),
 'South':('mud lime veranda lime terrace','screen screen pastel panel'),
 'Kyzylkum':('mud mud lime terrace brick aged','panel panel panel pastel glazed'),
 'Steppe':('brick lime mud terrace','panel pastel glazed color'),
 'Foothills':('veranda brick lime veranda','glazed panel rosette pastel')}
DESERT=('Karakalpakstan','Kyzylkum')
FLATLAND=('Khorezm','Bukhara','South',*DESERT)

@lru_cache(8192)
def zone(y,x):
    if y is None or x is None or not (37.<y<45.7 and 55.9<x<73.25):return ''
    if russian.borders().at(float(y),float(x))!='UZ':return ''
    if x<62.45:
        if 40.42<y<41.85 and 59.75<x<61.96:return 'Khorezm'
        return 'Karakalpakstan'
    if 41.12<y<41.51 and 69.<x<69.52:return 'Tashkent'
    if x>=70.47 and y<41.73:return 'Fergana'
    if 62.45<=x<66.9 and y>40.72+.086*(x-64.4)**2:return 'Kyzylkum'
    if y<39.18:return 'South'
    if 39.18<=y<40.39 and 65.84<x<68.35:return 'Samarkand'
    if x<65.34 and y<40.71:return 'Bukhara'
    if x>69.46 or y>41.45 and x>68.9:return 'Foothills'
    return 'Steppe'


def inside(lat,lon):
    return all(c=='UZ' for c in russian.borders().codes_at(np.column_stack((lat,lon))))


def choose(s,lo,hi):
    if not s.uz_zone:return ''
    court=bool(s.holes)
    if court and (s.floors<3 or s.roof!='flat' or sum(map(len,s.holes))>72):return ''
    family=shared.family(s,lo,hi,s.uz_residential,courtyard=court)
    if not family:return ''
    if court:return 'court'
    region=s.uz_zone
    houses,flats=REGIONS[region]
    k=shared.seed(s)
    if family=='house':
        if s.uz_rural and region!='Tashkent' and k//41%100<4:return 'aged'
        options=houses.split()*4+['lime','veranda','brick','terrace']
        if s.floors==2:
            options=[p for p in options if p!='mud']+['manor']*(9 if region in ('Tashkent','Fergana','Samarkand') else 5)
        else:options=[p for p in options if p!='manor']
    else:
        if s.uz_mixed:return 'shop'
        if not s.shop and s.floors>=4 and k//47%100<4:return 'frame'
        if s.floors>=12:options=['gold','court','glazed','color','gold','screen']
        else:options=flats.split()*3+['panel','pastel','screen','glazed','rosette','gold','color']
    return options[k//101%len(options)]


def palette(region,kind,k):
    p=tj.palette('',kind,k)
    if kind=='brick':p[0]=('eac580','e9d4a3','f4d38c','e8b371')[k//71%4]
    if kind=='aged':p[0]=('d7b994','d0aa7e','c2a381')[k//31%3]
    if kind in ('pastel','glazed','screen','shop','rosette'):
        p[0]=('fff2cf','fbc2a0','fae19a','bbdbee')[k//37%4]
    if kind in ('gold','court','manor'):
        p[1]=('6d473a','905c40','684230','543c36')[k//47%4]
        p[13]=('c89e79','b07d60','e2bb8e')[k//173%3]
    if kind=='color':
        p[0]='f9f4e9'
        p[1]=('167e8f','345c96','c34236','648c43','db7b26')[k//67%5]
        p[13]=('f1b337','ed723e','eba846','42a388')[k//59%4]
    if region in FLATLAND and kind=='terrace':p[0]=('ead3aa','efdaa7','f6e9cb')[k//43%3]
    if region in DESERT:
        if kind in ('mud','lime','terrace','aged'):p[0]=('ddb984','e6c493','c9a37b','e6cfaf')[k//43%4]
        if kind=='panel':
            p[0]=('c5bdac','d4c6aa','d0b8a1','bebab4')[k//71%4]
            p[1]='978574';p[2]='aea393'
    return p


def parapet(s,kind,k):
    return (s.roof=='flat' and (kind=='terrace' or kind=='mud' or
            (s.uz_zone in FLATLAND and kind!='manor' and k//29%4!=0)))


ART='bne_uz_mosaics'
# One more batch only for blocks with full-height murals. Leave the lit window UVs alone.
UV=np.array([[((i%8*512+6+500*x)/4096,1-(i//8*512+506-500*y)/4096)
              for x,y in ((0,0),(1,0),(1,1),(0,1))] for i in range(64)])

def lattice(a,x,X,z,Z,k):
    # Precast concrete screen bays. Keep the same panel pattern at both LODs.
    if not hasattr(a,'screens'):a.screens=[]
    a.screens.append(([a.pt(p,.34,t) for p,t in ((x,z),(X,z),(X,Z),(x,Z))],6 if k%2 else 9))
    if a.lite:return
    for p in (x,X):a.box(p-.07,p+.07,.01,.42,z,Z,7,2)
    a.box(x,X,.01,.44,z,z+.12,7,2)

def flush_murals(a,m,mats):
    if hasattr(a,'screens'):
        import gehomes,tashart
        p,i=zip(*a.screens)
        m.quads(np.asarray(p,float),gehomes.UV[list(i)],np.zeros(len(i),np.int64),[(mats.index(tashart.MAT),(255,255,255,255))])
    if not hasattr(a,'murals'):return
    p,i=zip(*a.murals)
    m.quads(np.asarray(p,float),UV[list(i)],np.zeros(len(i),np.int64),[(mats.index(ART),(255,255,255,255))])

def mural(a,L,base,top,h,kind,k,j,zone):
    # One composition per end, instead of stacking the same tile at every floor.
    if L<4.8 or L>27 or top-base<7. or kind in ('frame','gold','color'):return False
    tash=zone=='Tashkent'
    if kind!='rosette' and (kind not in ('screen','panel','court','pastel','glazed','shop') or
                            (not tash and kind in ('glazed','shop')) or k//227%4>=(3 if tash else 1)):return False
    bottom=base+h+.16
    upper=top-.46
    width=min(L-.62,(upper-bottom)*.89)
    x=(L-width)*.5
    a.panel(0,L,0,base,top,3 if kind=='panel' else 7,0)
    a.panel(x-.1,L-x+.1,.046,bottom-.1,upper+.1,7,2)
    if tash:
        if not hasattr(a,'murals'):a.murals=[]
        face=[a.pt(p,.062,z) for p,z in ((x,bottom),(L-x,bottom),(L-x,upper),(x,upper))]
        a.murals.append((face,(k//127+17*(j//2))%64))
    else:a.panel(x,L-x,.062,bottom,upper,tj.ART[(k//127+j//2)%4],4)
    for i in range(max(1,round(L/3.6))):
        c=(i+.5)*L/round(L/3.6)
        a.panel(c-.64,c+.64,.056,base+.65,base+h-.48,6,4)
    if not a.lite:
        for p in (x-.15,L-x+.15):a.box(p-.055,p+.055,0,.14,bottom-.16,upper+.16,7,1)
    return True


def rooftop(a,s,r,edges,lengths,top,k,kind):
    if kind in HOUSES or kind=='frame' or a.lite or s.roof!='flat' or k%5==0:return
    import azerbaijan,rusigns
    for i in np.argsort(-lengths)[:1+(k//57)%2]:
        if lengths[i]<7:continue
        u=edges[i]/lengths[i]
        p=r[i]+u*lengths[i]*(.19+.14*((k//31+i)%5))+np.array([-u[1],u[0]])*1.26
        if rusigns.in_ring(p,r) and not any(rusigns.in_ring(p,q) for q in s.holes or []):
            a.wall(p,u)
            azerbaijan.dish(a,0,top,k+i)


def wall_height(s):
    if not getattr(s,'uz_zone',None) or s.ps_yard is None:return None
    return 2.28+.14*(s.ps_yard[5]//61%4)


def finish(region,k):
    types=(27,27,7,29) if region in FLATLAND else (7,29,29,27) if region=='Fergana' else (7,1,29,27)
    if region in DESERT:types=(27,29,27,27)
    t=types[k//73%4]
    colors={1:'efdcca',7:'f7f2de',27:'d8ad7f',29:'eac787'}
    return t,23+k//47%4,colors[t]


def entrance(a,run,h,k):
    """A tiled arch or projecting straight lintel above the clear double-gate opening."""
    gap=yards.HALF_SPAN
    x=run[3]
    z=max(h+.48,3.18)
    for side in (-1,1):
        p=x+side*gap
        a.box(p-.126,p+.126,-.14,.14,h+.31,z+.08,1,1,True)
        a.box(p-.19,p+.19,-.22,.22,z-.13,z+.08,7,2,True)
    if k//89%2:
        a.box(x-gap-.21,x+gap+.21,-.22,.22,z,z+.42,1,1,True)
        a.panel(x-gap-.17,x+gap+.17,.235,z+.04,z+.39,31,4)
        a.box(x-gap-.3,x+gap+.3,-.32,.32,z+.42,z+.54,11,5,True)
        return
    def pt(t,r,d):return a.pt(x+r*math.cos(t),d,z+.57*r*math.sin(t))
    n=8 if a.lite else 14
    for i in range(n):
        t=i*math.pi/n
        T=(i+1)*math.pi/n
        for d in (-.18,.18):
            q=[pt(t,gap-.12,d),pt(t,gap+.12,d),pt(T,gap+.12,d),pt(T,gap-.12,d)]
            a.q(q if d>0 else q[::-1],7,1 if i%2 else 2)
        for r in (gap-.12,gap+.12):
            q=[pt(t,r,.18),pt(t,r,-.18),pt(T,r,-.18),pt(T,r,.18)]
            a.q(q if r>gap else q[::-1],7,9)


def draw(m,s,r,z0,top,lite,mats,kind):
    import sys
    return tj.draw(m,s,r,z0,top,lite,mats,kind,profile=sys.modules[__name__],region=s.uz_zone,pitch=s.uz_pitch)


def courtyard(m,s,g,lite,mats):
    import sys
    return tj.courtyard(m,s,g,lite,mats,profile=sys.modules[__name__],region=s.uz_zone)
