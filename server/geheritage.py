"""Old Tbilisi, Georgian churches and highland houses. All coordinates are tile-local."""
import math
import numpy as np
import gehomes,geurban,geculture
MAT='bne_ge_heritage'
# Approximate historic neighbourhoods, not administrative boundaries.
OLD=((41.691,44.807,.88),(41.695,44.799,.76),(41.694,44.817,.60),(41.703,44.797,.64))
SVAN=((43.044,42.727,3.2),(42.916,43.011,1.55),(43.007,42.89,1.8),(43.038,42.634,2.3))
PAINT='337574 488596 4e7053 774438 82583e 42706a 8f6338 516c80'.split()
WASH='e5b68e e9d59f e2b4a6 c4d0bc e4d9c3 aec7ca'.split()
def near(y,x,centres):
    return any(((y-a)*111)**2+((x-b)*82)**2<r*r for a,b,r in centres)

def classify(s,attrs,lat,lon,area,part):
    if part or attrs.get('_parts_drawn') or s.fr_house or s.deck:return ''
    cultural=geculture.classify(s,attrs,lat,lon,area)
    if cultural:return cultural
    cls=s.cls
    name=str(attrs.get('name') or '').lower()
    kind=str(attrs.get('subtype') or '').lower()
    k=int(s.seed*1000000007)
    unknown=cls in ('','building','yes',None)
    sacred=cls in ('church','chapel','cathedral')
    if sacred or cls in ('place_of_worship','religious') or kind=='religious' or unknown:
        religion=str(attrs.get('religion') or '').lower()
        faith=str(attrs.get('denomination') or '').lower()
        if religion and religion not in ('christian','orthodox','christianity'):return ''
        if faith and faith not in ('orthodox','georgian_orthodox','eastern_orthodox','georgian orthodox'):return ''
        desc=' '.join((name,str(attrs.get('religion') or ''),str(attrs.get('denomination') or ''))).lower()
        if any(t in desc for t in ('mosque','synagogue','catholic','armenian','baptist','muslim','jewish','islam','lutheran','protestant','მეჩეთ','სინაგოგ','კათოლიკ','სომხურ','ბაპტისტ')):return ''
        if sacred or any(t in desc for t in ('orthodox','cathedral','ეკლესი','სამებ','ტაძარ','სამლოცველ','მართმადიდებ','chapel','church')):
            if not 18<=area<=2900:return ''
            if cls=='chapel' or 'სამლოცველ' in name or 'chapel' in name or area<72:return 'chapel'
            return 'basilica' if area<165 and cls!='cathedral' and k%3 else 'domed'
    if not unknown and cls not in ('tower','watchtower','defensive_tower','house','residential','detached','apartments','cabin','hotel','guest_house','retail'):return ''
    if s.ge_year and s.ge_year>=1955:return ''
    if near(lat,lon,OLD) and 2<=s.floors<=4 and 45<=area<=920 and cls not in ('tower','watchtower','defensive_tower'):
        if s.ge_year or k%100<86:return 'sololaki' if k%3==0 else 'balcony'
    if s.ru_zone!='GE_Highland':return ''
    svan=near(lat,lon,SVAN)
    if svan and 13<=area<=90 and (unknown or cls in ('tower','watchtower','defensive_tower')):
        if any(t in name for t in ('water','telecom','electric','antenna','წყალ','ანძა')):return ''
        mapped=cls in ('tower','watchtower','defensive_tower') or 'კოშკ' in name or 'tower' in name
        if mapped or (not name and 11<=s.height<=28):
            return 'tower'
    if s.floors not in (1,2,3) or not 42<=area<=320 or s.shop or s.plain:return ''
    if cls not in ('house','residential','detached','cabin','guest_house') and not (unknown and area>65 and k%100<46):return ''
    if svan and area>=108 and s.floors<=2 and k//11%100<23:return 'compound'
    if svan or k%100<65:return 'machubi' if svan or k%2 else 'lodge'
    return ''

