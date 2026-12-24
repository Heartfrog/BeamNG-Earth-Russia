"""Russian and Belarusian building accents. Country boundary first, approximate climate/style bands second."""
from functools import lru_cache
from pathlib import Path
import math
import numpy as np
import countrybounds,works,arcade,belarus,ukraine,georgia,gehomes
MAT='bne_region'
@lru_cache(1)
def borders():
    return countrybounds.BandIndex(Path(__file__).parent/'data/ru_lookup.bin')
@lru_cache(32768)
def country(lat,lon):
    if lat is None or lon is None or not 41<=lat<=82:return ''
    cc=borders().at(float(lat),float(lon))
    return cc if cc in ('RU','BY','UA','GE') else ''

def is_by(frame,box):
    return tile_country(frame,box)=='BY'

def atlas(frame,box):
    return {'GE':georgia.ATLAS,'UA':ukraine.ATLAS,'BY':belarus.ATLAS}.get(tile_country(frame,box))

def tile_country(frame,box):
    a,b,c,d=box
    lat,lon,_=frame.enu_to_geodetic((a+c)/2,(b+d)/2,0.)
    return country(float(lat),float(lon))

def contains(lat,lon):
    if lat is None or lon is None or not 41<=lat<=82:return False
    return bool(country(lat,lon))

def interior(frame,box):
    """Conservative 3x3 sampling. Mixed and unclassified tiles keep stock scenery."""
    if frame is None:return False
    x,y,X,Y=box
    lat,lon,_=frame.enu_to_geodetic((x+X)/2,(y+Y)/2,0.)
    cc=country(float(lat),float(lon))
    if not cc:return False
    grid=np.array([(a,b) for a in (x,(x+X)/2,X) for b in (y,(y+Y)/2,Y)])
    la,lo,_=frame.enu_to_geodetic(*grid.T,0.)
    return all(code==cc for code in borders().codes_at(np.column_stack((la,lo))))

@lru_cache(16384)
def zone(y,x):
    if y is None or x is None or not 41<=y<=82:return ''
    if 41<=y<=44 and 39<=x<=47 and country(y,x)=='GE':return georgia.zone(y,x)
    if 44<=y<=53 and 22<=x<=41 and country(y,x)=="UA":return ukraine.zone(y,x)
    if 51<=y<=56.4 and 23<=x<=33 and country(y,x)=="BY":return "Belarus"
    if x<0:x+=360
    if x<19 or x>191:return ''
    if x<23.9 and y<56:z='Baltic'
    elif 59.8<=y<=66.7 and 28<=x<=37.9 and (y>60.85 or x>33):z='Karelia'
    elif 36<=x<=49 and y<=48.5:z='Coast' if x<40.5 and y<44.8 else 'South'
    elif 141<=x<=145 and 46<=y<=54:z='Sakhalin'
    elif x>=130 and y<59:z='Pacific'
    elif y>=66 or (x>=60 and y>=61) or (x>=105 and y>=58):z='North'
    elif x>=62 and y>=49:z='Siberia'
    else:return ''
    return z if borders().at(y,x if x<=180 else x-360)=='RU' else ''

