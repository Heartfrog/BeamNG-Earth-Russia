"""Uzbek highway kit. Shared concrete meshes, local signs and freight stop details."""
import numpy as np
import kghighart as kg,kzhighart as kz,geroadart as shared
MAT='bne_uz_highways'
SIZE=dict(kg.SIZE,lorry=kz.SIZE['lorry'],parking=(1.38,.24,3.65))
LIGHT=kg.LIGHT|{'parking'}
UV=kg.UV
COLORS=shared.COLORS+kz.COLORS

def draw(a,j,solid):
    if j.kind=='lorry':
        start=len(a.faces)
        kz.build(a,j,solid)
        a.faces[start:]=[(p,7 if t==1 else t,len(shared.COLORS)+i) for p,t,i in a.faces[start:]]
    elif j.kind=='parking':
        if solid:return
        a.wall(j.c,j.u)
        def box(x,X,z,Z,c,y=.12):a.box(x,X,y-.022,y,z,Z,7,c,True)
        box(-.055,.055,-.47,2.26,5,0)
        box(-.69,.69,1.77,3.55,0,.06)
        box(-.646,.646,1.81,3.51,15,.095)
        box(-.32,-.14,2.43,3.34,0)
        box(-.14,.29,3.17,3.34,0)
        box(.18,.33,2.85,3.19,0)
        box(-.14,.28,2.75,2.91,0)
        box(-.47,.12,2.07,2.32,0)
        box(.165,.45,2.07,2.25,0)
        for x in (-.32,.3):box(x-.06,x+.06,1.96,2.07,0)
    else:
        kg.draw(a,j,solid)
        if not solid and j.kind=='portal':
            h=j.height
            for side in (-1,1):
                x=side*(j.width/2+.67)
                for i in range(4):
                    a.box(x-.55,x+.55,.68,.71,.13+i*.28,.41+i*.28,7,6 if i%2 else 13,True)

def mesh(b,jobs,origin,lite=False,solid=False):
    return kz.mesh(b,jobs,origin,lite,solid,draw,MAT,COLORS,UV)
