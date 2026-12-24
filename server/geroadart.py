"""Low-poly Georgian road furniture. Coordinates in the anchor frame until export."""
from typing import NamedTuple
import numpy as np
import gehomes

MAT='bne_ge_roads'
COLORS='ffffff 84837b 413d37 694933 b09b78 555f60 f6ede0 f6b531 b94026 83974b 5297ba 936323 817565 353a3e f2a800 0033a0 d90012 496636 31573b 406674'.split()
class Job(NamedTuple):
    kind:str
    c:np.ndarray
    u:np.ndarray              # local x. Its right normal faces the traffic.
    z:float
    width:float
    rise:float=0.
    height:float=0.
    seed:int=0

from azflora import COLORS as PLANT_COLORS
COLORS+=PLANT_COLORS

def build(a,j,solid):
    if j.kind in ('az_apple','az_citrus','az_irrigation','az_tea_row','az_topiary'):
        if not solid:
            import azflora
            azflora.draw(a,j)
        return
    if j.kind in ('kz_aryk','kz_grate','kz_slab'):
        import almaty
        return almaty.aryk(a,j,solid)
    if j.kind=='kz_median':
        import astana
        return astana.median_art(a,j,solid)
    if j.kind.startswith('az_'):
        import azroadart
        return azroadart.build(a,j,solid)
    kind,c,u,g,w,_,H,k=j
    a.wall(c,u)
    X=w*.5
    def box(x,y,r,b,z,Z,t=7,col=0):
        a.box(x,y,r,b,z,Z,t,col,True)
    if kind in ('barrier','am_barrier','block','bend'):
        b=X-.025 if kind!='block' else X*.83
        top=.84 if kind!='block' else .64
        pattern=1+k%2 if kind!='block' else (3 if k%2 else 0)
        if solid:box(-b,b,-.3,.3,-.4,top)
        else:
            box(-b,b,-.31,.31,-.38,.21,0,1)
            box(-b,b,-.205,.205,.21,top,pattern,1)
            a.panel(-b,b,.209,.21,top,pattern)
            if kind=='am_barrier':
                box(-.07,.07,-.06,.06,top,top+.36)
                box(-.07,.07,-.06,.06,top+.36,top+.56,7,13)
                box(-.07,.07,-.06,.06,top+.56,top+.62)
                box(-.075,.075,-.04,.04,top+.4,top+.52,7,8)
            if kind=='bend':
                # Two faces, one for each legal approach on two-way curves.
                box(-.046,.046,-.15,-.06,top,1.98,7,5)
                a.wall(c,np.array([u[1],-u[0]]))
                box(-.5,.3,-.049,.049,1.26,2.06,7,5)
                a.panel(-.5,.3,.055,1.26,2.06,8)
                a.panel(.3,-.5,-.055,1.26,2.06,9)
    elif kind in ('wall','net'):
        box(-X,X,-.38,.25,-.72,H,4,1 if solid else 0)
        if solid:return
        box(-X,X,-.44,.31,H,H+.14,0,1)
        if kind=='net':
            # Actual open mesh, so the hillside shows through.
            for x in (-X,0,X-.08):
                box(x,x+.08,-.08,.04,H+.14,H+2.45,7,5)
            for z in (H+.24,H+2.36):box(-X,X,-.05,.005,z,z+.052,7,5)
            if a.lite:return
            for sign in (-1,1):
                for start in np.arange(-X-1.8,X,.52):
                    l=max(-X,start);r=min(X,start+1.8)
                    if r-l<.04:continue
                    def pt(x,d):return a.pt(x,.018,H+1.32+sign*(x-start-.90)*1.15+d)
                    p=[pt(l,0),pt(r,0),pt(r,.025),pt(l,.025)]
                    a.q(p,7,5);a.q(p[::-1],7,5)
    elif kind=='channel':
        if solid:return
        box(-X,X,-.33,.33,-.19,.022,0,2)
        for side in (-1,1):
            box(-X,X,side*.277-.055,side*.277+.055,.022,.18,0,1)
        box(-X,X,-.218,.218,.022,.03,7,13)
    elif kind=='drain':
        if solid:return
        box(-X,X,-.5,.5,-.46,.04,0,1)
        box(-X,X,-.32,.32,.04,.052,3,2)
        for s in (-1,1):
            box(-X,X,s*.405-.095,s*.405+.095,.04,.18,0,1)
    elif kind=='gallery':
        # X runs along the centreline, H is the clear half-span.
        box(-X-.11,X+.11,-H-.52,H+.52,6.3,6.93,0,1)
        box(-X-.07,X+.07,-H-.48,-H,-1,6.3,4)
        box(-X,-X+.45,H,H+.47,-1,6.3,0,1)
        if not solid:
            box(-X-.08,X+.08,H,H+.6,5.79,6.32,0,1)
            box(-X-.04,-X+.5,H-.02,H+.53,-.25,.88,1,1)
    elif kind in ('portal','am_portal'):
        if solid:return  # native lining provides collision
        for side in (-1,1):
            x=side*(X+.56)
            box(x-.53,x+.53,-.36,.48,-1,H+.65,5,4)
            box(x-.59,x+.59,.48,.55,.1,1.,1)
            for z in (1.1,H-.53):box(x-.58,x+.58,-.38,.61,z,z+.19,0,4)
            box(x-.14,x+.14,.48,.58,1.35,H-.73,4,4)
        box(-X-1.24,X+1.24,-.34,.58,H+.08,H+1,5,4)
        box(-X-1.36,X+1.36,-.42,.66,H+1,H+1.21,0,1)
        if kind=='portal':a.panel(-.61,.61,.60,H+.13,H+.95,14)
        else:
            for i in range(3):a.panel(-.78,.78,.60,H+.14+i*.26,H+.14+(i+1)*.26,7,14+i)
        for m in range(-int(X//1.5),int(X//1.5)+1):
            if m:box(1.35*m-.14,1.35*m+.14,.58,.66,H+.29,H+.77,4,1)
    elif kind=='lookout':
        box(-X,X,-1.65,1.65,-2,.09,4,1)
        if solid:
            box(-X,X,-1.65,-1.5,.09,1.08);return
        for x in np.linspace(-X+.08,X-.08,5):box(x-.055,x+.055,-1.62,-1.50,.09,1.19,7,5)
        for z in (.53,1.11):box(-X,X,-1.64,-1.49,z,z+.08,7,5)
        for x in (-1.76,1.76):
            for dx in (-.73,.73):box(x+dx-.06,x+dx+.06,.25,.68,.09,.54,7,5)
            box(x-1,x+1,.2,.76,.54,.63,6,3)
            box(x-1,x+1,.71,.8,.63,1,6,3)
        box(-.07,.07,-.6,-.46,.09,1.35,7,5)
        box(-.15,.15,-.9,-.31,1.35,1.62,7,2)
    elif kind=='hill_cross':
        box(-.97,.97,-.88,.88,-1.1,.57,4,1)
        box(-.68,.68,-.64,.64,.57,1.03,5,4)
        if solid:return
        h=5.6+k%3*.58
        box(-.135,.135,-.13,.13,1.03,h,7,6)
        box(-1.42,1.42,-.13,.13,h-1.66,h-1.38,7,6)
        box(-.19,.19,-.14,.14,1.03,1.43,7,5)
    elif kind in ('cross','shrine'):
        box(-.51,.51,-.44,.44,-.55,.49,4,1)
        if solid:return
        h=.49
        if kind=='shrine':
            box(-.41,.41,-.35,.35,.49,1.55,5,4)
            a.panel(-.26,.26,.36,.66,1.44,7,2)
            box(-.03,.03,.36,.39,.77,1.37,7,7)
            box(-.18,.18,.36,.39,1.11,1.17,7,7)
            box(-.53,.53,-.44,.44,1.55,1.73,3,2)
            h=1.73
        r=.44 if kind=='shrine' else 1.
        box(-.09*r,.09*r,-.09*r,.09*r,h,h+2*r,6,3)
        box(-.59*r,.59*r,-.085*r,.085*r,h+1.33*r,h+1.51*r,6,3)
    else:
        tile={'honey':10,'fruit':11,'water':12}[kind]
        box(-1.55,1.55,-.82,.84,-.45,.93,6,3)
        if solid:return
        for x in (-1.48,1.48):
            for y in (-.71,.70):box(x-.056,x+.056,y-.06,y+.06,.93,2.38,7,3)
        box(-1.86,1.86,-1.03,1.23,2.32,2.47,13,6)
        a.q([a.pt(x,y,2.48) for x,y in ((-1.86,1.23),(1.86,1.23),(1.86,-1.03),(-1.86,-1.03))],13)
        box(-1.84,1.84,1.12,1.22,1.91,2.33,tile)
        box(-1.5,1.5,-.76,-.68,.93,2.35,6,3)
        for i in range(3):
            x=i-1
            box(x-.46,x+.46,-.06,.73,.93,1.08,6,4)
            col=(8,9,7)[i] if tile==11 else 11 if tile==10 else 10
            for l in range(1 if a.lite else 4):
                p=x-.41+.21*l;q=p+(.81 if a.lite else .171)
                z=(1.32,1.24,1.46)[tile-10]
                if a.lite:
                    box(p,q,.26,.54,1.08,z,7,col)
                elif tile==11:
                    for dx,y,bottom in ((0,.49,1.08),(.04,.24,1.08),(.015,.35,1.21)):
                        # Octagonal fruit with a smaller flat top.
                        cx=(p+q)*.5+dx
                        def ring(r,h):
                            return [a.pt(cx+r*xx,y+r*yy,h) for xx,yy in
                                    ((1,0),(.7,.7),(0,1),(-.7,.7),(-1,0),(-.7,-.7),(0,-1),(.7,-.7))]
                        lo=ring(.065,bottom);mid=ring(.105,bottom+.08);hi=ring(.055,bottom+.16)
                        for t in range(8):
                            a.q([lo[t],lo[t-1],mid[t-1],mid[t]],7,col)
                            a.q([mid[t],mid[t-1],hi[t-1],hi[t]],7,col)
                        a.q(hi[::2][::-1],7,col)
                else:
                    width=.025 if tile==12 else 0
                    box(p+width,q-width,.31,.5,1.08,z,7,col)
                    if tile==12:
                        box(p+.05,q-.05,.35,.46,z,z+.07,7,10)
                        a.panel(p+.025,q-.025,.504,1.19,1.31,7,6)
                    else:a.panel(p,q,.504,1.13,1.24,7,7)
                    cap=z+(.07 if tile==12 else 0)
                    box(p+width*2,q-width*2,.31,.51,cap,cap+.04,7,7 if tile==10 else 6)

def mesh(b,jobs,origin,lite=False,solid=False):
    a=gehomes.Kit(lite)
    for job in jobs:
        start=len(a.faces)
        build(a,job,solid)
        if start==len(a.faces):continue
        p,t,col=zip(*a.faces[start:])
        pts=np.asarray(p,float)
        pts[:,:,2]+=job.z+((pts[:,:,:2]-job.c)@job.u)*(job.rise/job.width)
        pts[:,:,:2]-=origin
        a.faces[start:]=zip(pts,t,col)
    if not a.faces:return
    m=b.Mesh()
    pts,tiles,colors=zip(*a.faces)
    palette=[(b.MATERIALS.index(MAT),tuple(bytes.fromhex(col))+(255,)) for col in COLORS]
    m.quads(np.asarray(pts,float),gehomes.UV[list(tiles)],np.asarray(colors,np.int64),palette)
    p,u,t,mi,col=m.arrays()
    return p,u,t,mi,b.MATERIALS,col
