"""Russian sign faces and conservative placement on the current road tile."""
import logging
import numpy as np
import roadsigns as rs,signroads,roads,exitsigns
MAT='bne_ru_traffic'
FACES={
 'warn.roundabout':'1.7','warn.signals':'1.8','warn.curve_right':'1.11.1','warn.curve_left':'1.11.2',
 'warn.double_right':'1.12.1','warn.double_left':'1.12.2','prio.give_way':'2.4','prio.stop':'2.5',
 'reg.no_entry':'3.1','mand.roundabout':'4.3','mand.bicycle':'4.4.1','info.oneway':'5.5',
 'info.crossing_right':'5.19.1','info.crossing_left':'5.19.2'}
BY_FACES={**FACES,'info.crossing_right':'5.16.1','info.crossing_left':'5.16.3','mand.bicycle':'4.5.1'}
UA_FACES=dict(zip(FACES,'1.19 1.24 1.1 1.2 1.3.1 1.3.2 2.1 2.2 3.21 4.10 4.14 5.5 5.38.1 5.38.2'.split()))
GE_FACES={**FACES,'mand.bicycle':'4.5','info.crossing_right':'5.16.1','info.crossing_left':'5.16.2',
          'warn.narrow_both':'1.18.1','info.dead_end':'5.19.1'}
SYSTEM=dict(atlas='vienna_w',lateral=[.85,1.45],mount=[2.2,1.8],gap_m=[30,60],max_on_pole=2,
            only=list(FACES),order=['priority','mandatory','prohibition','information','warning'],
            params=dict(warn_m=160,curve_turn_deg=65,curve_min_rank=3,double_gap_m=90))
# AZ 1.7 through 5.19.1 use the same cell order and sign numbers.
AZ_FACES=dict(GE_FACES)
KZ_FACES={**GE_FACES,'mand.bicycle':'4.5','info.oneway':'5.5'}
# Kyrgyz rules 1.7–5.19.1 use the same pictograms. The near right crossing is 5.16.2.
KG_FACES={**GE_FACES,'info.crossing_right':'5.16.2','info.crossing_left':'5.16.1'}
GE_SYSTEM=dict(SYSTEM,only=list(GE_FACES))
MD_FACES=dict(zip(GE_FACES,'1.8 1.9 1.12.1 1.12.2 1.13.1 1.13.2 2.1 2.2 3.1 4.3 4.4.1 5.34 5.50.1 5.50.2 1.18.1 5.53.1'.split()))
MD_SYSTEM=dict(GE_SYSTEM,only=list(MD_FACES),gap_m=[35,65])
RULES=rs.tables()[1]['rules']
LOG=logging.getLogger('earthd.rusigns')
def mesh(signs,ground,road,origin,faces=FACES):
    table=rs.table(signs,ground,road,SYSTEM)
    # Compact atlas indices are independent of the stock sign sheet.
    for t,row in zip(table,signs):t[6]=list(faces).index(RULES[int(row[4])])
    model=render(table,origin)
    # On a verified two-way marked crossing the left sign for the opposite
    # approach sits behind the right sign. Keep the existing common pole.
    crossed=[i for i,r in enumerate(signs) if RULES[int(r[4])]=='info.crossing_right']
    back=[]
    for i in crossed:
        r=signs[i]
        if any(r[2:4]@signs[j,2:4]<-.9 and np.linalg.norm(r[6:8]-signs[j,6:8])<10 for j in crossed):
            other=table[i].copy()
            other[0:2]+=.092*other[4:6]
            other[4:6]*=-1
            other[6]=list(FACES).index('info.crossing_left')
            back.append(other)
    if not back:return model
    p,u,t,m,n,c=model
    P,U,T,M,_,C=render(back,origin)
    keep=T[M==0]
    ids,indices=np.unique(keep.ravel(),return_inverse=True)
    return (np.vstack([p,P[ids]]),np.vstack([u,U[ids]]),np.vstack([t,indices.reshape(-1,3)+len(p)]),
            np.r_[m,np.zeros(len(keep),dtype=m.dtype)],n,np.vstack([c,C[ids]]))
