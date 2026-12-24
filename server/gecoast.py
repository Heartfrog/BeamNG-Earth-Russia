"""Modular Batumi skyline and Black Sea resort plots, in local metres."""
import math
import numpy as np
from geheritage import near,rectangle,edges,band,lid,prism
import gehomes

MAT='bne_ge_coast'
KINDS=('sail','arc','twins','terrace','riviera','villa')
# Local catchments in km, deliberately smaller than the provincial profile.
BATUMI=((41.651,41.635,1.95),(41.636,41.612,1.65),(41.620,41.595,1.55))
RESORTS=((41.546,41.565,1.45),(41.569,41.57,1.35),(41.684,41.699,1.45),
         (41.716,41.733,1.5),(41.754,41.745,1.45),(41.817,41.775,1.65),
         (41.841,41.777,1.65),(41.865,41.777,1.65),(41.921,41.767,1.6),
         (41.996,41.763,1.8),(42.035,41.734,1.45))
GLASS='78cee2 93c5f0 8dd5ca 96b1d4 d6b49a'.split()
TRIM='f6f2e6 ffffff e6e8ed e9d7b5'.split()
def choose(s,attrs,lat,lon,area,part):
    if s.ru_zone not in ('GE_Adjara','GE_West') or part or attrs.get('_parts_drawn'):return ''
    if s.holes or s.min_h or s.portal or s.deck or s.fr_house or s.historic or (s.ge_year and s.ge_year<1995):return ''
    city=near(lat,lon,BATUMI)
    if not city and not near(lat,lon,RESORTS):return ''
    if not 2<=s.floors<=85 or not 2.25<=s.height/s.floors<=5.2 or not 115<=area<=6200:return ''
    hotel=s.cls in ('hotel','resort','guest_house','apart_hotel','motel') or attrs.get('tourism') in ('hotel','resort','guest_house')
    anon=s.cls in ('','building','yes',None)
    if not hotel and not anon and s.cls not in ('residential','apartments','office','commercial'):return ''
    import buildings
    _,_,A,B=buildings.oriented_box(s.ring)
    if B<4.2 or A>55 or A/B>4.6 or area/(4*A*B)<.83:return ''
    k=int(s.seed*1000000007)
    n=s.floors
    if city and n>=14 and B>=6 and (hotel or k%100<(76 if anon else 91)):
        if A>=14 and A/B>1.42 and k//11%3==0:return 'twins'
        return 'sail' if k//31%2 else 'arc'
    if not hotel and (n<5 or s.cls in ('commercial','office') or k%100>=(32 if anon else 52)):return ''
    if n<=4:return 'villa'
    return 'terrace' if k//13%2 else 'riviera'

def circle(c,r,n,turn=0):
    t=np.arange(n)*2*math.pi/n+turn
    return c+r*np.stack([np.cos(t),np.sin(t)],axis=1)

def palm(a,c,g,h,k):
    bend=np.array([math.sin(k),math.cos(k)])*h*.055
    top=c+bend
    band(a,circle(c,.21,6),g,circle(top,.13,6),g+h,13)
    # Folded leaves in two tiers, with the outer tips drooping below the crown.
    for j in range(7 if a.lite else 13):
        angle=k+2.4*j
        d=np.array([math.cos(angle),math.sin(angle)])
        v=np.array([-d[1],d[0]])
        length=min(h*.39,2.35)*(1 if j<7 else .79)
        high=1.1 if j>=7 else .48
        tip=.54 if j>=7 else -.76
        def point(r,w,z):return (*(top+length*(r*d+w*v)),g+h+z)
        for sign in (-1,1):
            p=[point(0,0,0),point(.47,0,high),point(1,0,tip),point(.53,.148*sign,high-.23)]
            a.q(p,7,5+j%3);a.q(p[::-1],7,5+j%3)

def shade(a,c,g,k):
    band(a,circle(c,.045,4),g,circle(c,.045,4),g+2.38,7,2)
    rim=circle(c,1.22,8)
    cap=circle(c,.08,8)
    for i in range(8):
        p=[(*rim[i-1],g+1.95),(*rim[i],g+1.95),(*cap[i],g+2.41),(*cap[i-1],g+2.41)]
        a.q(p,7,1 if i%2 else 8+k%2);a.q(p[::-1],7,1 if i%2 else 8+k%2)