def choose(s,box):
    form=s.ge_form
    if not form or not s.ru_site or s.holes or s.min_h or s.portal or s.deck or s.fr_house:return ''
    c,u,a,b=box
    p=s.ring
    area=abs(np.dot(p[:,0],np.roll(p[:,1],1))-np.dot(p[:,1],np.roll(p[:,0],1)))*.5
    if form in geculture.FORMS:
        return form if b>0 and geculture.fits(form,a,b,area/(4*a*b)) else ''
    if b<1.7 or a>39 or a/b>4.4:return ''
    church=form in ('chapel','domed','basilica')
    if area/(4*a*b)<(.63 if church else .86):return ''
    if form=='tower' and (a/b>1.45 or s.height>32):return ''
    if form=='compound' and (b<3.6 or a<6.4):return 'machubi'
    if church and b<3.8:return 'chapel'
    return form

class Kit(gehomes.Kit):
    def export(self,m,materials,colors,tok):
        if not self.faces:return
        p,t,c=zip(*self.faces)
        palette=[(materials.index(MAT),tuple(bytes.fromhex(col))+(255,)) for col in colors]
        m.quads(np.array(p,float),gehomes.UV[list(t)],np.zeros(len(t),np.int64) if tok else np.array(c,np.int64),[tok] if tok else palette)

def rectangle(c,u,a,b):
    v=np.array([-u[1],u[0]])
    return np.array([c-a*u-b*v,c+a*u-b*v,c+a*u+b*v,c-a*u+b*v])

def edges(p):
    for i,x in enumerate(p):
        y=p[(i+1)%len(p)];L=np.linalg.norm(y-x)
        yield i,x,(y-x)/L,L

def band(a,r,z,R,Z,t,col=0):
    for j in range(len(r)):
        i=(j+1)%len(r)
        a.q([(*r[j],z),(*r[i],z),(*R[i],Z),(*R[j],Z)],t,col)

def lid(a,r,z,col):
    # Triangles are avoided in the quad stream by splitting each fan sector in two.
    if len(r)==4:a.q([(*p,z) for p in r],7,col);return
    c=r.mean(0)
    for i,p in enumerate(r):
        a.q([(*p,z),(*((p+r[(i+1)%len(r)])/2),z),(*c,z),(*((p+r[i-1])/2),z)],7,col)

def prism(a,r,z,Z,t,col=0):
    band(a,r,z,r,Z,t,col);lid(a,r,Z,col)

def gable(a,r,z,h,wall,roof):
    x,y,Y,X=r
    p=(x+X)*.5;q=(y+Y)*.5
    for l,b,c,d in ((x,y,q,p),(Y,X,p,q)):
        a.q([(*l,z),(*b,z),(*c,z+h),(*d,z+h)],roof)
    for l,b,c in ((y,Y,q),(X,x,p)):
        a.q([(*l,z),(*b,z),(*(c+.002*(b-l)),z+h),(*(c+.002*(l-b)),z+h)],wall)

def cross(a,c,u,z,h):
    a.wall(c,u)
    a.box(-h*.047,h*.047,-.047,.047,z,z+h,7,6,True)
    a.box(-h*.31,h*.31,-.061,.061,z+.61*h,z+.7*h,7,6,True)