def seed(s):return int(s.seed*1000000007)
def choose(s,lo,hi):
    z=getattr(s,'ru_zone',None)
    if not z or s.holes or s.min_h or s.portal or s.deck or s.fr_house or s.steeple or s.roof not in ('flat','hipped','gabled','skillion'):return ''
    f=s.floors or 0;k=seed(s)
    slope_limit=9 if z in gehomes.STYLES and f>=3 else 7 if z in ('Coast','Pacific') else 4
    if not 1<=f<=32 or not 2.3<=s.height<=105 or len(s.ring)>48 or hi-lo>slope_limit:return ''
    r=s.ring;e=np.roll(r,-1,axis=0)-r
    L=np.linalg.norm(e,axis=1)
    area=abs(r[:,0]@e[:,1]-r[:,1]@e[:,0])*.5
    if min(L)<.6 or max(L)<5.5 or sum(L)*f>4100 or not 35<=area<=5100:return ''
    if z in gehomes.STYLES and hi-lo>4:
        return gehomes.geurban.select(s,k,area,min(L),hi-lo) if s.cls in ("residential","apartments") else ''
    if s.cls in ('crane','gantry_crane','port_crane') and z in ('Pacific','Baltic','Sakhalin','South','Coast'):
        if s.roof=='flat' and 24<=s.height<=80 and len(r)==4 and 8<=min(L)<=25 and max(L)<36 and max(abs((e*np.roll(e,1,axis=0)).sum(1)/(L*np.roll(L,1))))<.06:return 'crane'
        return ''
    unknown=s.cls in ('',None,'building','yes')
    if s.cls in ('industrial','factory','manufacture','warehouse','hangar') and f<=4 and k%100<68:return 'works'
    if s.cls in ('shop','retail','supermarket','commercial','marketplace') and f<=(4 if z in ('Pacific','Sakhalin') else 2) and area<1050 and k%100<70:return 'shop'
    if z in gehomes.STYLES:return gehomes.select(s,k,area,min(L),hi-lo)
    if s.shop or s.plain or s.windows is False or not 2.35<=s.height/f<=4.35:return ''
    if f<=2 and area<=280 and (s.cls in ('house','residential','detached','dacha','cabin','bungalow') or (unknown and area>=50)) and k%100<75 and hi-lo<2.8:return 'home'
    if not (unknown or s.cls in ('apartments','residential')) or f<2 or area<105:return ''
    if z in ('Carpathians','Dnipro','BlackSea','Polissia','Podillia','Petrykivka') and (f>12 or k%100>=33):return ''
    if z=='Belarus' and (f>5 or k%100>=23):return ''
    if z in ('Baltic','Karelia') and f>5 or z=='Siberia' and f>9:return ''
    if k%100>=(72 if z=='North' else 52):return ''
    if z=='North' and f>=3 and len(r)==4 and min(L)>6 and hi-lo<1.4 and max(abs((e*np.roll(e,1,axis=0)).sum(1)/(L*np.roll(L,1))))<.05:return 'piles'
    if z in ('Coast','Pacific','Sakhalin') and f>=4 and s.roof=='flat' and len(r)==4 and min(L)>9 and max(abs((e*np.roll(e,1,axis=0)).sum(1)/(L*np.roll(L,1))))<.08 and (z=='Coast' or hi-lo>.8 or k%3==0):return 'terrace'
    return 'flat'