def outline(c,u,A,B,style,t):
    v=np.array([-u[1],u[0]])
    if style=='sail':
        # Both long faces sweep inwards toward an offset crown.
        c=c+u*A*.19*t*t
        A*=1-.26*t*t
        B*=1-.14*t
        q=.34
    elif style=='arc':
        theta=np.linspace(0,2*math.pi,13)[:-1]+math.pi/12
        return c+A*np.cos(theta)[:,None]*u+B*np.sin(theta)[:,None]*v
    elif style=='riviera':
        return np.array([c+u*x*A-v*B*(1-.21*x*x) for x in (-1,-.5,0,.5,1)]+[c+u*A+v*B,c-u*A+v*B])
    else:return rectangle(c,u,A,B)
    return np.array([c+x*A*u+y*B*v for x,y in ((q-1,-1),(1-q,-1),(1,q-1),(1,1-q),(1-q,1),(q-1,1),(-1,1-q),(-1,q-1))])

def storeys(a,c,u,A,B,z,h,n,style,k,collision):
    def ring(i):return outline(c,u,A,B,style,i/n)
    rail=style not in ('sail','twins')
    stride=n if collision else (4 if a.lite else 1)
    for i in range(0,n,stride):
        j=min(n,i+stride)
        r,R=ring(i),ring(j)
        lo,hi=z+i*h,z+j*h
        if collision:
            band(a,r,lo,R,hi,7)
            continue
        for face,x,d,L in edges(r):
            end=(face+1)%len(r)
            bays=max(1,round(L/(13 if a.lite else 6.6)))
            for b in range(bays):
                def at(p,t):return p[face]+(p[end]-p[face])*t/bays
                tile=(15 if rail else 14) if a.lite and j-i>=2 else (4 if rail else 0)+(b+face*3+i*5+k)%(3 if rail else 4)
                a.q([(*at(r,b),lo),(*at(r,b+1),lo),(*at(R,b+1),hi),(*at(R,b),hi)],tile,(1 if k%2 else 0) if rail else 3)
        if not a.lite and (rail or j%5==0 or j==n):
            # Slab lips have top and underside surfaces for street-level views.
            wide=R+(R-R.mean(0))*min(.095,(.59 if rail else .23)/max(A,B))
            band(a,R,hi-.17,wide,hi-.17,7,2)
            band(a,wide,hi-.17,wide,hi,7,1)
            band(a,wide,hi,R,hi,7,1)
    cap=ring(n)
    top=z+n*h
    lid(a,cap,top,2)
    if collision:return
    centre=cap.mean(0)
    # Inset service penthouses, with a raised, raked glass lantern on sail towers.
    if style=='sail':
        foot=centre+(cap-centre)*.79
        tip=centre+(cap-centre)*.68
        heights=top+2.3+(tip-centre)@u/A*3.1
        for j in range(len(foot)):
            a.q([(*foot[j-1],top),(*foot[j],top),(*tip[j],heights[j]),(*tip[j-1],heights[j-1])],8,3)
            a.q([(*tip[j-1],heights[j-1]),(*tip[j],heights[j]),(*tip[j],heights[j]+.23),(*tip[j-1],heights[j-1]+.23)],7,1)
        # Planar sloped lid.
        for j,x in enumerate(tip):
            def raised(p):return (*p,top+2.53+(p-centre)@u/A*3.1)
            a.q([raised(x),raised((x+tip[(j+1)%len(tip)])*.5),raised(centre),raised((x+tip[j-1])*.5)],7,2)
    else:
        p=rectangle(centre,u,A*.34,B*.32)
        height=min(2.6,.62+h*n*.052)
        prism(a,p,top,top+height,8,3)
        prism(a,rectangle(centre,u,A*.36,B*.35),top+height,top+height+.2,7,1)
        if not a.lite:
            for side in (-1,1):
                vent=centre+side*.59*A*u
                prism(a,rectangle(vent,u,A*.085,B*.16),top,top+.64,7,4)

