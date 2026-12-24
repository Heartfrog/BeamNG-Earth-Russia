"""Footprint-fit Georgian homes. Seeded bay choices are shared across levels of detail."""
import numpy as np
import arcade,geurban
MAT='bne_ge_homes'
UV=np.array([[((i%4*512+6+500*x)/2048,1-(i//4*512+506-500*y)/2048)
              for x,y in ((0,0),(1,0),(1,1),(0,1))] for i in range(16)])
STYLES={
    'GE_West':('oda','oda','oda','garden','gallery'),
    'GE_Adjara':('oda','oda','garden','gallery','gallery'),
    'GE_East':('garden','garden','garden','gallery','oda'),
    'GE_Tbilisi':('gallery','gallery','gallery','garden','oda'),
    'GE_Highland':('mountain','mountain','mountain','oda','garden')}
TRIM='387775 568c9c 864938 895d42 3e6458 704337 e4dcc6 446586'.split()
PLASTER='ecd5b6 e8c086 d7b699 bdcbb0 e8aca0 fff2d8 c6d4dc d5c4ac'.split()
ROOFS='ad5033 913e32 626f75 467065 963b2f ab623b 615956'.split()

def select(s,k,area,short,relief):
    urban=geurban.select(s,k,area,short,relief)
    if urban:return urban
    if s.shop or s.plain or s.windows is False or not 2.3<=s.height/s.floors<=4.4:return ''
    unknown=s.cls in ('',None,'yes','building')
    if s.floors<=2 and area<=330 and short>=3.3 and relief<2.8:
        if s.cls in ('house','detached','dacha','cabin','residential','bungalow') or (unknown and 56<=area<210 and k%100<55):
            return 'home'
    if s.floors<3 or area<90 or short<2.4:return ''
    if s.cls not in ('apartments','residential') and not (unknown and k%100<52):return ''
    if s.floors<=4 and area<480 and s.ru_zone=='GE_Tbilisi':return 'gallery'
    if s.floors>16 or (s.ru_zone=='GE_Adjara' and s.floors>8):return ''
    return 'extensions' if k%100<76 else ''

class Kit(arcade.Kit):
    def q(self,pts,t,c=0):self.faces.append((pts,7 if t==51 else t,c))
    def flush(self,m,materials,colors,tok):
        if not self.faces:return
        p,t,c=zip(*self.faces)
        if tok is not None:
            m.quads(np.asarray(p,float),np.zeros((len(p),4,2)),np.zeros(len(p),np.int64),[tok])
        else:
            palette=[(materials.index(MAT),tuple(bytes.fromhex(x))+(255,)) for x in colors]
            m.quads(np.asarray(p,float),UV[list(t)],np.array(c,np.int64),palette)

def veranda(a,x,X,d,lo,hi,entry,ornate,lite,collision):
    # Leave a passage on the ground floor. Posts sit at bay boundaries.
    if collision:
        a.box(x,x+.105,d-.105,d,lo,hi,7,0,True)
        if not entry:a.box(x+.105,X,d-.08,d,lo,lo+.87,7,0,True)
        return
    a.box(x,X,0,d+.09,lo-.12,lo+.055,7,2)
    a.box(x,x+.105,d-.105,d,lo,hi,7,2,True)
    a.box(x,X,0,d+.09,hi-.15,hi-.04,7,2)
    if not entry:
        a.box(x+.105,X,d-.086,d,lo+.83,lo+.915,7,2,True)
        a.panel(x+.105,X,d-.025,lo+.095,lo+.26,14,2)
        if not lite:
            for j in np.arange(x+.21,X-.05,.235):a.panel(j,j+.055,d-.018,lo+.25,lo+.84,7,2)
    if not lite and ornate:
        cap=hi-.15
        for start,end in ((x+.105,min(x+.67,(x+X)/2)),(X,max(X-.56,(x+X)/2))):
            for i in range(4):
                l,r=sorted((start+(end-start)*i/4,start+(end-start)*(i+1)/4))
                a.panel(l,r,d-.05,cap-.52*(1-i*.235)**2,cap,7,2)

def draw(m,s,r,z0,top,lite,materials,kind,k,tok=None):
    import russian
    if kind in geurban.KINDS:return geurban.build(m,s,r,z0,top,lite,materials,kind,k,tok)
    style=STYLES[s.ru_zone][k//103%5] if kind=='home' else kind
    flat=style=='extensions'
    colors=['ffffff',PLASTER[k//11%8],TRIM[k//37%8],ROOFS[k//79%7],
            '554335','797b76','a6b6b5','dae2dc','8e6746','94786a','527577']
    colors.extend(geurban.COLORS[11:16]+['435d35','788d45'])
    a=Kit(lite);collision=tok is not None
    f=s.floors;g=top-s.height;h=(s.height-.17)/f
    edges=np.roll(r,-1,axis=0)-r;lengths=np.linalg.norm(edges,axis=1)
    front=s.front if s.front in range(len(r)) and lengths[s.front]>=5 else int(lengths.argmax())
    metal=style in ('oda','mountain') or k//19%3==0
    for j,L in enumerate(lengths):
        a.wall(r[j],edges[j]/L)
        main=j==front
        n=max(1,round(L/(3.25 if flat else 2.72)))
        w=L/n
        if not collision:a.panel(0,L,0,z0,g+.17,2,5)
        left=0 if style=='oda' or n<4 else (k//17)%2
        right=n if n<4 or style=='oda' else n-k//29%2
        for i in range(n):
            seed=k//7+137*i+71*j
            x=i*w;X=x+w;c=(x+X)*.5
            depth=.76+.17*(seed%4)
            extension=flat and w>=2.3 and (main or L>13) and (i+k//13)%3!=1 and n>=3
            first=1+seed%max(1,min(3,f-2))
            last=f-(seed//5%max(1,min(3,f-first)))
            if extension and first<last:
                for xx in (x+.18,X-.29):
                    a.box(xx,xx+.105,depth-.17,depth-.06,z0,g+.17+first*h,7,4,True)
            for b in range(f):
                lo=g+.17+h*b;hi=lo+h
                door=main and i==n//2 and not b
                t,col=1,1
                if flat:t,col=(6,0) if k//9%3 else (0,0)
                elif style=='mountain':t,col=(2,0) if not b else (3,8)
                elif style=='oda':t,col=(2,0) if not b and f>1 else (3,1)
                elif style=='garden' and not b:t,col=(0,0) if k%2 else (2,0)
                elif style=='gallery' and k//17%3==0:t,col=0,0
                if not collision:a.panel(x,X,0,lo,hi,t,col)
                if w<1.68:continue
                if extension and first<=b<last:
                    if collision:continue
                    # Stacked self-built rooms on steel supports with mixed infill.
                    v=(seed*43+b*19+k//83)%7
                    a.box(x+.07,X-.07,0,depth,lo-.085,hi-.09,(0,3,6,1,5,6,3)[v],(0,6,0,1,5,0,7)[v])
                    a.panel(x+.13,X-.13,depth+.03,lo+.29*h,hi-.38,12 if v%3 else 9)
                    a.box(x+.04,X-.04,0,depth+.09,hi-.14,hi-.055,7,5)
                    if not lite and v in (0,3,5):a.box(X-.94,X-.21,depth,depth+.28,lo+.05,lo+.55,15)
                    continue
                porch=not flat and main and left<=i<right and (b>0 or style in ('oda','garden') or f==1)
                if porch:
                    d=(.79 if style=='gallery' else 1.03)+.13*(k%3)
                    veranda(a,x,X,d,lo,hi,door,style in ('gallery','oda'),lite,collision)
                    if not collision and not lite and not door and (i==left or i==right-1) and k%5!=0:
                        geurban.foliage(a,x+.06,d+.045,lo,h,k+i+17*b)
                    if not door and (i==left or i==right-1):
                        sx=x+.04 if i==left else X-.08
                        a.box(sx,sx+.04,0,d-.11,lo+.8,lo+.89,7,2,True)
                    if i==right-1:a.box(X-.105,X,d-.105,d,lo,hi,7,2,True)
                if collision:continue
                if door:
                    a.panel(c-.59,c+.59,.04,g-.03,lo+min(h*.87,2.26),11)
                    if not porch:a.box(c-.83,c+.83,0,.72,lo+h*.88,lo+h*.88+.11,7,2)
                else:
                    width=min(w*.29,.76 if flat else .59)
                    sill=lo+h*.24;head=lo+h*.78
                    a.panel(c-width,c+width,.045,sill,head,8+(seed+b*5+k//151)%3)
                    if not flat and not lite:
                        a.box(c-width-.1,c+width+.1,0,.14,sill-.08,sill,7,2)
                        if style!='mountain' and k%3:
                            for xx in (c-width-.2,c+width+.01):a.panel(xx,xx+.19,.06,sill,head,3,2)
                    if flat and not lite and (seed+23*b)%6==0:
                        a.box(c+.06,c+.76,0,.32,lo+.06,lo+.55,15)
        if not collision:
            a.box(0,L,0,.18,top-.05,top+.08,7,5 if flat else 2)
            if main and not flat and w>=1.68:
                # Sloping canopy over the top gallery, overlapping the eave.
                reach=(.79 if style=='gallery' else 1.03)+.13*(k%3)+.14
                x=left*w;X=right*w
                a.q([a.pt(x,reach,top-.02),a.pt(X,reach,top-.02),
                     a.pt(X,.04,top+.12),a.pt(x,.04,top+.12)],5 if metal else 4,3)
    roof=not flat and len(r)==4 and min(lengths)>3
    if flat and not collision and s.roof=='flat':geurban.rooftop(a,r,top,k)
    if roof and not collision:
        russian.pitched(a,r,top,style!='mountain' and (style!='gallery' or k%2==0),5 if metal else 4,2,0,style=='mountain',roof_col=3)
    a.flush(m,materials,colors,tok)
    return roof
