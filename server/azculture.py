"""Azerbaijani religious architecture and caravan courtyards, local metres."""
from functools import lru_cache
from pathlib import Path
import json,math
import numpy as np
import armenia,gehomes
from geheritage import rectangle,edges,band,lid,prism
from geculture import ring

MAT='bne_az_culture'
MOSQUES=('village','stone','brick','portico','turquoise','twin','grand')
INNS=('inn','sheki')
TOMBS=('momine','pyramid','cupola','octagon')
PLAIN=(None,'','yes','building','unknown','religious','place_of_worship','historic','public')
@lru_cache(None)
def sites():
    rows=json.loads((Path(__file__).parent/'data/az_culture.json').read_bytes())['sites']
    return rows,np.array([p[0] for p in rows])

def match(lat,lon,records=None):
    # An OSM node must be inside the polygon. A building way or relation
    # must share its bounds centre, even when that centre is in a courtyard.
    rows,ys=records if records is not None else sites()
    y0,y1=lat.min(),lat.max()
    x0,x1=lon.min(),lon.max()
    a,b=np.searchsorted(ys,[y0-.000025,y1+.000025])
    closest=1e6;kind=''
    for y,x,f,key in rows[a:b]:
        if not x0-.00003<=x<=x1+.00003:continue
        if key.startswith('n'):
            if kind or not (x0<x<x1 and y0<y<y1):continue
            i=np.flatnonzero((lat>y)!=(np.roll(lat,1)>y))
            if np.count_nonzero(x<lon[i]+(y-lat[i])*(lon[i-1]-lon[i])/(lat[i-1]-lat[i]))%2:kind=f
        else:
            d=math.hypot((y-(y0+y1)/2)*111100,(x-(x0+x1)/2)*85000)
            if d<min(closest,3.8 if f in INNS else 2.4):
                closest=d;kind=f
    return kind

def identify(s,at):
    if s.min_h or s.deck or s.fr_house or at.get('_piece') or at.get('ruins') in (True,'yes'):return ''
    cls=s.cls
    if cls not in PLAIN+('mosque','minaret','mausoleum','tomb','caravanserai','tower','hotel','monument'):return ''
    faith=str(at.get('religion') or '').lower()
    if faith not in ('','muslim','islam'):return ''
    name=str(at.get('name') or '').lower()
    if any(w in name for w in ('church','synagogue','school','ruins','kilsə','məktəb','xarabalıq')):return ''
    direct={'mosque':'mosque','mausoleum':'tomb','tomb':'tomb','minaret':'minaret','caravanserai':'inn'}
    hit=at.get('_az_site','')
    if cls=='hotel' and hit not in INNS:return ''
    if cls=='tower' and hit!='minaret' and at.get('tower:type')!='minaret':return ''
    if hit and (cls not in direct or cls=='mosque' or direct[cls]==hit):return hit
    if cls in direct:return direct[cls]
    if at.get('tower:type')=='minaret':return 'minaret'
    if at.get('tomb')=='mausoleum' or 'türbəsi' in name or 'mausoleum' in name:return 'tomb'
    if at.get('historic')=='caravanserai' or (cls=='historic' and ('karvansara' in name or 'caravanserai' in name)):return 'inn'
    if cls in PLAIN and ('məscid' in name or 'mosque' in name or (faith and cls in ('place_of_worship','religious'))):return 'mosque'
    return ''

def select(s,kind,box,area,zone):
    c,u,A,B=box
    if B<.8 or A/B>4 or area/(4*A*B)<.58 or len(s.ring)>96:return ''
    k=armenia.seed(s)
    if kind=='minaret':return kind if A<=5 and A/B<1.7 else ''
    if kind in INNS:
        if not (5.5<=B and 8<=A<=84):return ''
        if kind=='sheki' and area/(4*A*B)>.74:return kind
        return kind if area/(4*A*B)>.80 else ''
    if kind in ('tomb','momine'):
        if B<1.45 or A>17 or A/B>2:return ''
        if kind=='momine':return kind
        return ('pyramid','cupola','octagon')[k%3]
    if not (2.5<=B and 3.3<=A<=48):return ''
    if kind!='mosque':return kind
    if B<4.6 or area<108:return ('stone','village','village')[k%3]
    if B>=13 and area>950:return ('grand','twin','grand','portico')[k%4]
    pool=['portico','turquoise','brick','stone']
    if B>=7.5:pool+=['twin','twin']
    if zone in ('Ganja','Nakhchivan'):pool+=['brick','turquoise']
    if zone in ('North','Caspian'):pool+=['village','brick']
    if zone in ('Baku','Absheron'):pool+=['stone','portico']
    return pool[k%len(pool)]

