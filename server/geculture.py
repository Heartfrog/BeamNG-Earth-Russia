"""Georgian places of worship. Explicit map evidence selects the use, region selects the architecture."""
import math,re
import numpy as np

FORMS=('cathedral','monastery','timber_mosque','stone_mosque')
def classify(s,attrs,lat,lon,area):
    cls=str(attrs.get('class') or '').strip().lower()
    name=str(attrs.get('name') or '').strip().lower()
    sub=str(attrs.get('subtype') or '').lower()
    religion=str(attrs.get('religion') or '').lower()
    faith=str(attrs.get('denomination') or '').lower()
    generic=cls in ('','yes','building','religious','place_of_worship')
    worship=cls in ('religious','place_of_worship') or sub=='religious'
    if not generic and cls not in ('mosque','monastery','cathedral','church'):return ''
    if generic and sub not in ('','building','religious','unknown','other','place_of_worship'):return ''
    if any(token in name for token in ('ruins','former ','museum','school','hotel','სასტუმრო','ნანგრევ','მუზეუმ','სკოლა')):return ''
    if generic and re.search(r'\b(street|road|avenue|lane|market|restaurant|cafe|park|station|ქუჩა|გზა|გამზირი)\b',name):return ''
    muslim=religion in ('muslim','islam')
    mosque=cls=='mosque' or (generic and (re.search(r'\b(mosque|masjid|мечеть|cami|məscidi)\b',name)
            or 'მეჩეთ' in name or 'ჯამე' in name or (worship and muslim)))
    if mosque:
        if religion and not muslim:return ''
        if faith and faith not in ('sunni','shia','shiite','sufi','hanafi','shafi','jaafari','shia_ithna_ashari'):return ''
        if not 42<=area<=2350:return ''
        adjara=41.43<=lat<=41.91 and 41.53<=lon<=42.51
        return 'timber_mosque' if adjara and area<410 else 'stone_mosque'
    if religion and religion not in ('christian','orthodox','christianity'):return ''
    if faith and faith not in ('orthodox','georgian_orthodox','eastern_orthodox','georgian orthodox'):return ''
    if any(w in name for w in ('catholic','armenian','baptist','protestant','synagogue','mosque','buddhist',
                               'კათოლიკ','სომხურ','მეჩეთ','სინაგოგ','ბუდისტ','мечеть')):return ''
    if cls=='monastery' or (generic and any(w in name for w in ('monastery','convent','მონასტერ','მონასტრ','монастыр'))):
        return 'monastery' if 390<=area<=6500 else ''
    if 440<=area<=5600 and (cls=='cathedral' or any(w in name for w in ('cathedral','საკათედრო','კათედრალ'))):
        return 'cathedral'
    return ''

def fits(form,A,B,coverage):
    if form=='monastery':return A<=57 and B>=7.6 and A/B<3.4 and coverage>=.88
    if form=='cathedral':return A<=53 and B>=8.2 and A/B<3.6 and coverage>=.63
    return B>=2.85 and A<=33 and A/B<3.2 and coverage>=.81

def ring(c,u,r,n=12):
    v=np.array([-u[1],u[0]])
    t=np.arange(n)*2*math.pi/n
    return c+r*(np.cos(t)[:,None]*u+np.sin(t)[:,None]*v)

def drum(a,c,u,z,r,h,t,cap=5):
    from geheritage import band,edges,cross
    wall=ring(c,u,r)
    for j,p,d,L in edges(wall):
        a.wall(p,d)
        a.panel(0,L,0,z,z+h,11 if j%2==0 else 0)
        if not a.lite:a.box(0,.08,0,.11,z,z+h,0)
    ledge=ring(c,u,r*1.09)
    band(a,wall,z+h-.45,ledge,z+h-.29,0)
    band(a,ledge,z+h-.29,ledge,z+h+.03,14)
    band(a,ledge,z+h+.03,ring(c,u,.035),z+h+t,cap)
    cross(a,c,u,z+h+t-.03,min(2.55,r*.64))

