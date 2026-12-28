"""Turkmen housing. Keep footprint ownership separate from style weighting."""
from functools import lru_cache
import math,sys
import numpy as np
import armenia as shared, russian, tajikistan as tj, yards

MAT='bne_tm_homes'
ART='bne_tm_gols'
HOUSES=('lime','brick','mud','terrace','manor','veranda','aged')
FLATS=('panel','pastel','screen','glazed','carpet','green','gold','shop','court')
DESERT=('Karakum','Balkan')
# Weighted vernacular sets. Regional extents are stylistic approximations.
REGIONS={
    'Ashgabat':('lime manor veranda brick manor','gold green gold screen carpet shop green glazed pastel'),
    'Arkadag':('manor lime manor veranda','green gold green gold green glazed'),
    'Mary':('veranda brick lime mud veranda','pastel screen carpet carpet glazed shop panel'),
    'Lebap':('lime mud brick veranda brick','panel pastel screen shop glazed carpet'),
    'Dashoguz':('mud terrace lime brick mud','panel panel glazed carpet pastel shop'),
    'Balkan':('terrace mud lime brick','panel glazed pastel panel screen'),
    'Caspian':('lime veranda manor brick','green glazed gold pastel shop screen'),
    'Karakum':('mud mud terrace terrace mud lime','panel panel pastel screen glazed'),
    'Kopet Dag':('veranda brick lime terrace veranda','pastel glazed carpet green screen'),
    'Ahal':('veranda lime brick terrace','panel screen carpet green shop pastel')}

@lru_cache(8192)
def zone(y,x):
    if y is None or x is None or not (35.1<y<43 and 52<x<66.9):return ''
    if russian.borders().at(float(y),float(x))!='TM':return ''
    if 38.01<y<38.104 and 58.01<x<58.128:return 'Arkadag'
    if ((y-37.955)/.124)**2+((x-58.353)/.209)**2<1:return 'Ashgabat'
    if x<53.43:return 'Caspian'
    if y>41 or (x>58 and y>40.83 and x<60.9):return 'Dashoguz'
    if x>63.2 or (x>62.45 and y>38.8):return 'Lebap'
    if x>60.64 and y<38.49:return 'Mary'
    if x<58.6 and y<38.17+.31*(58.2-x) and x>55.4:return 'Kopet Dag'
    if x<55.6:return 'Balkan'
    if y>38.73-.21*(x-58.3):return 'Karakum'
    return 'Ahal'

def inside(lat,lon):
    return all(c=='TM' for c in russian.borders().codes_at(np.column_stack((lat,lon))))

def assign(s,attrs,y,x,dense,neighbours,cover):
    s.tm_zone=zone(y,x)
    if not s.tm_zone:return
    s.tm_mixed=attrs.get('subtype')=='mixed_use' or s.cls in ('mixed_use','residential_commercial')
    s.tm_residential=s.tm_mixed or attrs.get('subtype')=='residential'
    s.tm_rural=not dense and neighbours<3 and (cover is None or cover<.105) and s.tm_zone not in ('Ashgabat','Arkadag','Caspian')
    s.tm_pitch=not attrs.get('roof_shape') and not attrs.get('height')
    if not attrs.get('roof_shape'):
        kind=choose(s,0,0)
        if kind in ('mud','terrace','aged','gold','green','court') or (
                s.tm_zone in DESERT and kind in HOUSES and shared.seed(s)%6):
            s.roof='flat';s.skel=s.eave=None;s.hf=False