def church(a,box,z0,g,H,form,k,collision):
    c,u,A,B=box
    if u[0]<0:u=-u
    v=np.array([-u[1],u[0]])
    dome=form=='domed'
    roof=5 if k%3 else 4
    height=max(3.4,min(H,A*.92,10.5))
    z=g+height
    main=rectangle(c,u,A*.98,B*(.67 if dome else .94))
    wings=[main]
    if dome:wings.append(rectangle(c,v,B*.98,min(A*.46,B*.65)))
    for j,r in enumerate(wings):
        Z=z-j*.23
        if collision:prism(a,r,z0,Z,7);continue
        prism(a,r,z0,g+.34,1)
        for i,x,axis,L in edges(r):
            a.wall(x,axis)
            count=max(1,round(L/2.8))
            for b in range(count):
                l=L*b/count;end=L*(b+1)/count
                a.panel(l,end,0,g+.34,Z,0)
            door=i==3 and j==0
            if door:
                w=min(1.22,L*.27)
                a.panel(L/2-w,L/2+w,.045,g,Z-.44 if height<4 else g+3.36,10)
                if not a.lite:
                    for side in (-1,1):
                        t=L/2+side*(w+.08)
                        a.box(t-.105,t+.105,0,.21,g,g+2.66,0)
            for b in range(count):
                mid=L*(b+.5)/count
                if door and abs(mid-L/2)<1.84:continue
                if j==1 and i%2==0 or dome and j==0 and i%2==0 and abs(mid-L/2)<B*.67:continue
                w=min(.61,L/count*.31)
                a.panel(mid-w,mid+w,.035,g+.29*height,Z-.61,11)
                if not a.lite and b:
                    a.box(L*b/count-.09,L*b/count+.09,0,.17,g+.25,Z-.32,0)
            a.box(0,L,0,.12,Z-.37,Z-.12,14)
            a.box(-.07,L+.07,0,.18,Z-.12,Z+.055,7,5)
        rise=min(3.25,B*(.47 if dome else .59))
        gable(a,r,Z,rise,0,roof)
    if collision:return
    peak=z+rise
    if dome:
        radius=min(4.65,B*.57,A*.37)
        def loop(r):
            return np.array([c+r*(math.cos(i*math.pi/6)*u+math.sin(i*math.pi/6)*v) for i in range(12)])
        low=loop(radius);outer=loop(radius*1.08)
        Z=peak+radius*1.52
        band(a,low,z,low,peak,0)
        for i,p,axis,L in edges(low):
            a.wall(p,axis)
            a.panel(0,L,0,peak,Z,11 if i%2==k%2 else 0)
            if not a.lite:a.box(0,.11,0,.11,peak,Z,0)
        band(a,outer,Z-.23,outer,Z+.08,14)
        band(a,low,Z-.39,outer,Z-.23,0)
        peak=Z+radius*1.43
        band(a,outer,Z+.08,loop(.045),peak,roof)
    cross(a,c,u,peak-.04,min(1.9,.95+.07*A))

def tower(a,c,u,half,z0,g,H,collision):
    r=rectangle(c,u,half,half)
    crown=g+H-2.43
    if collision:
        band(a,r,z0,r*.77+c*.23,crown+1.92,1)
        lid(a,r*.77+c*.23,crown+1.92,1);return
    prism(a,r,z0,g+.24,1)
    floors=max(3,min(5,round(H/4)))
    for i in range(floors):
        p=rectangle(c,u,half*(1-.23*i/floors),half*(1-.23*i/floors))
        q=rectangle(c,u,half*(1-.23*(i+1)/floors),half*(1-.23*(i+1)/floors))
        lo=g+.24+(crown-g-.24)*i/floors
        hi=g+.24+(crown-g-.24)*(i+1)/floors
        band(a,p,lo,q,hi,1)
        for j,x,axis,L in edges(p):
            a.wall(x,axis)
            if i==0 and j==0:a.panel(L/2-.54,L/2+.54,.018,g,g+1.94,15)
            if i and (i+j)%2==0:
                mid=L*(.45 if j%2 else .55)
                def slot(l,t):return a.pt(l,.022-half*.23/floors*t,lo+t*(hi-lo))
                a.q([slot(mid-.38,.34),slot(mid+.38,.34),slot(mid+.38,.76),slot(mid-.38,.76)],12)
    cap=rectangle(c,u,half*.91,half*.91)
    band(a,q,crown,cap,crown+.51,1)
    for j,x,axis,L in edges(cap):
        a.wall(x,axis)
        n=4 if half>2.45 else 3
        for i in range(n):
            w=L/n;l=i*w
            a.panel(l,l+w,0,crown+.51,crown+1.81,1)
            a.panel(l+.18*w,l+.82*w,.026,crown+.58,crown+1.31,7,4)
            if not a.lite:
                a.box(l,l+.19*w,0,.115,crown+.16,crown+1.72,1)
                for sign in (-1,1):
                    b=l+w*(.5+.265*sign)
                    a.box(b-.065,b+.065,0,.075,crown+1.12,crown+1.38,1)
    gable(a,cap,crown+1.81,.62,1,5)


