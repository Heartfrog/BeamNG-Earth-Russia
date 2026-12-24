"""Footprint-driven residential bays, schools and fuel canopy trims."""
import math,zlib
import numpy as np
import works

MAT='bne_ru_lettering'
LABELS=np.array([[(.01+.98*x,1-(i+.06+.88*y)/4) for x,y in ((0,1),(1,1),(1,0),(0,0))] for i in range(4)])
PAIRS=[('d9d3bc','9b5945'),('dfe3de','437588'),('e2c499','905743'),
       ('b5c5be','4b6762'),('d5d2ce','657391'),('e3d7bd','986336')]

def flush(a,m,materials,colors):
    p,t,c=zip(*a.faces)
    tokens=[(materials.index(works.MAT),tuple(bytes.fromhex(x))+(255,)) for x in colors]
    tokens.append((materials.index(MAT),(255,255,255,255)))
    m.quads(np.asarray(p,float),np.asarray([works.UV[i] if i<16 else LABELS[i-16] for i in t]),
            np.asarray([j if i<16 else len(colors) for i,j in zip(t,c)],np.int64),tokens)

def school(s,lo,hi):
    return (s.cls=='school' and 1<=(s.floors or 0)<=6 and not
            (s.min_h or s.deck or s.portal or s.steeple or s.holes or s.fr_house)
            and 3<=s.height<=28 and hi-lo<3 and 4<=len(s.ring)<=72
            and np.max(np.ptp(s.ring,axis=0))>=14)

