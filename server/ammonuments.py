"""Mapped monuments on clear ground, never on top of a road or building."""
import numpy as np
import amculture as art,fast,furniture,roads,russian

def plan(frame,box,lines,obstacles,rings,props,park,ground,bands):
    rows,xy=art.records('amstones')
    x,y,X,Y=box
    lat,lon,_=frame.enu_to_geodetic((x+X)/2,(y+Y)/2,0.)
    ids=np.flatnonzero((abs(xy[:,0]-lat)<(Y-y+5)/100000)&(abs(xy[:,1]-lon)<(X-x+5)/79000))
    if not len(ids):return []
    road=fast.Others([(fid,sp.width/2,p) for fid,sp,p,_ in lines])
    blocked=fast.Others([(j,float(r.get('w') or 4)/2,r['n']) for j,r in enumerate(obstacles) if 'n' in r])
    bounds=np.asarray([(p[:,:2].min(0),p[:,:2].max(0)) for p in rings if len(p)]).reshape(-1,2,2)
    objects=np.array([r[1:3] for r in props if len(r)>=3 and isinstance(r[1],(int,float,np.number))]+[r[:2] for r in park or ()],float).reshape(-1,2)
    jobs=[]
    for idx in ids:
        y,x,kind,node=rows[idx]
        c=np.array(frame.geodetic_to_enu(y,x,0.)[:2])
        if not furniture._owns(box,*c) or russian.borders().at(y,x)!='AM':continue
        if not road.clear(c,None,2.15) or not blocked.clear(c,None,2.1):continue
        if np.any(((c>bounds[:,0]-1.6)&(c<bounds[:,1]+1.6)).all(1)):continue
        if np.any(((objects-c)**2).sum(1)<3.2**2):continue
        if bands is not None and bands.points(c[None,:],1.6)[0]:continue
        if any(np.linalg.norm(c-q)<2.4 for q,*_ in jobs):continue
        z=np.asarray(ground(c+np.array([[0,0],[.8,0],[-.8,0],[0,.8],[0,-.8]])))
        if not np.isfinite(z).all() or np.ptp(z)>.38:continue
        jobs.append((c,kind,int(node[1:]),float(z[0])))
        if len(jobs)==24:break
    return jobs

def attach(bld,jobs,box):
    import buildings as b
    if not jobs:return bld
    pieces,boxes,collision=bld or ([],[],None)
    if len(pieces)>=roads.BLD_PARTS_MAX:return bld
    def mesh(lite,solid):
        m=b.Mesh()
        for c,kind,k,z in jobs:
            a=art.Kit(lite)
            art.stone(a,c-box_origin,np.array([1.,0.]),z,k,kind,solid)
            a.export(m,b.MATERIALS,art.palette(k),(b.MATERIALS.index(b.PANEL),(128,128,128,255)) if solid else None)
        p,u,t,i,col=m.arrays()
        return p,u,t,i,b.MATERIALS,col
    box_origin=np.asarray(box[:2])
    close=mesh(False,False);far=mesh(True,False);extra=mesh(True,True)
    guards=[[*(c-1),z-.6,*(c+1),z+(8 if kind=='obelisk' else 4)] for c,kind,k,z in jobs]
    return [*pieces,close+(far,)],[*boxes,*guards],b._concat([collision,extra]) if collision is not None else extra