def city(a,r,g,z0,H,f,k,front,form):
    h=H/f
    wood=form=='balcony'
    for j,x,u,L in edges(r):
        a.wall(x,u)
        n=max(1,round(L/2.8));w=L/n
        public=j==front
        turn=j==(front+1)%len(r) and wood and k%4!=1
        a.panel(0,L,0,z0,g+.25,1)
        for i in range(n):
            l=i*w;end=l+w;mid=l+w/2
            for b in range(f):
                lo=g+b*h;hi=lo+h
                door=not b and public and i==n//2
                masonry=not b or k//4%3==0
                a.panel(l,end,0,lo+(.25 if not b else 0),hi,2 if masonry else 3,0 if masonry else 1)
                if w<1.55:continue
                if door:
                    d=min(1.22,w*.44)
                    a.panel(mid-d,mid+d,.04,g,hi-.17,10)
                else:
                    d=min(w*.29,.67)
                    sill=lo+.20*h;head=hi-.22*h
                    a.panel(mid-d,mid+d,.042,sill,head,9 if b and wood and (i+k)%3==1 else 8)
                    if not a.lite:
                        a.box(mid-d-.085,mid+d+.085,0,.116,head,head+.16,14,5)
                        a.box(mid-d-.13,mid+d+.13,0,.17,sill-.10,sill,7,5)
                        for xx in (mid-d-.087,mid+d):a.box(xx,xx+.087,0,.105,sill,head,7,5)
                gallery=b and (public or (turn and i<2)) and (wood or (i+b+k)%3==0)
                if not gallery:continue
                depth=(.82+.09*(k%4)) if wood else .62
                a.box(l,end,0,depth+.07,lo-.14,lo+.045,7,2)
                a.panel(l+.025,end-.025,depth-.035,lo+.075,lo+.88,13,2)
                a.box(l,end,depth-.08,depth+.035,lo+.88,lo+.96,7,2,True)
                for pos in (l+.035,end-.095):
                    a.box(pos,pos+.06,depth-.09,depth,lo+.04,hi-.11 if wood else lo+.93,7,2,True)
                if wood:
                    a.box(l,end,0,depth+.035,hi-.24,hi-.14,7,2)
                    if (k+i)%5==0 and i in (0,n-1):
                        a.panel(l+.10,end-.10,depth-.052,lo+.965,hi-.245,9)
                    elif not a.lite:
                        # Curved, cut-out timber spandrels below the gallery beam.
                        for m in range(10):
                            def edge(t):
                                return hi-.27-.54*(1-math.sqrt(max(0,1-(2*t-1)**2)))
                            t=m/10;T=(m+1)/10
                            def pt(v,y):return a.pt(l+.09+(w-.18)*v,depth-.052,y)
                            a.q([pt(t,edge(t)),pt(T,edge(T)),pt(T,hi-.23),pt(t,hi-.23)],7,2)
                if not a.lite:
                    for xx in (l+.18,end-.29):
                        a.q([a.pt(xx,0,lo-.63),a.pt(xx+.105,0,lo-.63),
                             a.pt(xx+.105,depth-.04,lo-.14),a.pt(xx,depth-.04,lo-.14)],7,2)
                if wood and b==f-1:
                    a.q([a.pt(l,depth+.12,hi-.13),a.pt(end,depth+.12,hi-.13),
                         a.pt(end,0,hi+.15),a.pt(l,0,hi+.15)],4 if k%2 else 5)
        for b in range(1,f+1):
            z=g+b*h
            a.box(0,L,0,.145,z-.15,z-.025,14 if b==f else 7,5)
        if wood and public and k%2==0 and not a.lite:geurban.foliage(a,.20,.16,g,h,k)

