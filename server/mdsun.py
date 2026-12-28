"""Moldovan sunflower strips on mapped arable parcels. Non-colliding, two detail levels."""
import sys
from types import SimpleNamespace
import numpy as np
import mdland as land

def near(frame,box):
    x,y,X,Y=box
    a,b=np.meshgrid(np.linspace(x,X,max(3,int((X-x)/13))),np.linspace(y,Y,max(3,int((Y-y)/13))))
    return land.has(land.flags(*frame.enu_to_geodetic(a,b,0.)[:2]),land.SUN).any()

def lowlands(frame,points):
    import moldova
    return moldova.inside(*frame.enu_to_geodetic(*np.asarray(points).T,0.)[:2])

def approaches(items,origin):return ()

class Parcels(SimpleNamespace):
    def __len__(self):return len(self.ids)

def eligible(f,i):
    for key in ('crop','produce','trees'):
        if key not in f.attrs:continue
        value=str(f.attrs[key][i]).lower()
        if value in ('none','','nan','yes','unknown'):continue
        if not any(t in value for t in ('sunflower','floarea-soarelui','floarea soarelui','подсолнеч')):return False
    return True

def select(frame,jobs):
    if not jobs:return []
    # Reject even partial strips crossing the boundaries of the selected parcel or another land use.
    pts=np.array([j.c+j.u*a+j.u[::-1]*[1,-1]*b for j in jobs for a in (-3,0,3) for b in (-2.7,0,2.7)])
    y,x=frame.enu_to_geodetic(*pts.T,0.)[:2]
    f=land.flags(y,x)
    ok=land.inside(y,x)&land.has(f,land.SUN)&~land.has(f,land.NO_TREE|land.KNOWN|land.WOOD|land.PARK|land.LAWN)
    return [j for j,keep in zip(jobs,ok.reshape(-1,9).all(1)) if keep]

COLORS='374727 556c29 728036 95a33e d9a519 ffc727 ffdf38 623c1b 463023'.split()

def flowers(a,j,solid):
    if solid:return
    a.wall(j.c,j.u)
    w=j.width/2
    seed=int(j.seed)
    rng=np.random.default_rng((seed+round(j.c[0]*11)+round(j.c[1]*29))%2**32)
    for row in range(4):
        y=(row-1.5)*1.38
        z=.78+.04*((seed+row)%4)
        for side in (-1,1):
            r,l=sorted(((y+side*.54,-.13),(y+side*.14,z)),reverse=True)
            a.q([a.pt(-w,*r),a.pt(w,*r),a.pt(w,*l),a.pt(-w,*l)],7,1+(row+(side>0))%2)
        a.q([a.pt(-w,y+.14,z),a.pt(w,y+.14,z),a.pt(w,y-.14,z),a.pt(-w,y-.14,z)],7,4+row%2 if a.lite else 2)
        if a.lite:continue
        for k in range(6):
            x=-w+(k+.5)*j.width/6+rng.uniform(-.15,.15)
            b=y+rng.uniform(-.12,.12)
            h=z+rng.uniform(.27,.61)
            a.q([a.pt(x-.028,b,z-.1),a.pt(x+.028,b,z-.1),a.pt(x+.024,b,h),a.pt(x-.024,b,h)],7,1)
            for side in (-1,1):
                leaf=[a.pt(x-.22,b,z),a.pt(x-.09,b+.27*side,z+.19),
                      a.pt(x+.18,b+.51*side,z+.07),a.pt(x+.09,b,z+.02)]
                a.q(leaf if side>0 else leaf[::-1],7,2+(row+k)%2)
            # Octagonal gold corolla, angled toward the sun. The reverse has a green calyx.
            r=rng.uniform(.139,.193)
            def disc(u,v,lift=0):return a.pt(x+r*u,b-.48*r*v-lift,h+.88*r*v+lift*.55)
            for side in (-1,1):
                q=[disc(-.95,-.4),disc(-.4,-.95),disc(.4,-.95),disc(.95,-.4)] if side<0 else [
                    disc(.95,.4),disc(.4,.95),disc(-.4,.95),disc(-.95,.4)]
                a.q(q,7,5+(row+k)%2)
            q=[disc(-.95,-.4),disc(.95,-.4),disc(.95,.4),disc(-.95,.4)]
            a.q(q,7,5+(row+k)%2)
            a.q([disc(-.53,0,.008),disc(0,-.56,.008),disc(.53,0,.008),disc(0,.56,.008)],7,7+k%2)
            a.q([disc(-.9,0),disc(0,.92),disc(.9,0),disc(0,-.92)],7,3)

def mesh(b,jobs,origin,lite=False,solid=False):
    import kzhighart,sughdart
    return kzhighart.mesh(b,jobs,origin,lite,solid,flowers,sughdart.MAT,COLORS,sughdart.UV)

def apply(bld,frame,box,roads,walks,props,park,access,decks,rings,walls,rails,bands,ground,items,sea,fields):
    import osh,kzhighart
    layers=[]
    for f in fields:
        if f is None or not len(f) or 'class' not in f.attrs:continue
        ids=np.flatnonzero((f.kind==3)&(np.asarray(f.attrs['class'])=='farmland'))
        ids=[i for i in ids if eligible(f,i)]
        if ids:
            layers.append(Parcels(ids=np.asarray(f.ids)[ids],kind=np.full(len(ids),3),
                attrs={'class':np.full(len(ids),'farmland')},parts=lambda i,f=f,ids=ids:f.parts(int(ids[i]))))
    if not layers:return bld
    limits=list(rings)
    if bld:limits.extend(np.array([[r[0],r[1]],[r[3],r[4]]]) for r in bld[1] if len(r)>=6)
    paths=[dict(n=r['pts'],w=r['w']) for r in walks or () if len(r.get('pts',()))>1]
    _,_,jobs=osh.plan(frame,box,roads,walks,props,park,access+paths,decks,limits,walls,rails,bands,ground,
                       items,sea,layers,region=sys.modules[__name__],fields_only=True)
    picked=select(frame,jobs)[:32]  # At most 26,112 near vertices per tile.
    if not picked:return bld
    scene=kzhighart.attach(bld,picked,box,mesh,{'crop':(6.,2.82,1.8)})
    return (scene[0],bld[1] if bld else [],scene[2]) if scene else bld
