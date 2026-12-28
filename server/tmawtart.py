"""White, emerald and gold motorway equipment. Keep the space below the gantry open."""
import numpy as np
import karart
MAT=karart.MAT
SIZE={'toll':(34.,8.,8.5),'station':(19.,13.,6.5),'rest':(18.,11.,4.8),'garden':(21.,5.,6.)}
LIGHT={'garden','toll'}  # no solid bounding box across the carriageway

def draw(a,j):
    a.wall(j.c,j.u)
    b=a.block
    if j.kind=='toll':
        w=j.width
        for s in (-1,1):
            x=w*.5*s
            b(x,0,2.46,5.46,-3.05,.34,11)
            b(x,0,1.97,4.1,.34,3.36,0,11)
            b(x,0,2.1,4.22,3.26,3.49,13)
            b(x,0,1.04,2.2,3.49,6.6,0)
            b(x,0,1.9,3.65,6.15,6.71,14)
        b(0,0,w+3.9,7.8,6.52,7.41,0)
        b(0,0,w+4.13,7.97,7.41,7.58,14)
        b(0,0,w+4.17,8,7.58,7.84,13)
        for s in (-1,1):
            b(0,s*3.92,10.6,.18,6.63,8.31,13)
            a.panel(-5.17*s,5.17*s,s*4.03,6.7,8.21,13)
            for x in np.linspace(-w*.36,w*.36,6):
                b(x,s*3.4,.94,.47,6.02,6.55,8)
                b(x,s*3.65,.62,.07,6.13,6.42,13)
    elif j.kind=='station':
        b(0,-5,17,3,-1.4,3.81,1,11)
        b(0,-5,17.3,3.2,3.81,4.08,13)
        for x in (-6,0,6):
            b(x,1,2.83,3,-1.5,.21,7)
            b(x,1,.58,.8,.2,5.31,0)
            for s in (-1,1):
                X=x+s*.91
                b(X,1,.76,.97,.2,2.1,13)
                b(X,1,.84,1.03,1.41,2.01,0)
                b(X,1.54,.54,.046,1.49,1.89,8)
        b(0,1.31,18.75,9.81,5.09,5.44,0)
        b(0,1.31,18.87,9.94,5.44,6.33,13)
        b(0,1.31,18.91,10,6.33,6.47,14)
        a.panel(-2.8,2.8,6.30,5.47,6.3,0)
    elif j.kind=='rest':
        b(0,-1,17.8,7.4,-1.21,3.54,0,11)
        for x in (-8,-4,0,4,8):
            b(x,3.71,.32,.32,-1.22,3.76,0)
            b(x,3.71,.43,.43,3.31,3.71,14)
        b(0,0,18,9,3.54,4.46,13)
        b(0,0,18.09,9.09,4.46,4.65,14)
        a.panel(-3.6,3.6,4.53,3.58,4.42,14)
        for x in (-6,6):
            b(x,4.42,2.9,1.07,-1.2,.47,1)
            a.lump(x,4.4,.45,2.95,1.1,.73,9)
    elif j.kind=='garden':
        for x in (-8,-4,0,4,8):
            b(x,0,.28,.28,-1.23,2.16,4)
            a.turn(x,0,[(1.36,1.29,13),(2.39,1.46,13),(3.9,.79,9),(5.84,.07,9)],10)
            for y in (-1.58,1.58):
                a.lump(x,y,-.52,4.33,1.16,1.44,9)
                if not a.lite:a.lump(x+1,y,-.22,1.94,1.,.85,12 if x%8 else 14)

def mesh(b,jobs,origin,lite=False,solid=False):
    return karart.mesh(b,jobs,origin,lite,solid,draw,{'garden'})