def mountain(a,r,g,z0,H,f,k,front,form):
    timber=form=='lodge'
    for j,x,u,L in edges(r):
        a.wall(x,u);n=max(1,round(L/3.1));w=L/n
        a.panel(0,L,0,z0,g+.14,1)
        for i in range(n):
            l=i*w;end=l+w;c=(l+end)/2
            for b in range(f):
                lo=g+b*H/f;hi=g+(b+1)*H/f
                t=6 if b and (timber or k%4==0) else 1
                a.panel(l,end,0,lo+(.14 if not b else 0),hi,t)
                if w<1.55:continue
                if j==front and not b and i==n//2:
                    a.panel(c-.62,c+.62,.04,g,lo+min(2.1,H/f*.88),15)
                else:
                    width=.57 if b or timber else .31
                    Z=lo+H/f*.74
                    a.panel(c-width,c+width,.045,Z-width*1.82,Z,8)
                    if not a.lite:a.box(c-width-.13,c+width+.13,0,.17,Z,Z+.13,6)
                if b==f-1 and j==front and b and (timber or k%3):
                    gehomes.veranda(a,l,end,.77,lo,hi,False,False,a.lite,False)
                    if i==n-1:a.box(end-.11,end,.665,.77,lo,hi,6,2,True)
        a.box(0,L,0,.23,g+H-.16,g+H,6)
    A,B,C,D=r
    long=np.linalg.norm(B-A);short=np.linalg.norm(D-A)
    rise=min(3.5,short*(.41 if timber else .22))
    gable(a,r,g+H,rise,6 if timber else 1,5)
    if not a.lite and long>5:
        a.wall(A,(B-A)/long)
        a.box(long*.18,long*.18+.51,-short*.38,-short*.38+.45,g+H-.12,g+H+rise+.62,1,0,True)

def draw(m,s,box,form,g,z0,lite,materials,tok=None):
    c,u,A,B=box
    k=int(s.seed*1000000007)
    H=s.height
    trim=PAINT[k//13%len(PAINT)] if form in ('balcony','sololaki') else '755235'
    colors=['ffffff',WASH[k//33%6],trim,'a06d52','31291f','ead6ad','ae874d']+geurban.COLORS[7:]+['435d35','788d45']
    a=Kit(lite)
    if form in geculture.FORMS:
        geculture.draw(a,box,form,z0,g,k,tok is not None)
    elif form in ('domed','chapel','basilica'):
        church(a,box,z0,g,H,form,k,tok is not None)
    elif form=='tower':
        tower(a,c,u,B*.99,z0,g,H,tok is not None)
    else:
        old=form in ('balcony','sololaki')
        r=s.ring if old else rectangle(c,u,A,B)
        if form=='compound':
            half=min(2.84,B*.64,A*.34)
            side=1 if k%2 else -1
            tower(a,c+side*u*(A-half),u,half,z0,g,14.1+k%5,tok is not None)
            r=rectangle(c-side*u*half,u,A-half,B)
        lens=np.linalg.norm(np.roll(r,-1,axis=0)-r,axis=1)
        front=int(lens.argmax())
        if old and s.front in range(len(r)) and lens[s.front]>3:front=s.front
        if tok is not None:
            prism(a,r,z0,g+H,7)
        elif old:
            city(a,r,g,z0,H,s.floors,k,front,form)
            if len(r)==4 and geurban.rectangle(r):
                import russian
                russian.pitched(a,r,g+H,True,4 if k%2 else 5,2,0,False)
            else:
                # The stock roof builder handles irregular blocks.
                a.export(m,materials,colors,None)
                return False
        else:
            mountain(a,r,g,z0,H,s.floors,k,front,form)
    a.export(m,materials,colors,tok)
    return True