class Kit(works.Kit):
    def flush(self,m,materials,colors,tok=None):
        if not self.faces:return
        p,t,c=zip(*self.faces)
        if tok is not None:
            m.quads(np.asarray(p,float),np.zeros((len(p),4,2)),np.zeros(len(p),np.int64),[tok]);return
        uv=np.array([ukraine.ART[i-100] if i>=100 else works.UV[i%16] if i<32 else arcade.UV[i-32] for i in t])
        ids=np.array([(3 if i>=100 else min(i//16,2))*len(colors)+j for i,j in zip(t,c)],np.int64)
        m.quads(np.asarray(p,float),uv,ids,[(materials.index(mat),tuple(bytes.fromhex(x))+(255,)) for mat in ((MAT,works.MAT,arcade.MAT,ukraine.FOLK) if max(t)>=100 else (MAT,works.MAT,arcade.MAT)) for x in colors])

def pitched(a,r,top,hip,t,wall,col,steep,roof_col=0):
    L=np.linalg.norm(np.roll(r,-1,axis=0)-r,axis=1)
    A,B,C,D=np.roll(r,-int(L.argmax()),axis=0)
    u=(A+D)/2;v=(B+C)/2
    inset=min(.38,.42*min(L)/max(L)) if hip else 0
    left=u+(v-u)*inset;right=v+(u-v)*inset
    high=top+min(4.5,min(L)*(.42 if steep else .24))
    for x,y,Y,X in [(A,B,right,left),(C,D,left,right),(B,C,right,right),(D,A,left,left)]:
        tri=X is Y
        if tri:
            X=X+(x-y)*.001;Y=Y+(y-x)*.001
        a.q([(*x,top),(*y,top),(*Y,high),(*X,high)],wall if tri and not hip else t,col if tri and not hip else roof_col)

def pipe(a,x,X,y,z,r):
    for i in range(8):
        p,q=i*math.pi/4,(i+1)*math.pi/4
        a.q([a.pt(u,y+r*math.cos(t),z+r*math.sin(t)) for u,t in [(x,p),(X,p),(X,q),(x,q)]],15,6)

def draw(m,s,r,z0,top,lite,materials,kind,tok=None):
    z=s.ru_zone;k=seed(s);a=Kit(lite)
    if z in gehomes.STYLES and kind in ('home','gallery','extensions')+gehomes.geurban.KINDS:
        return gehomes.draw(m,s,r,z0,top,lite,materials,kind,k,tok)
    podillia=z=='Podillia'
    painted=(z=='Petrykivka' and k//100%100<48) or (podillia and k//100%100<22)
    if z in ('Petrykivka','Podillia','Polissia'):z='Dnipro'
    north=z in ('North','Siberia');south=z in ('South','Coast','BlackSea');east=z in ('Pacific','Sakhalin')
    home=kind=='home';shop=kind=='shop';plant=kind=='works';raised=kind=='piles'
    f=s.floors;H=s.height;g=top-H
    if kind=='crane':return gantry(m,r,z0,top,H,lite,materials,tok)
    palette=('4294c2','efae35','e37739','4ea498') if north else ('f3e2be','e5bd90','edd8bf','f8f5ea') if south else ('bbcccf','9caeb9','efe1cb','99bbc3')
    colors=['ffffff',palette[(k//100)%4] if z!='Coast' else 'fdfbf6','443632','575f62','b7442d','417676','bcc9ce','e7cb83','314656']
    e=np.roll(r,-1,axis=0)-r;L=np.linalg.norm(e,axis=1)
    front=s.front if s.front in range(len(r)) and L[s.front]>=5.5 else int(L.argmax())
    if z in ('Carpathians','Dnipro','BlackSea'):
        colors[1]=('fff6de','f3ead2','f7f3e9','f0dbab')[k%4]
        colors[5]=('3471a0','33877b','4a7997')[k%3]
    if home:wall={'Carpathians':1,'Dnipro':15,'BlackSea':(15,2)[k%2],'Belarus':(0,1,21,2)[k//101%4],'North':0,'Siberia':0,'Karelia':1,'Baltic':21,'South':(21,2,15)[k//100%3],'Coast':15,'Pacific':3,'Sakhalin':1}[z]
    elif plant or shop:wall=21 if z in ('Baltic','Karelia','South','Coast','Belarus') else 13 if plant and east else 14
    elif east:wall=10 if f>=12 else 9
    elif south:wall=15 if z=='Coast' or f>6 else (2,21)[k//100%2]
    else:wall={'Belarus':21,'Karelia':1,'Baltic':21}.get(z,15)
    col=1 if wall in (14,15,13) else 0
    base=g+(1.42 if raised else .28)
    h=(top-base)/f
    if kind=='terrace':
        rings=[r,r.mean(0)+(r-r.mean(0))*.88,r.mean(0)+(r-r.mean(0))*.76]
        for j in range(4):
            J=(j+1)%4
            for level in [1,2]:
                roofZ=base+h*(f-3+level)
                u,v=rings[level-1:level+1]
                a.q([(*u[j],roofZ),(*u[J],roofZ),(*v[J],roofZ),(*v[j],roofZ)],27)
            if tok is not None:
                zs=[z0,base+h*(f-2),top-h,top]
                for n,u in enumerate(rings):
                    a.q([(*u[j],zs[n]),(*u[J],zs[n]),(*u[J],zs[n+1]),(*u[j],zs[n+1])],15)
        a.q([(*p,top) for p in rings[-1]],27)
        if tok is not None:
            a.flush(m,materials,colors,tok);return
    if raised:
        for j in range(4):
            a.wall(r[j],e[j]/L[j])
            n=max(2,round(L[j]/3.8))
            for x in np.linspace(.43,L[j]-.43,n+1):
                if j%2 and (x<.5 or x>L[j]-.5):continue
                a.box(x-.21,x+.21,-.72,-.30,z0,base,27,0,True)
            if j==front:
                bays=max(1,round(L[j]/3.35));x=L[j]*(bays//2+.5)/bays
                a.box(x-1.25,x+1.25,-1.25,.22,z0,base+.05,27,0,True)
            if tok is None:
                a.panel(0,L[j],0,base-.18,base,27)
                if not lite:pipe(a,.1,L[j]-.1,-.76,g+.78,.14)
        if tok is None:a.q([(*p,base-.18) for p in r[::-1]],27)
        else:
            for j in range(4):
                a.wall(r[j],e[j]/L[j]);a.panel(0,L[j],0,base-.18,top,0)
            a.q([(*p,base-.18) for p in r[::-1]],0);a.q([(*p,top) for p in r],0)
            a.flush(m,materials,colors,tok);return
    for j,length in enumerate(L):
        a.wall(r[j],e[j]/length);main=j==front
        if not raised:a.panel(0,length,0,z0,base,9 if east or z=='Coast' else 27)
        n=max(1,round(length/(6 if shop or plant else 3.35)))
        w=length/n
        for i in range(n):
            x=i*w;X=x+w;c=x+w/2
            for b in range(f):
                lo=base+b*h;hi=lo+h
                if kind=='terrace':
                    R=rings[max(0,b-f+3)]
                    edge=R[(j+1)%4]-R[j];span=np.linalg.norm(edge)
                    a.wall(R[j],edge/span)
                    w=span/n;x=i*w;X=x+w;c=x+w/2
                t=6 if home and z=='Baltic' and b else wall
                a.panel(x,X,0,lo,hi,t,col)
                if w<1.8:continue
                entry=main and i==n//2 and not b
                if home and painted and main and b==f-1 and h>=2 and (not entry or h>=3.1):
                    a.panel(x+.025,X-.025,.039,hi-.125*h,hi-.018*h,104+k//23%2)
                if home and podillia and b==0 and not entry:
                    a.box(x,X,0,.21,g-.17,base+.155,106,0)
                if plant:
                    if main and not b and i%2==0:
                        a.panel(x+.55,X-.55,.06,g,lo+min(h*.8,5),23)
                        if not lite:
                            for q in (x+.36,X-.55):a.box(q,q+.18,0,.21,g,lo+min(h*.8,5),25)
                    else:a.panel(x+.35,X-.35,.05,lo+h*.48,lo+h*.81,22)
                elif shop:
                    if main or (not north and j==(front+1)%len(r)):
                        a.panel(x+.18,X-.18,.055,g if entry else lo+.12,lo+.69*h,79 if entry else 78 if not b else 22)
                        a.panel(x+.09,X-.09,.10,lo+h*.72,hi-.08,32+([38,20,6,30,1][(k+i)%5] if south and not b else (k//10+7*i+11*b)%40))
                        if not b and not lite:
                            a.box(x+.1,X-.1,0,1.25 if south else .55,lo+.68*h,lo+.72*h,12 if south else 15,0 if south else 3)
                            if south and not entry:
                                a.box(x+.35,X-.35,0,.85,g,g+.75,0,0)
                                a.box(x+.32,X-.32,.04,.86,g+.75,g+1.06,11,0)
                                a.box(x+.12,x+.21,.98,1.07,g,lo+.68*h,15,2,True)
                    elif not north:a.panel(x+.4,X-.4,.04,lo+.27*h,lo+.72*h,22)
                elif entry:
                    D=1.05 if home and north else .16
                    a.box(c-1,c+1,0,D,g,lo+min(2.36,h*.86),wall,col)
                    a.panel(c-.61,c+.61,D+.035,base if raised else g,lo+min(2.22,h*.82),26)
                    a.box(c-1.12,c+1.12,0,D+.38,lo+min(2.36,h*.86),lo+min(2.36,h*.86)+.14,15,3)
                    if raised:a.panel(c-.65,c+.65,.26,g,base,26)
                elif wall!=10:
                    d=min(w*.32,.66 if home and north else .91)
                    sill=lo+.24*h;head=lo+.8*h
                    a.panel(c-d,c+d,.055,sill,head,8 if z=='Karelia' else 7 if home or z=='Baltic' else 17+(k+i+b)%3)
                    if home and z in ('Carpathians','Dnipro','BlackSea') and not lite:
                        trim=2 if z=='Carpathians' else 5
                        for xx in (c-d-.105,c+d):a.box(xx,xx+.105,.01,.14,sill-.09,head+.08,15,trim)
                        a.box(c-d-.16,c+d+.16,.01,.18,head,head+.13,15,trim)
                        a.box(c-d-.15,c+d+.15,.01,.19,sill-.12,sill,15,trim)
                        if z=='Carpathians':a.box(c-d-.23,c+d+.23,0,.48,head+.13,head+.24,15,2)
                    if not home and b and z=='Dnipro' and main and i%3==1:
                        a.box(x+.08,X-.08,0,1.02,lo,lo+.16,15,0)
                        a.box(x+.08,X-.08,.94,1.02,lo+.16,lo+1.04,15,5,True)
                        for edge in (x+.08,X-.16):a.box(edge,edge+.08,0,.94,lo+.16,lo+1.04,15,5)
                    if home and z=='Karelia' and not lite:
                        a.box(c-d-.13,c+d+.13,0,.15,head,head+.16,15)
                        a.box(c-d-.09,c+d+.09,0,.14,sill-.1,sill,15)
                    if b and not home and (south or east) and main and (i%2==0 or z=='Coast'):
                        depth=(1.63 if z=='Coast' else 1.34 if south else .9)
                        a.box(x+.08,X-.08,0,depth,lo,lo+.16,15,0)
                        a.panel(x+.09,X-.09,depth-.04,lo+.16,lo+1.1,10 if east or z=='Coast' else 14)
                        if not lite:
                            for xx in (x+.09,X-.16):a.box(xx,xx+.07,0,depth-.04,lo+.16,lo+1.1,15,3)
                            a.box(x+.08,X-.08,0,depth,lo+1.1,lo+1.16,15,3)
                            if south:a.box(x+.11,X-.11,0,.88,head,head+.11,12 if z=='South' else 15)
        if home and not podillia and z in ('Dnipro','BlackSea'):a.box(0,length,0,.055,base,base+.17,15,5)
        if home and z=='Carpathians' and main:
            a.box(0,length,0,.88,top-.38,top-.25,15,2)
            for post in (.19,length-.29):a.box(post,post+.1,.66,.76,g,top-.38,15,2)
        if kind=='terrace':length=span
        if length>2:a.box(0,length,0,.12,top-.17,top,15,3)
        if main and east and shop and f>1 and H>=5 and not lite:
            for ix in (0,length-.66):
                a.box(ix,ix+.66,.12,.56,g+2.65,top-.14,15,4,True)
                for lev in range(4):
                    low=g+2.76+lev*(H-3)/4
                    a.panel(ix+.06,ix+.6,.59,low,low+(H-3)*.22,32+(k+lev*5)%40)
        if main and plant and north and length>9:
            for y in (.39,.91):pipe(a,.18,length-.18,y,g+min(5,H-.55),.226)
            for x in np.linspace(.23,length-.23,n+1):
                a.box(x-.09,x+.09,.54,.72,g,g+min(5,H-.55)-.2,15,3,True)
                a.box(x-.12,x+.12,.1,1.2,g+min(5,H-.55)-.35,g+min(5,H-.55)-.21,15,3,True)
    roof=len(r)==4 and min(L)>3 and (home or (z in ('Baltic','Karelia') and f<=5) or (plant and north) or (south and shop))
    if roof:pitched(a,r,top,south or z=='Dnipro' or (z=='Pacific' and home),4 if south or z=='Baltic' else 5,6 if z=='Baltic' and home else wall,col,home or z=='Baltic')
    a.flush(m,materials,colors)
    return roof or kind=='terrace'

def gantry(m,r,z0,top,H,lite,materials,tok):
    a=Kit(lite)
    e=np.roll(r,-1,axis=0)-r
    L=np.linalg.norm(e,axis=1);j=int(L.argmax())
    w=L[j];d=L[(j+1)%4];a.wall(r[j],e[j]/w)
    deck=top-H*.43
    left,right=.1*w,.9*w
    # Paired bogies and legs with a driveable opening.
    for x in (left,right):
        for y in (-.12*d,-.88*d):
            a.box(x-.74,x+.74,y-.82,y+.82,z0,top-H+.96,15,2,True)
            a.box(x-.52,x+.52,y-.55,y+.55,top-H+.96,deck,15,1,True)
        a.box(x-.87,x+.87,-d,0,deck-1.3,deck,15,1,True)
    for y in (-.17*d,-.83*d):a.box(left,right,y-.39,y+.39,deck-.94,deck,15,1,True)
    if tok is None:
        # Main box girders, portal towers, suspended spreader, operator and machinery cabins.
        for x in (left,right):
            a.box(x-.42,x+.42,-d*.54,-d*.46,deck,top,15,1,True)
            a.box(x-.5,x+.5,-1.42*d,1.32*d,deck,deck+1.12,15,1,True)
            for end in (-1.35*d,.28*d,1.26*d):
                for side in (1,-1):
                    a.q([a.pt(x+side*.04,y,z) for y,z in [(-.5*d,top-.15),(end,deck+1.1),(end,deck+1.3),(-.5*d,top+.05)]][::side],15,2)
        a.box(left-.5,right+.5,-d*.55,-d*.45,top-.72,top,15,1,True)
        a.box(left,right,-1.35*d,-.95*d,deck+1.13,deck+4,14,0,True)
        a.box(left,right,1.2*d,1.31*d,deck,deck+1.12,15,1,True)
        a.box(left,right,.45*d,.64*d,deck-.75,deck,15,2,True)
        a.box(left,left+2.1,.37*d,.59*d,deck-2.68,deck-.76,10,0,True)
        for x in (left+1,right-1):a.box(x-.055,x+.055,.53*d,.54*d,deck-5,deck-.76,15,2,True)
        a.box(left+.7,right-.7,.48*d,.59*d,deck-5.4,deck-5,15,3,True)
    a.flush(m,materials,['e7ece8','d3452a','343f49','f3b428'],tok)
    return True

# Approximate urban cores in degrees and km. Preserve the original mix here.
HUBS=georgia.HUBS+belarus.HUBS+ukraine.HUBS+(
    (55.75,37.62,46), (59.94,30.32,35), (43.59,39.73,33), # Moscow, St Petersburg, Sochi
    (55.03,82.92,23), (56.84,60.61,22), (55.79,49.12,21), # Novosibirsk, Ekaterinburg, Kazan
    (56.33,44.00,20), (55.16,61.40,19), (53.20,50.15,20),
    (54.99,73.37,19), (54.74,55.97,19), (47.23,39.72,20),
    (45.04,38.98,19), (56.01,92.87,21), (58.01,56.25,18),
    (51.67,39.20,18), (48.71,44.51,22), (43.12,131.89,18),
    (57.15,65.54,17), (54.71,20.51,14), (48.48,135.07,16),
    (52.29,104.28,15), (51.53,46.03,16), (42.98,47.50,15))
@lru_cache(32768)
def older_area(lat,lon):
    if lat is None or lon is None or not 41<=lat<=82:return False
    if not contains(lat,lon):return False
    scale=math.cos(math.radians(lat))
    return not any(abs(lat-y)<.5 and ((lat-y)**2+((lon-x)*scale)**2)*111**2<=r*r
                   for y,x,r in HUBS)