def eligible(s,lo,hi):
    return bool(s.az_culture and not (s.deck or s.portal or s.min_h or s.fr_house)
                and (not s.holes or s.az_culture in INNS) and hi-lo<=(5 if s.az_culture in INNS else 4.5))

def palette(k,form):
    brick=form in ('brick','abbas','momine','sheki','octagon')
    walls=('b35e3e','c68257','ad553b','d0996b') if brick else ('f1dfbb','e7cf9f','d8ba93','fff4da','cfbea9','c2b196','d6a775')
    dome=('3a999a','207187','70b2a5','3d6d9c','608071','83918e','bca16a','b8c5c7')[k//37%8]
    dome={'teze':'e4b451','abbas':'aa5838','shamakhi':'b5b6ad','heydar':'e1d6c2','heydar_dome':'e1d6c2',
          'turquoise':('239eaa','3278a1','40ac93')[k//29%3]}.get(form,dome)
    stone=walls[k//13%len(walls)]
    if form.startswith('heydar'):stone='f7ead3'
    return [stone,'fce7bd','ad8659',dome,'ffffff','374045','d3a34d',
            ('813b2b','566760','694a39')[k//31%3],'60abac','715444']

class Kit(gehomes.Kit):
    material=MAT
    def export(self,m,mats,colors,tok):
        if tok is not None:return self.flush(m,mats,colors,tok)
        p,t,c=zip(*self.faces)
        m.quads(np.asarray(p,float),gehomes.UV[list(t)],np.array(c,np.int64),
                [(mats.index(self.material),tuple(bytes.fromhex(x))+(255,)) for x in colors])

def lathe(a,c,u,n,profile):
    # Each row gives the next height and radius, then the finish of that band.
    prev=None
    for z,r,t,col in profile:
        R=ring(c,u,r,n)
        if prev is not None:band(a,prev,h,R,z,t,col)
        prev,h=R,z
    lid(a,R,z,col)

def finial(a,c,u,z,r):
    lathe(a,c,u,5,[(z,.08*r,7,6),(z+r*.62,.025*r,7,6),(z+r*.7,.09*r,7,6),(z+r*.8,.02*r,7,6)])
    if a.lite:return
    # Tapered crescent open at the top, crossed for readability from the side.
    for d in (u,np.array([-u[1],u[0]])):
        a.wall(c,d)
        def point(t,w):return a.pt(math.sin(t)*r*.24,0,z+r*(1.02-.24*math.cos(t)+w*.105*(1-abs(t)/2.56)))
        ang=np.linspace(-2.55,2.55,13)
        for p,q in zip(ang,ang[1:]):
            face=[point(p,0),point(q,0),point(q,1),point(p,1)]
            a.q(face,7,6);a.q(face[::-1],7,6)

def dome(a,c,u,z,r,style,trim,small=False):
    n=8 if a.lite or small else 16
    h=r*(1.28 if style==1 else .74 if style==2 else .98)
    neck=.19*r if small else .38*r
    rows=[(z,r,0,0),(z+neck*.64,r,0,0),(z+neck,r*1.015,trim,4)]
    for j in np.linspace(.01,1.54,4 if a.lite or small else 8):
        radius=math.cos(j)*(1+.18*math.sin(2*j) if style==1 else 1)
        rows.append((z+neck+h*math.sin(j),r*radius,3,3))
    lathe(a,c,u,n,rows)
    if not small:finial(a,c,u,z+neck+h,r*.39)

def spire(a,c,u,z0,g,h,r,trim,double=False):
    n=8 if a.lite else 12
    rows=[(z0,1.24*r,0,0),(g+h*.16,r*1.24,0,0),(g+h*.20,r,1,2)]
    for p in ((.44,.68) if double else (.64,)):
        for t,w,tile,col in ((p-.04,.84,1,0),(p-.018,1.36,7,1),(p+.015,1.38,trim,4),(p+.016,.72,7,1)):
            rows.append((g+t*h,w*r,tile,col))
    rows.extend([(g+h*.78,.7*r,4,4),(g+h*.8,.83*r,7,1),(g+h*.81,.84*r,7,2),(g+h*.96,.07*r,3,3)])
    lathe(a,c,u,n,rows)
    finial(a,c,u,g+h*.96,h*.04)

def hall(a,c,u,A,B,z0,g,h,solid,wall,trim,inn=False,entry=False):
    r=rectangle(c,u,A,B)
    if solid:
        prism(a,r,z0,g+h,0)
        return
    band(a,r,z0,r,g+.34,1,2)
    lid(a,r,g+h,5)
    for i,p,d,L in edges(r):
        a.wall(p,d)
        count=max(1,round(L/(5.2 if a.lite else 3.6)))
        if entry and not i:count=count//2*2+1
        w=L/count
        a.box(0,L,.01,.15,g+.91*h,g+h,trim,4,True)
        for j in range(count):
            l=j*w;X=l+w;m=(l+X)/2
            a.panel(l,X,0,g+.34,g+h,wall,0)
            door=entry and not i and j==count//2
            if inn:
                floors=2 if h>=6.4 else 1
                for f in range(floors):
                    a.panel(l+.05,X-.05,.04,g+h*f/floors+.1,g+(f+.84)*h/floors,12+f,4)
                if not a.lite:a.box(l,l+.14,.01,.23,g,g+h*.91,wall,0,True)
            elif door:
                width=min(w*.49,h*.32)
                a.box(m-width,m+width,.03,.32,g,g+h*1.14,6,4,True)
                a.panel(m-width*.84,m+width*.84,.34,g+.01,g+h*.97,5,4)
                a.box(m-width-.11,m+width+.11,0,.42,g+h*1.14,g+h*1.18,7,1,True)
            else:
                width=min(w*.30,h*.15)
                a.panel(m-width,m+width,.055,g+h*.25,g+h*.8,4,4)
                if not a.lite:
                    a.box(m-width-.08,m+width+.08,.01,.14,g+h*.25-.1,g+h*.25,7,1)
                    a.box(l,l+.12,.01,.13,g+.34,g+h*.91,wall,0)

def tomb(a,c,u,B,z0,g,form,solid,trim):
    n={'momine':10,'pyramid':8,'cupola':8,'octagon':8}[form]
    h=25 if form=='momine' else min(18,max(4.2,B*(1.48 if form=='cupola' else 2.65)))
    r=B*.94
    R=ring(c,u,r,n)
    if solid:prism(a,R,z0,g+h,0);return
    lathe(a,c,u,n,[(z0,r*1.05,1,2),(g+.08*h,r*1.05,1,2),(g+.1*h,r,0,1),
                  (g+.87*h,r,2,0),(g+.9*h,r*1.05,7,1),(g+.985*h,r*1.05,trim,4),(g+h,r*1.06,7,1)])
    for i,p,d,L in edges(R):
        a.wall(p,d)
        a.panel(.08*L,L*.92,.035,g+(.02 if i==0 else h*.14),g+.845*h,5 if i==0 else 11,4)
        if not a.lite:a.box(0,L*.06,0,.16,g+h*.105,g+h*.88,2,2,True)
    if form=='cupola':dome(a,c,u,g+h,r*.8,2,trim,True)
    elif form!='momine':
        lathe(a,c,u,n,[(g+h,r*1.06,7,1),(g+h+r*1.12,.04,3,3)])

def courtyard(a,c,u,A,B,z0,g,s,solid,trim):
    v=np.array([-u[1],u[0]])
    # Fit the four wings around a mapped inner court where available.
    insideA,insideB=.61*A,.54*B
    if s.holes:
        hole=max(s.holes,key=lambda p:np.prod(np.ptp(p,axis=0)))
        insideA=np.clip(abs((hole-c)@u).max(),A*.34,A-2.25)
        insideB=np.clip(abs((hole-c)@v).max(),B*.32,B-2.25)
    h=7.6 if s.az_culture=='sheki' or s.floors>=2 else 5.3
    gap=min(3.1,max(2.15,A*.16))
    def wing(x,X,y,Y):
        p=c+u*(x+X)/2+v*(y+Y)/2
        w=(X-x)/2;d=(Y-y)/2
        hall(a,p,u,w,d,z0,g,h,solid,2,trim,True)
        if not solid:
            lip=rectangle(p,u,w+.08,d+.08)
            ridge=rectangle(p,u,max(w*.1,w-1.5),max(d*.1,d-1.5))
            band(a,lip,g+h,ridge,g+h+.88,14,7)
            lid(a,ridge,g+h+.88,7)
    wing(-A,A,insideB,B)
    wing(-A,-insideA,-insideB,insideB)
    wing(insideA,A,-insideB,insideB)
    wing(-A,-gap,-B,-insideB);wing(gap,A,-B,-insideB)
    a.wall(c-v*B,u)
    clear=min(4.45,h-.8)
    a.box(-gap,gap,insideB-B,.12,g+h+.61,g+h+1.18,2,0,True)
    # Pointed gate soffit follows the same curve for driving and rendering.
    def pt(i,y,top=False):
        t=-math.pi/2+i*math.pi/10
        return a.pt(gap*math.sin(t),y,g+(h+.61 if top else clear+(h-clear)*.94*math.cos(t)))
    for j in range(10):
        for y in (.15,insideB-B):
            face=[pt(j,y),pt(j+1,y),pt(j+1,y,True),pt(j,y,True)]
            a.q(face if y>0 else face[::-1],1,0)
        a.q([pt(j,insideB-B),pt(j+1,insideB-B),pt(j+1,.15),pt(j,.15)],7,2)
    if not solid:
        a.box(-gap-.53,gap+.53,insideB-B,.24,g+h+.65,g+h+1.19,trim,4,True)
        a.box(-gap-.61,gap+.61,insideB-B,.31,g+h+1.19,g+h+1.43,7,1,True)
        for side in (-1,1):
            x=gap*side
            a.box(min(x,x+side*.49),max(x,x+side*.49),-.22,.28,z0,g+h+.7,2,0,True)

def draw(m,s,box,z0,g,lite,materials,tok=None):
    c,u,A,B=box
    if s.az_culture not in INNS and u[0]<0:u=-u
    v=np.array([-u[1],u[0]])
    form=s.az_culture;k=armenia.seed(s)
    colors=palette(k,form);trim=8+k//19%3
    a=Kit(lite);solid=tok is not None
    if form in INNS:
        if s.front in (1,3):
            u=v;A,B=B,A
        if s.front in (2,3):u=-u
        if form=='sheki':
            # Leave space along the old city's irregular perimeter.
            A*=.94;B*=.94
        courtyard(a,c,u,A,B,z0,g,s,solid,trim)
    elif form in TOMBS:tomb(a,c,u,B,z0,g,form,solid,trim)
    elif form=='minaret':
        spire(a,c,u,z0,g,min(63,max(12,B*16)),B*.69,trim,True)
    elif form=='heydar_dome':
        lathe(a,c,u,12,[(z0,B*.9,0,0),(g+19,B*.9,1,0)])
        if not solid:dome(a,c,u,g+19,B*.92,0,trim)
    else:
        grand=form in ('grand','heydar')
        paired=form in ('twin','abbas','teze','portico')
        towers=4 if grand else 2 if paired else 0 if form in ('shamakhi','village') or (form=='stone' and k%3==0) else 1
        h=min(18,max(4.5,B*(1.08 if grand else .88 if form=='village' else 1.01)))
        R=min(B*.137,2.15)
        width=A-(R*2.7 if towers else 0)
        depth=B*.76 if form in ('portico','shamakhi','grand','turquoise','heydar') else B*.96
        wall=2 if form in ('abbas','brick') else 0
        hall(a,c,u,width,depth,z0,g,h,solid,wall,trim,False,True)
        for i in range(towers):
            p=c+u*(A-1.4*R)*(-1 if i%2==0 else 1)+v*(B-1.4*R)*(-1 if i<2 else 1)
            H=70 if form=='heydar' else h*(3.15 if grand else 2.68 if paired else 2.32)
            spire(a,p,u,z0,g,H,R,trim,grand or form=='teze')
        if depth<B*.8 and form not in ('turquoise','heydar'):
            for p in np.linspace(-width+.4,width-.4,max(4,round(width/2))):
                if abs(p)<min(width*.35,h*.45)*1.15:continue
                prism(a,rectangle(c+u*p-v*B*.93,u,.19,.19),z0,g+h*.79,0,1)
            a.wall(c,u)
            span=min(width*.35,h*.45)
            for x,X in ((-width,-span),(span,width)):
                a.box(x,X,depth,B,g+h*.77,g+h*.83,7,1,True)
        if not solid:
            if depth<B*.8:
                # Taller tiled entrance frame with a recessed door on the portico axis.
                a.wall(c,u)
                span=min(width*.35,h*.45)
                for side in (-1,1):
                    x=span*side
                    a.box(x-.12*span,x+.12*span,depth-.04,B,g,g+h*1.29,6,4,True)
                a.box(-span,span,depth-.02,B,g+h*.97,g+h*1.29,trim,4,True)
                a.box(-span*1.16,span*1.16,depth-.05,B+.11,g+h*1.29,g+h*1.34,7,1,True)
                a.panel(-span*.86,span*.86,B-.13,g,g+h*.97,5,4)
            if form=='village':
                rr=rectangle(c,u,width+.09,depth+.12)
                ridge=rectangle(c,u,max(.12,width-depth*.66),.1)
                band(a,rr,g+h,ridge,g+h+depth*.69,14,7)
                lid(a,ridge,g+h+depth*.69,7)
                if k%2:spire(a,c,u,g+h,g+h,depth*1.55,depth*.15,trim)
            elif form=='shamakhi':
                for j in (-1,0,1):
                    dome(a,c+u*j*width*.65,u,g+h,width*(.29 if j else .35),0,trim)
            else:
                if form!='heydar':
                    dome(a,c,u,g+h,min(width,depth)*(.56 if grand else .71),
                         1 if form=='turquoise' else 2 if form in ('stone','abbas') else 0,trim)
                if grand or form in ('portico','twin','teze'):
                    for side in (-1,1):
                        for end in (-1,1):
                            p=c+side*width*.73*u+end*depth*.73*v
                            dome(a,p,u,g+h,min(width,depth)*.205,2,trim,True)
    a.export(m,materials,colors,tok)