def hall(a,c,u,A,B,z0,g,h,solid,wall=0,roof=5,entry=True):
    from geheritage import rectangle,prism,edges,gable
    r=rectangle(c,u,A,B)
    if solid:prism(a,r,z0,g+h,7);return
    prism(a,r,z0,g+.37,1)
    for j,p,d,L in edges(r):
        a.wall(p,d)
        bays=max(1,round(L/3.4))
        for i in range(bays):
            l=L*i/bays;end=L*(i+1)/bays;m=(l+end)*.5
            a.panel(l,end,0,g+.37,g+h,wall)
            if entry and j==3 and abs(m-L/2)<2:continue
            w=min(.64,(end-l)*.32)
            a.panel(m-w,m+w,.036,g+h*.29,g+h-.56,11 if wall==0 else 8)
            if not a.lite and i:a.box(l-.094,l+.094,0,.15,g+.22,g+h-.16,0)
        if entry and j==3:a.panel(L/2-1.03,L/2+1.03,.05,g,g+min(3.48,h-.31),10)
        a.box(-.07,L+.07,0,.15,g+h-.27,g+h,14)
    gable(a,r,g+h,min(B*.52,3.7),wall,roof)

def cathedral(a,c,u,A,B,z0,g,k,solid):
    from geheritage import prism
    v=np.array([-u[1],u[0]])
    r=min(A*.31,B*.46,8.6)
    h=min(18.,B*1.13)
    roof=5 if k%3 else 4
    # Tall crossing above low side aisles and an extended west porch.
    hall(a,c,u,A*.84,B*.52,z0,g,h,solid,roof=roof)
    hall(a,c+u*.07*A,v,B*.98,r*1.05,z0,g,h-.44,solid,roof=roof,entry=False)
    for sign in (-1,1):
        hall(a,c+v*B*.615*sign,u,A*.76,B*.182,z0,g,h*.59,solid,roof=roof,entry=False)
    hall(a,c-u*A*.87,u,A*.116,B*.286,z0,g,h*.58,solid,roof=roof)
    if solid:return
    # Stepped courses frame the narrower west entry.
    a.wall(c-u*A*.986,-v)
    for side in (-1,1):
        x=side*B*.228
        a.box(x-.18,x+.18,0,.27,g,g+h*.55,0)
    a.box(-B*.257,B*.257,0,.31,g+h*.515,g+h*.55,14)
    base=c+u*.07*A
    z=g+h+min(B*.27,3.7)
    prism(a,ring(base,u,r*1.04),g+h-.61,z,0)
    drum(a,base,u,z,r,1.5*r,1.56*r,roof)
    # Paired western belfries.
    for sign in (-1,1):
        p=c-u*A*.677+v*B*.658*sign
        radius=min(A*.108,B*.175)
        prism(a,ring(p,u,radius,8),g+h*.58,g+h*1.04,0)
        drum(a,p,u,g+h*1.04,radius*.97,radius*1.55,radius*1.83,roof)

def monastery(a,c,u,A,B,z0,g,k,solid):
    from geheritage import rectangle,edges,prism,band,church
    v=np.array([-u[1],u[0]])
    A-=.84;B-=.84
    r=rectangle(c,u,A,B)
    if not solid:prism(a,r,z0,g+.045,1,5)
    for j,p,d,L in edges(r):
        a.wall(p,d)
        runs=[(0,L)] if j!=3 else [(0,L/2-2.15),(L/2+2.15,L)]
        for l,end in runs:
            n=1 if solid else max(1,round((end-l)/4.3))
            for i in range(n):
                x=l+(end-l)*i/n;X=l+(end-l)*(i+1)/n
                a.box(x,X,-.28,.28,z0,g+2.4,1,0,True)
            if not solid:a.box(l,end,-.35,.35,g+2.4,g+2.63,0,0,True)
        if j==3:
            if not solid:
                a.box(L/2-2.71,L/2+2.71,-.64,.66,g+5.34,g+5.56,14,0,True)
                a.box(L/2-.073,L/2+.073,-.08,.08,g+5.55,g+6.92,7,6,True)
                a.box(L/2-.41,L/2+.41,-.08,.08,g+6.44,g+6.59,7,6,True)
            a.box(L/2-2.54,L/2+2.54,-.55,.55,g+4.65,g+5.34,0,0,True)
            for side in (-1,1):
                x=L/2+side*2.41
                a.box(x-.34,x+.34,-.54,.54,z0,g+4.65,0,0,True)
        base=ring(p,u,.93,10)
        prism(a,base,z0,g+3.33,1)
        if not solid:band(a,ring(p,u,1.04,10),g+3.32,ring(p,u,.04,10),g+4.16,5)
    church(a,(c+u*A*.14-v*B*.105,u,A*.53,B*.48),z0,g,min(9.,B*.73),'domed',k,solid)
    hall(a,c+v*B*.76,u,A*.73,min(2.46,B*.15),z0,g,3.65,solid,wall=1,roof=4)
    if A>15 and B>10:hall(a,c+u*A*.84-v*B*.21,v,B*.56,A*.095,z0,g,3.38,solid,wall=1,roof=4)