def draw(m,s,box,form,g,z0,lite,materials,tok=None):
    c,u,A,B=box
    k=int(s.seed*1000000007)
    if s.front in range(len(s.ring)):
        front=s.ring[(s.front+1)%len(s.ring)]-s.ring[s.front]
        if front@u<0:u=-u
    v=np.array([-u[1],u[0]])
    a=gehomes.Kit(lite)
    collision=tok is not None
    n=s.floors
    h=s.height/n
    roof=g+h
    colors=['ffffff',TRIM[k//7%4],'444f5b',GLASS[k//37%5],'bba881','406133','68843c','849e43','ee764a','179dad','d6cbb1']
    resort=form in ('villa','terrace','riviera')
    # Recess the lobby into the footprint to leave a planted forecourt.
    yard=min(4.8,B*.44)
    centre=c+v*yard*.5
    depth=B-yard*.5
    base=rectangle(centre,u,A,depth)
    if collision:
        prism(a,base,z0,roof,7)
    else:
        prism(a,rectangle(c,u,A,B),z0,g+.06,7,10)
        for j,x,d,L in edges(base):
            a.wall(x,d)
            count=max(1,round(L/6))
            for i in range(count):a.panel(i*L/count,(i+1)*L/count,0,g+.06,roof,8,3)
            if j==0:
                w=min(3.8,L*.23)
                a.box(A-w,A+w,0,min(2.1,yard*.76),roof-.31,roof-.1,7,1)
                if resort:a.panel(A-w,A+w,min(2.1,yard*.76)+.02,roof-.98,roof+.19,9+k%3)
                for side in (-1,1):
                    pos=c+u*side*(A-1.65)-v*(B-yard*.45)
                    prism(a,circle(pos,.68,8),g+.06,g+.53,7,1)
                    palm(a,pos,g+.53,4.4+(k+side*3)%8*.28,k%21+side)
                    if A>18 and not lite:palm(a,pos-u*side*5.3,g+.06,4.15,k%13)
        lid(a,base,roof,10)
    def block(p,X,Y,Z,N,style):storeys(a,p,u,X,Y,Z,h,N,style,k,collision)
    if form=='twins':
        for side in (-1,1):
            block(centre+u*(side*.51*A),A*.427,depth*.91,roof,n-1 if side==1 else round(.71*n),'twins')
    elif form=='terrace':
        low=max(2,(n-1)//2)
        block(centre,A*.964,depth*.96,roof,low,form)
        block(centre+v*depth*.18,A*.78,depth*.72,roof+low*h,n-1-low,form)
    else:
        pool=resort and depth>6.5 and A>9
        P=centre+v*depth*(.34 if pool else .025)
        block(P,A*.95,depth*(.61 if pool else .944),roof,n-1,form)
        if pool and not collision:
            a.wall(centre,u)
            y=depth*.68
            a.box(-A*.54,A*.54,y-1.38,y+1.38,roof,roof+.18,7,1,True)
            a.q([a.pt(x,b,roof+.195) for x,b in ((-A*.51,y+1.23),(A*.51,y+1.23),(A*.51,y-1.23),(-A*.51,y-1.23))],12)
            for side in (-1,1):
                shade(a,centre+u*(side*A*.76)-v*y,roof,k)
                if not lite:
                    for l in (-1,1):
                        x=side*A*.76+l*.55
                        a.box(x-.32,x+.32,y-.82,y+.82,roof,roof+.31,7,1,True)
    if collision:a.flush(m,materials,colors,tok)
    elif a.faces:export(a,m,materials,colors)
    return True

def row_mesh(b,rows,origin,lite):
    a=gehomes.Kit(lite)
    for _,x,y,z,yaw,_,height,*rest in rows:
        palm(a,np.array([x,y])-origin,z-.12,height*.83,yaw)
    m=b.Mesh()
    export(a,m,b.MATERIALS,['ffffff']*5+['406133','68843c','849e43'])
    p,u,t,ids,col=m.arrays()
    return p,u,t,ids,b.MATERIALS,col

def export(a,m,materials,colors):
    p,t,col=zip(*a.faces)
    palette=[(materials.index(MAT),tuple(bytes.fromhex(x))+(255,)) for x in colors]
    m.quads(np.asarray(p,float),gehomes.UV[list(t)],np.array(col,np.int64),palette)