def render(table,origin):
    p,t,uv,mi=rs.fast._ef.road_sign_mesh(np.ascontiguousarray(table,float),4,4,[float(origin[0]),float(origin[1]),0.])
    colors=np.full((len(p),4),255,np.uint8)
    colors[t[mi==1].ravel(),:3]=[153,161,165]
    uv[t[mi==1].ravel()]=[.125,.875]
    return p,uv,t,mi,(MAT,'bne_works'),colors

def select(rows,box,decks,props,rings,system=SYSTEM):
    out=[];replace=set()
    priority={'prio.give_way':'giveway','prio.stop':'stop'}
    for row in sorted(rs.supported(rows,system),key=lambda r:(RULES[int(r[4])] not in priority,RULES[int(r[4])].startswith('warn.'),r[9],r[10])):
        name=RULES[int(row[4])];p=row[:2];d=row[2:4]
        if not np.isfinite(row).all() or not roads.box_owns(box,*p) or exitsigns._on_deck(p,[dict(obj,deck=True) for obj in decks],1.5):continue
        if name.startswith('warn.') and row[8] and np.linalg.norm(p-row[6:8])>105:continue
        if any(np.linalg.norm(q[:2]-p)<(45 if name.startswith('warn.') else 24) and q[4]==row[4] and q[2:4]@d>.8 for q in out):continue
        if any(np.linalg.norm(q[:2]-p)<2.2 and q[9]!=row[9] for q in out):continue
        if any(np.all(p>=ring.min(0)-.18) and np.all(p<=ring.max(0)+.18) and in_ring(p,ring) for ring in rings if len(ring)>2):continue
        blocked=False;matched=[]
        for j,a in enumerate(props):
            if len(a)<5:continue
            dist=(a[1]-p[0])**2+(a[2]-p[1])**2
            if dist>144:continue
            if a[0] in ('stop','giveway') and name in priority:
                yaw=np.radians(a[4])
                if d@np.array([-np.sin(yaw),np.cos(yaw)])>.8:
                    matched.append(j);continue
            if dist<1.1**2:blocked=True;break
        if blocked:continue
        replace.update(matched);out.append(row)
    return np.asarray(out,float).reshape(-1,11),replace

def in_ring(p,r):
    x,y=r.T;u,v=np.roll(r,1,axis=0).T
    m=(y>p[1])!=(v>p[1])
    return np.count_nonzero(x[m]+(p[1]-y[m])*(u[m]-x[m])/(v[m]-y[m])>p[0])%2

def tile(md,frame,box,ground,urban,widths,decks,props,rings,am=False,az=False,kz=False,kg=False,moldovan=False):
    ctx=signroads.Context(lambda key:md.cell(key,layers=('roads',),kind='prefetch').layers.get('roads'),urban,widths)
    import russian
    cc=russian.tile_country(frame,box)
    faces=MD_FACES if moldovan else KG_FACES if kg else KZ_FACES if kz else AZ_FACES if az else GE_FACES if am else {'GE':GE_FACES,'UA':UA_FACES,'BY':BY_FACES}.get(cc,FACES)
    system=MD_SYSTEM if moldovan else GE_SYSTEM if kg or kz or az or am or cc=='GE' else SYSTEM
    raw=rs.place(md,frame,box,ctx,False,False,system)
    signs,replace=select(raw,box,decks,props,rings,system)
    if not len(signs):return None
    xy=np.vstack([signs[:,:2],signs[:,6:8]])
    la,ln,_=frame.enu_to_geodetic(xy[:,0],xy[:,1],0.)
    z=np.asarray(frame.geodetic_to_enu(la,ln,np.asarray(ground(la,ln),float))[2])
    if not np.isfinite(z).all():return None
    n=len(signs)
    result=mesh(signs,z[:n],z[n:],box,faces)
    if moldovan:result=(*result[:4],('bne_md_traffic','bne_works'),result[5])
    elif kg or kz:result=(*result[:4],('bne_kz_traffic','bne_works'),result[5])
    elif az:result=(*result[:4],('bne_az_traffic','bne_works'),result[5])
    elif am:result=(*result[:4],('bne_ge_traffic','bne_works'),result[5])
    if replace:props[:]=[a for j,a in enumerate(props) if j not in replace]
    LOG.info('Regional road signs %s near %.5f,%.5f',','.join(faces[RULES[int(r[4])]] for r in signs),la[0],ln[0])
    return result,signs[:,:2]