def crescent(a,c,u,z,r):
    a.wall(c,u)
    for i in range(12):
        def point(j,inner):
            t=math.radians(52+256*j/12)
            return a.pt(r*(math.cos(t)+(.47*math.sin(math.pi*j/12) if inner else 0)),0,z+r*math.sin(t))
        p=[point(i,0),point(i+1,0),point(i+1-.04,1),point(i+.04,1)]
        a.q(p,7,6);a.q(p[::-1],7,6)

def mosque(a,c,u,A,B,z0,g,k,wood,solid):
    from geheritage import rectangle,prism,edges,band,lid
    v=np.array([-u[1],u[0]])
    metal=16 if wood or k%2 else 12
    h=min(9.3,max(4.3,B*1.17))
    rad=min(1.12,.175*B,.139*A)
    center=c-u*(rad+.32)
    W=A-rad-.56
    base=rectangle(center,u,W,B*.9)
    tip=c+u*(A-rad-.14)+v*B*.48
    shaft=ring(tip,u,rad)
    tower=h*1.76+rad*3
    if solid:
        prism(a,base,z0,g+h,7)
        prism(a,shaft,z0,g+tower,7)
        return
    woodwall=6 if wood else 0
    prism(a,base,z0,g+.62,1)
    for j,p,d,L in edges(base):
        a.wall(p,d)
        count=max(1,int(L/2.52))
        for i in range(count):
            l=i*L/count;end=(i+1)*L/count;x=(l+end)*.5
            a.panel(l,end,0,g+.62,g+h,woodwall)
            w=min(.65,(end-l)*.29)
            for floor in range(2 if h>5.55 else 1):
                if j==3 and abs(x-L/2)<1.9 and floor==0:continue
                bottom=g+1.04+floor*h*.48
                a.panel(x-w,x+w,.045,bottom,bottom+min(1.99,h*.35),8)
                if not a.lite:a.box(x-w-.09,x+w+.09,0,.16,bottom-.14,bottom,7,5)
            if not a.lite and i:a.box(l-.062,l+.062,0,.1,g+.57,g+h,7,5)
        if j==3:
            a.panel(L/2-.98,L/2+.98,.14,g,g+2.82,15)
            a.box(L/2-1.42,L/2+1.42,0,.7,g+2.85,g+3.05,7,metal)
        a.box(-.07,L+.07,0,.18,g+h-.34,g+h,13,5)
    roof=rectangle(center,u,W+.32,B*.9+.32)
    band(a,base,g+h,roof,g+h,7,5)
    if wood:
        ridge=rectangle(center,u,max(W-B*.64,.14),.05)
        band(a,roof,g+h,ridge,g+h+B*.48,7,metal)
        lid(a,ridge,g+h+B*.48,metal)
        peak=g+h+B*.48
    else:
        prism(a,roof,g+h,g+h+.29,0)
        radius=min(W*.84,B*.72)
        peak=g+h+.27
        lower=ring(center,u,radius,16)
        band(a,lower,peak,lower,peak+.94,13)
        peak+=.94
        for theta in (.33,.68,1.02,1.32,1.56):
            upper=ring(center,u,radius*math.cos(theta),16)
            Z=g+h+1.21+radius*.92*math.sin(theta)
            band(a,lower,peak,upper,Z,7,metal)
            lower=upper;peak=Z
    band(a,ring(center,u,.057),peak-.06,ring(center,u,.045),peak+.55,7,6)
    crescent(a,center,u,peak+.91,.4)
    for lo,hi,r,R,t,col in ((z0,g+2,1,1,1,0),(g+2,g+tower-3,1,.68,woodwall,0),
            (g+tower-3,g+tower-2.45,.68,1.28,0,0),(g+tower-2.45,g+tower-1.61,1.28,1.28,13,5),
            (g+tower-2.45,g+tower,.65,.65,woodwall,0),(g+tower,g+tower+2.9,.96,.028,7,metal)):
        band(a,ring(tip,u,rad*r),lo,ring(tip,u,rad*R),hi,t,col)
    lid(a,ring(tip,u,rad*1.28),g+tower-1.61,5)
    crescent(a,tip,u,g+tower+3.22,.34)

def draw(a,box,form,z0,g,k,solid):
    c,u,A,B=box
    if u[0]<0:u=-u
    if form=='cathedral':cathedral(a,c,u,A,B,z0,g,k,solid)
    elif form=='monastery':monastery(a,c,u,A,B,z0,g,k,solid)
    else:mosque(a,c,u,A,B,z0,g,k,form=='timber_mosque',solid)
