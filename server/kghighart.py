"""Kyrgyz road kit. Local +Y faces the road. Lengths are metres."""
import numpy as np
import geroadart as shared
import gehomes,kzhighart
from geroadart import Job

MAT='bne_kg_highways'
UV=np.concatenate([gehomes.UV[:12],np.array([
    [((i%8*256+3+250*x)/2048,1-(1536+i//8*64+62-60*y)/2048)
     for x,y in ((0,0),(1,0),(1,1),(0,1))] for i in range(64)])])
# Width, half-depth, height. Linear elements carry their measured length and slope.
SIZE={'cafe':(8.8,3.3,5.1),'fuel':(10.,3.6,5.8),'memorial':(1.55,.75,2.6),
      'lookout':(6.6,1.7,1.8),'pass':(3.6,.17,3.4),'herd':(1.15,.15,3.),
      'snow':(.12,.08,2.7),'post':(.18,.12,1.12),'gallery':(5.,0,7.),
      'wall':(5.,.5,4.),'net':(5.,.5,6.3),'barrier':(5.,.32,.9),
      'block':(5.,.37,.84),'bend':(5.,.45,2.1),'drain':(5.,.5,.2)}
# The top of the livestock sign converges to the top of the triangle.
UV[10,2:,0]=[(1024+263)/2048,(1024+249)/2048]
LIGHT={'portal','shed_portal','post','snow','herd','pass','drain'}

def draw(a,j,solid):
    kind,c,u,g,w,rise,H,k=j
    if solid and kind in LIGHT:return
    if kind in ('wall','net','bend','drain','gallery','lookout','barrier'):
        return shared.build(a,j,solid)
    a.wall(c,u)
    X=w/2
    def box(x,X,y,Y,z,Z,col=0,t=7):
        a.box(x,X,y,Y,z,Z,t,col,True)
    if kind=='block':
        # Pitted parapet with a recessed belt, drain gaps and cast cap.
        box(-X+.03,X-.03,-.29,.29,-.47,.76,1,3)
        if not solid:
            box(-X+.01,X-.01,-.34,.34,.76,.84,1,0)
            if not a.lite:
                for x in (-1.75,1.75):box(x-.11,x+.11,.29,.315,.48,.58,6)
    elif kind in ('post','snow'):
        box(-.075,.075,-.071,.071,-.34,1.02,6)
        box(-.079,.079,-.074,.074,.66,.96,13)
        for s,col in ((-1,6),(1,16)):
            box(s*.078-.012,s*.078+.012,-.05,.05,.74,.88,col)
        if kind=='snow':
            for i in range(5):box(-.032,.032,-.032,.032,1.02+.32*i,1.34+.32*i,16 if i%2==0 else 6)
    elif kind in ('portal','shed_portal'):
        # Outside the native bore. The existing tunnel supplies the drivable lining.
        for side in (-1,1):
            x=side*(X+.67)
            box(x-.63,x+.63,-.44,.56,-1,H+.97,0,4)
            box(x-.54,x+.54,.56,.67,0,1.25,0,1)
            for y in (1.34,H-.42):box(x-.65,x+.65,-.47,.72,y,y+.16,1,0)
        box(-X-1.34,X+1.34,-.46,.64,H+.09,H+1.14,1,0)
        box(-X-1.54,X+1.54,-.58,.77,H+1.14,H+1.32,2)
        if kind=='shed_portal':
            a.panel(-1.72,1.72,.656,H+.17,H+1.05,75)
            for side in (-1,1):
                for m in range(3):
                    x=side*(2.5+m*.64)
                    box(x-.14,x+.14,.64,.84,H+.16,H+1.08,6)
        else:a.panel(-.46,.46,.659,H+.16,H+1.07,11)
    elif kind in ('pass','herd'):
        if kind=='pass':
            for x in (-1.29,1.29):box(x-.055,x+.055,-.09,.035,-.54,2.56,5)
            box(-X,X,.04,.125,1.68,2.65,5)
            a.panel(-X,X,.132,1.68,2.65,12+k)
        else:
            box(-.047,.047,-.046,.047,-.47,2.47,5)
            for sign,y,t in ((1,.065,10),(-1,.025,7)):
                # Crop the rectangular texture to the triangular face.
                a.q([a.pt(-sign*X,y,1.69),a.pt(sign*X,y,1.69),
                     a.pt(sign*.016,y,2.73),a.pt(-sign*.016,y,2.73)],t,0 if sign==1 else 5)
    elif kind=='memorial':
        box(-X,X,-.62,.62,-.41,.21,1,0)
        box(-.54,.54,-.42,.42,.21,.57,0,4)
        box(-.35,.35,-.18,.18,.57,2.17,13)
        if solid:return
        box(-.38,.38,-.2,.2,2.17,2.26,1)
        a.panel(-.29,.29,.19,1.42,2.01,11)
        for i in range(3):box(-.19,.19,.18,.20,1.2-i*.104,1.23-i*.104,4)
        for x in (-.32,.22):box(x,x+.11,.28,.38,.57,.67,8)
    elif kind=='fuel':
        stripe=(8,10,17)[k%3]
        box(-X,X,-3.45,3.45,4.7,5.43,6)
        for x in (-2.8,2.8):
            box(x-.69,x+.69,-2.14,2.14,-.47,.19,1,0)
            box(x-.22,x+.22,-.3,.3,.18,4.71,6)
            for y in (-1.28,1.28):
                box(x-.42,x+.42,y-.33,y+.33,.19,1.89,stripe)
                if not solid:
                    box(x-.44,x+.44,y-.35,y+.35,1.,1.76,6)
                    box(x-.45,x+.45,y-.36,y+.36,1.26,1.6,13)
        if solid:return
        box(-X-.03,X+.03,-3.49,3.49,4.86,5.34,stripe)
        box(-1.73,1.73,3.46,3.52,4.77,5.65,5)
        a.panel(-1.7,1.7,3.535,4.79,5.64,73)
    elif kind=='cafe':
        box(-X,X,-3,2.79,-.65,3.06,4 if k%2 else 6,5)
        if solid:return
        box(-X-.04,X+.04,-3.03,2.82,-.41,.43,1,4)
        roof=(8,17,19)[k%3]
        for s in (-1,1):
            x=(X+.24)*s
            a.q([a.pt(-x,3.32*s,3),a.pt(x,3.32*s,3),a.pt(x,0,4.62),a.pt(-x,0,4.62)],7,roof)
            a.q([a.pt(x,3.32*s,3),a.pt(-x,3.32*s,3),a.pt(-x,0,4.62),a.pt(x,0,4.62)],7,2)
            a.q([a.pt(x,-3*s,3),a.pt(x,3*s,3),a.pt(x,.03*s,4.62),a.pt(x,-.03*s,4.62)],6,3)
            box(-X-.26,X+.26,3.3*s-.055,3.3*s+.055,2.9,3.06,roof)
            for x in (-3.21,-1.57,1.57,3.21):
                y=2.82 if s>0 else -3.04
                box(x-.68,x+.68,y-.03,y+.03,.88,2.32,6)
                box(x-.59,x+.59,y-.042,y+.042,.96,2.23,19)
                if not a.lite:box(x-.032,x+.032,y-.061,y+.061,.96,2.23,6)
        box(-.64,.64,2.79,2.88,0,2.3,3)
        box(-.47,.47,2.88,2.91,.93,2.09,5)
        box(-1.01,1.01,2.86,3.3,-.15,.14,1)
        box(-1.64,1.64,3.23,3.36,2.43,3.27,3)
        a.panel(-1.6,1.6,3.37,2.45,3.25,72 if k%2 else 74)
        box(2.6,3.1,-1.42,-.94,3.,4.96,1,4)

def mesh(b,jobs,origin,lite=False,solid=False):
    return kzhighart.mesh(b,jobs,origin,lite,solid,draw,MAT,shared.COLORS,UV)