def choose(s,lo,hi):
    if not s.tm_zone:return ''
    court=bool(s.holes)
    if court and (s.floors<3 or s.roof!='flat' or sum(map(len,s.holes))>72):return ''
    family=shared.family(s,lo,hi,s.tm_residential,courtyard=court)
    if not family:return ''
    if court:return 'court'
    region=s.tm_zone
    houses,flats=REGIONS[region]
    k=shared.seed(s)
    if family=='house':
        if s.tm_rural and s.floors==1 and k//41%100<(7 if region in DESERT else 3):return 'aged'
        pool=houses.split()*4+['veranda','brick','lime','terrace']
        if s.floors==1:pool=[p for p in pool if p!='manor']
        else:pool=[p for p in pool if p!='mud']+['manor']*(4 if region in DESERT else 9)
    elif s.tm_mixed:return 'shop'
    elif s.tm_old and s.floors<12:pool=['panel','glazed','pastel','panel','screen','carpet','shop','panel','pastel']
    elif s.floors>=12:pool=['green','gold','gold','glazed','screen']
    else:pool=flats.split()*4+['carpet','screen','pastel','panel','shop','glazed','green','gold']
    return pool[k//101%len(pool)]

def palette(region,kind,k):
    p=tj.palette('',kind,k)
    p[1]=('175b49','416352','a47738','844037')[k//73%4]
    p[5]=('316aa0','267556','872940','b8c1c6')[k//59%4]
    if kind in ('brick','lime','veranda'):p[0]=('fffaf0','faf5dc','fffdf7','f2ead5')[k//17%4]
    if kind in ('mud','terrace','aged'):p[0]=('e4c393','dcc39c','d7b589','edcd9c')[k//53%4]
    if kind in ('carpet','screen','glazed','pastel','shop'):
        p[0]=('fce9bd','fae19c','f7edd9','e5d3ae')[k//37%4]
    if kind in ('green','gold','court','manor'):
        p[0]='fffefa';p[2]='fffdf6';p[13]='f3efdb'
        p[1]='197354' if kind=='green' else 'd2a342'
        if kind!='manor':p[5]=('166349','297955','1c644b')[k//41%3]
    return p

def parapet(s,kind,k):
    return s.roof=='flat' and (kind in ('mud','terrace','aged') or
            (s.tm_zone in DESERT and kind!='manor' and k//29%4!=0))

# A 8 by 4 atlas of tall carpet panels. Keep the UV padding inside the woven edge.
UV=np.array([[((i%8*512+5+502*x)/4096,1-(i//8*1024+1019-1014*y)/4096)
               for x,y in ((0,0),(1,0),(1,1),(0,1))] for i in range(32)])

def mural(a,L,base,top,h,kind,k,j,zone):
    if kind!='carpet' and (kind not in ('panel','glazed','screen','pastel','shop') or k//227%4):return False
    if L<5 or L>30 or top-base<7:return False
    bottom=base+h+.16
    upper=top-.45
    width=min(L-.74,(upper-bottom)*.72)
    if width<2.6:return False
    a.panel(0,L,0,base,top,3 if kind=='panel' else 7,0)
    count=max(1,round(L/3.5))
    for i in range(count):
        c=(i+.5)*L/count
        a.panel(c-.64,c+.64,.055,base+.65,base+h-.48,6,4)
    x=(L-width)/2
    a.panel(x-.13,L-x+.13,.04,bottom-.13,upper+.13,7,2)
    if not hasattr(a,'murals'):a.murals=[]
    # Repeat full panels on taller blocks to preserve the medallion proportions.
    parts=max(1,round((upper-bottom)/(2.1*width)))
    stops=np.linspace(bottom,upper,parts+1)
    for z,Z in zip(stops,stops[1:]):
        face=[a.pt(p,.06,t) for p,t in ((x,z),(L-x,z),(L-x,Z),(x,Z))]
        a.murals.append((face,(k//127+13*(j//2))%32))
    if not a.lite:
        for p in (x-.19,L-x+.19):a.box(p-.05,p+.05,.01,.14,bottom-.16,upper+.16,7,1)
    return True

def flush_murals(a,m,mats):
    if not hasattr(a,'murals'):return
    p,ids=zip(*a.murals)
    m.quads(np.asarray(p,float),UV[list(ids)],np.zeros(len(ids),np.int64),[(mats.index(ART),(255,)*4)])

def equipment(a,s,r,edges,lengths,top,k,kind):
    # Simple flat roofs only. Keep ceremonial marble buildings uncluttered.
    if (a.lite or s.roof!='flat' or s.holes or len(r)!=4 or min(lengths)<5.2 or
            kind in ('green','gold','court','frame','aged') or s.tm_zone=='Arkadag'):return
    import geurban,azerbaijan
    if not geurban.rectangle(r):return
    j=int(lengths.argmax())
    u=edges[j]/lengths[j]
    a.wall(np.mean(r,axis=0),u)
    half=lengths[j]*.23
    if k//59%100 < (47 if kind in HOUSES else 19):
        c=a.pt(half,0,0)[:2]
        a.box(half-.73,half+.73,-.73,.73,top,top+.18,7,7,True)
        geurban.tank(a,c,.65,top+.18,1.20+.12*(k%3),(2,12,3)[k//7%3])
        a.box(half-.04,half+.04,.62,.72,top+.18,top+1.14,7,11,True)
    if k//121%100< (36 if kind in HOUSES else 63):
        azerbaijan.dish(a,-half,top,k//3)

def rooftop(a,s,r,edges,lengths,top,k,kind):
    equipment(a,s,r,edges,lengths,top,k,kind)
    if kind not in ('gold','green','court') or s.roof!='flat':return
    # Gold-capped stepped penthouse, inset from the parapets on rectangular footprints.
    if (kind=='gold' and len(r)==4 and min(lengths)>6. and not s.holes and
            np.max(np.abs((edges*np.roll(edges,1,axis=0)).sum(1)/(lengths*np.roll(lengths,1))))<.08):
        j=int(lengths.argmax())
        a.wall(np.mean(r,axis=0),edges[j]/lengths[j])
        w=min(8.,lengths[j]*(.21+.04*(k//67%3)))
        d=min(3.4,min(lengths)*.31)
        a.box(-w,w,-d,d,top,top+1.88,1,2,True)
        a.box(-w-.23,w+.23,-d-.14,d+.14,top+1.88,top+2.12,7,9,True)
        a.box(-w*.65,w*.65,-d*.72,d*.72,top+2.12,top+2.66,1,2,True)
        a.box(-w*.68,w*.68,-d*.78,d*.78,top+2.66,top+2.84,7,9,True)
        for side in (-1,1):
            a.panel(-side*.85*w,side*.85*w,side*(d+.03),top+.89,top+1.70,31,4)
        if not a.lite:
            for x in (-w+.18,w-.18):
                a.box(x-.15,x+.15,-d-.12,d+.12,top+.01,top+2.24,7,9,True)
    for j,L in enumerate(lengths):
        if L<1:continue
        a.wall(r[j],edges[j]/L)
        a.box(0,L,-.18,.2,top+.02,top+.48,7,5 if kind=='green' else 2,True)
        a.box(0,L,-.22,.23,top+.48,top+.61,7,9,True)
        if kind=='green' or L<9:continue
        w=min(L*.29,6.8)
        a.box((L-w)/2,(L+w)/2,-.29,.32,top+.55,top+1.04,1,2,True)
        a.box((L-w)/2-.1,(L+w)/2+.1,-.4,.38,top+1.04,top+1.17,7,9,True)
        a.panel((L-w)/2+.16,(L+w)/2-.16,.335,top+.64,top+.98,31,4)
        for x in ((L-w)/2,(L+w)/2):
            a.box(x-.2,x+.2,-.22,.32,top+.52,top+1.36,7,2,True)
            a.box(x-.25,x+.25,-.27,.37,top+1.36,top+1.51,7,9,True)

def wall_height(s):
    if not s.tm_zone or s.ps_yard is None:return None
    return 2.32+.14*(s.ps_yard[5]//61%4)

def finish(region,k):
    t=((27,7,27,29) if region in DESERT else (7,1,29,7))[k//73%4]
    return t,23+k//47%4,{7:'fff4dc',1:'f8efde',27:'d8b484',29:'deccac'}[t]

def entrance(a,run,h,k):
    gap=yards.HALF_SPAN
    x=run[3]
    z=max(3.32,h+.61)
    for side in (-1,1):
        p=x+side*gap
        a.box(p-.125,p+.125,-.14,.14,h+.32,z+.12,1,2,True)
        a.box(p-.18,p+.18,-.22,.22,z-.14,z+.08,7,9,True)
    a.box(x-gap-.22,x+gap+.22,-.24,.24,z,z+.4,7,3,True)
    a.panel(x-gap,x+gap,.251,z+.045,z+.355,31,4)
    a.box(x-gap-.29,x+gap+.29,-.28,.28,z+.4,z+.49,7,9,True)
    if k//19%3==1:
        # Green piers and gilded masonry caps, outside the double gate swing.
        for side in (-1,1):
            center=x+side*(gap+.24)
            a.box(center-.11,center+.11,.105,.19,-.07,h+.26,7,3,True)
            for height in (.27,h-.31,h+.22):
                a.box(center-.13,center+.13,.09,.21,height,height+.07,7,9,True)
    if k%2:a.box(x-gap*.68,x+gap*.68,-.22,.22,z+.49,z+.65,7,3,True)

def draw(m,s,r,z0,top,lite,mats,kind):
    return tj.draw(m,s,r,z0,top,lite,mats,kind,profile=sys.modules[__name__],region=s.tm_zone,pitch=s.tm_pitch)

def courtyard(m,s,g,lite,mats):
    return tj.courtyard(m,s,g,lite,mats,profile=sys.modules[__name__],region=s.tm_zone)

def outbuildings(s,c,u,n,width,depth,available,seed):
    # A round felt dwelling replaces both smaller objects. Leave clear space by the gate.
    if s.tm_rural and available>=3.66 and width>=9 and seed//79%100<(9 if s.tm_zone=='Karakum' else 3):
        d=min(4.35,available)
        return [('tm_yurt',c+n*(depth-.48-d/2),u,d,d,seed)]
    jobs=tj.outbuildings(s,c,u,n,width,depth,available,seed)
    return [('shed' if t=='vine' and k//17%3 else t,p,axis,w,d,k) for t,p,axis,w,d,k in jobs]

def annex(a,kind,c,u,w,d,k,z):
    a.wall(c,u)
    x=w/2;y=d/2
    if kind=='shed':
        a.box(-x,x,-y,y,z-.19,z+1.93,27,0,True)
        a.box(-x-.045,x+.045,-y-.04,y+.04,z+1.93,z+2.04,11,5,True)
        a.panel(-.62,.62,y+.02,z,z+1.8,11,6)
        if not a.lite:
            a.panel(-.024,.024,y+.035,z,z+1.8,7,3)
            for p in (-x+.05,x-.05):a.box(p-.06,p+.06,y-.07,y+.025,z-.1,z+1.93,7,6,True)
        return
    # Polygonal felt shell with a woven skirt, roof straps and raised smoke cap.
    steps=10 if a.lite else 16
    def pt(i,r,h):
        angle=2*math.pi*(i-.5)/steps
        return a.pt(x*r*math.sin(angle),y*r*math.cos(angle),z+h)
    for i in range(steps):
        def band(r,R,b,t,tex,col):
            a.q([pt(i,r,b),pt(i+1,r,b),pt(i+1,R,t),pt(i,R,t)],tex,col)
        band(1,1,-.16,.27,31,4)
        band(1,1,.27,1.39,7,2)
        band(1,1,1.39,1.58,31,4)
        band(1,.26,1.58,2.43,7,0 if i%3 else 2)
        band(.26,.26,2.43,2.53,7,6)
        band(.26,.01,2.53,2.57,7,3)
    a.box(-.44,.44,y-.15,y+.02,z-.10,z+1.55,11,6,True)
    a.panel(-.38,.38,y+.036,z+.04,z+1.5,23+k%4,4)