def draw(m,s,r,z0,top,lite,materials,k):
    # Each edge fits an integer bay count. Stair cores repeat along long slabs.
    a=works.Kit(lite)
    seed=int(s.seed*1000000007)
    schoolhouse=k==6
    wall,trim=('e8d6ae','874e40') if schoolhouse else PAIRS[(seed//101+k)%6]
    colors=['ffffff',wall,trim,'48565d','e9e4d7','918879']
    edges=np.roll(r,-1,axis=0)-r
    lengths=np.linalg.norm(edges,axis=1)
    front=s.front if s.front in range(len(r)) and lengths[s.front]>=10 else int(lengths.argmax())
    base=top-s.height
    floors=int(s.floors)
    h=s.height/floors
    for j,L in enumerate(lengths):
        if L<.001:continue
        a.wall(r[j],edges[j]/L)
        n=max(1,round(L/(3.55 if schoolhouse else 3.15)))
        w=L/n
        a.panel(0,L,0,z0,base+.26,11)
        for i in range(n):
            x=i*w; X=x+w; c=x+w/2
            core=j==front and (i==n//2 if schoolhouse else (i-n//2)%6==0)
            accent=(core or (k==1 and i%4==0) or (k==2 and i in (0,n-1))
                    or (k==3 and i%5 in (0,1)) or (k==5 and i%3==1))
            a.panel(x,X,0,base+.26,top,5 if k==2 else 0,2 if accent else 1)
            if w<1.6:continue
            for f in range(floors):
                z=base+f*h
                if core and not f:
                    a.panel(c-w*.35,c+w*.35,.06,base,z+min(h*.76,2.45),10)
                    a.box(x+.06,X-.06,0,1.2,z+.77*h,z+.82*h,0,3)
                    if schoolhouse:
                        a.box(c-2.4,c+2.4,0,.24,z+.83*h,z+.83*h+.78,16)
                        for dx in (-2,2):a.box(c+dx-.13,c+dx+.13,0,1.1,z,z+.82*h,0,2)
                    continue
                d=w*(.43 if schoolhouse else .21 if core else .31)
                sill=z+h*(.19 if core else .26)
                head=z+h*.83
                a.panel(c-d,c+d,.055,sill,head,6 if schoolhouse else 1+(seed+i+3*j+f*f)%3)
                if lite or core or schoolhouse or not f:continue
                # Paired loggias, glass stacks, inset brick bays, staggered
                # balconies, continuous galleries and projecting winter gardens.
                balcony=(i%6 in (1,2),i%4==0,i%3==1,(i+f)%3==0,
                         j==front,i%3==1)[k]
                if not balcony or L<8 or j!=front and L<16:continue
                left,right=(x+.025,X-.025) if k==4 else (x+.13,X-.13)
                depth=(.86,.65,.51,.9,.73,1.03)[k]
                a.box(left,right,0,depth,z+.05,z+.18,0,4)
                a.box(left,right,depth-.09,depth,z+.18,z+1.04,0,2 if k in (0,4) else 4,True)
                if k in (1,5):
                    a.box(left,right,.02,depth-.02,z+1.04,z+h,6,0)
                else:
                    for v in (left,right-.065):a.box(v,v+.065,0,depth-.1,z+.18,z+1.04,0,4)
            if not lite and k in (1,2,5) and accent:
                a.box(x,x+.12,0,.19,base+.26,top,0,4)
        if schoolhouse or k in (0,4):
            for f in range(1,floors):
                a.panel(0,L,.023,base+f*h-.14,base+f*h,0,2 if schoolhouse else 4)
        a.box(0,L,0,.2,top-.16,top,0,3)
    flush(a,m,materials,colors)

def station_mesh(fuel,origin,b,lite,ge=False,am=False,az=False):
    import gasstations as gs
    a=works.Kit(lite)
    for site in fuel:
        k=zlib.crc32(str(site['id']).encode())%(3 if az else 2)
        for p in site['props']:
            shape=p['shape']
            if shape not in (gs.ITA_AWNING,gs._ROOF,gs.ECA_UNIT):continue
            x,y,z=p['pos'];sx,sy,_=p['scale']
            angle=math.radians(p['yaw'])
            u=np.array([math.cos(angle),math.sin(angle)])
            v=np.array([-u[1],u[0]])
            c=np.array([x,y],float)-origin
            if shape==gs.ITA_AWNING:
                w=6*sx;d=6.53*sy;c-=v*d/2;z+=4.8
            elif shape==gs.ECA_UNIT:
                c+=u*1.285*sx-v*6.74*sy;w=8.815*sx;d=6.6*sy;z+=4.7
            else:w=7*sx;d=17.22*sy
            a.wall(c,u)
            # Wrap the existing roof, leaving stock pumps and triggers intact.
            for side in (1,-1):
                a.wall(c,u*side)
                if shape==gs.ITA_AWNING and side<0:continue
                edge=d/2+.12
                if az:
                    import azstreet
                    azstreet.canopy(a,w,edge,z,k,lite)
                    continue
                a.box(-w,w,edge-.24,edge,z-.08,z+.72,0,1+k,True)
                a.box(-w,w,edge,edge+.04,z+.02,z+.13,0,3 if k else 0)
                if ge or am:
                    a.box(-w,w,edge+.045,edge+.09,z+.61,z+.73,0,0,True)
                    for end in (-1,1):
                        for i in range(3):
                            q=end*(w-.28-.37*i)
                            a.box(q-.112,q+.112,edge+.06,edge+.108,z+.18,z+.54,0,3 if k else 0,True)
                    if not k:
                        a.box(-w*.46,w*.46,edge-.12,edge+.13,z+.72,z+1.08,0,1,True)
                length=min(2.55,w*.58)
                if am:
                    top=.6 if k else 1.04
                    a.panel(-length,length,edge+(.07 if k else .145),z+.15,z+top,32+k)
                else:a.panel(-length,length,edge+.07,z+.14,z+.60 if ge else z+.71,17+k)
                if k:
                    a.box(-length-.12,length+.12,edge-.32,edge+.09,z+.72,z+.88,0,3,True)
                if am and not lite and w>=6.6:
                    for x0 in (-w*.72,w*.72):
                        a.panel(x0-.65,x0+.65,edge+.065,z+.15,z+.58,34)
                if not lite and not ge and not am:
                    for x0 in (-w*.8,w*.8):
                        a.panel(x0-.49,x0+.49,edge+.06,z+.23,z+.62,19)
            for side in (1,-1):
                a.wall(c,v*side)
                a.box(-d/2,d/2,w-.1,w+.08,z-.07,z+.71,0,1+k,True)
    if not a.faces:return None
    m=b.Mesh()
    if az:
        import azstreet,amstreet
        amstreet.flush(a,m,b.MATERIALS,['ffffff','1461af','c92b36','00825d','f6b541','243855'],azstreet.MAT)
    elif am:
        import amstreet
        amstreet.flush(a,m,b.MATERIALS,['ffffff','b52930','096369','f8b733'])
    else:flush(a,m,b.MATERIALS,['ffffff','b1202d','13645b','f8b733'] if ge else ['ffffff','ba2822','15558c','ffc547'])
    P,U,T,M,C=m.arrays()
    return P,U,T,M,b.MATERIALS,C
