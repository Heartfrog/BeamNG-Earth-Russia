"""Tajik road wear and shallow, metre-grid terrain details. All lengths are in metres."""
import numpy as np
import furniture as ft
import regionalpavement as pv
import tajikistan as tj

def select(frame,pts,sp,source,key,quality,roll):
    if not key or sp.kind!='paved' or key in pv.CONCRETE or key in pv.STONE.values():return key
    from tjhighways import data
    mapped,toll=data()['ways'].get(str(source),('',False))
    quality=quality or mapped
    la,lo,_=frame.enu_to_geodetic(*((pts[0,:2]+pts[-1,:2])*.5),0.)
    zone=tj.zone(float(la),float(lo))
    if not zone:return key
    central=((la-38.573)*111100)**2+((lo-68.779)*86800)**2<5100**2
    poor='poor2' if ft._h01(source,'repairs')<.5 else 'poor'
    if quality in pv.ROUGH:return poor
    if central or quality=='excellent':return 'new'
    if quality=='good':return 'new' if toll or sp.cls in pv.MAJOR else 'standard'
    if sp.cls=='motorway':return 'new'
    if quality=='intermediate':return 'weathered' if sp.cls=='secondary' else 'repaired'
    mountain=zone in tj.PAMIR
    if toll:return 'new' if roll>.17 else 'repaired'
    if sp.cls in pv.MAJOR:
        if mountain and not sp.urban:return poor if roll<.61 else 'repaired'
        return 'new' if roll>.18 else 'repaired'
    if sp.cls in ('secondary','tertiary'):
        if mountain and not sp.urban and roll<.43:return poor
        return 'weathered' if roll>.19 else 'repaired'
    if sp.cls in pv.LOCAL and not sp.urban:
        return poor if roll<(.54 if mountain else .34) else 'repaired' if roll<.75 else 'weathered'
    return key

def junctions(network):
    # Only a two-arm, nearly straight surface change gets a settled approach.
    ends={}
    for fid,sp,line,_ in network:
        for i,k in ((0,1),(-1,-2)):
            p=line[i,:2];d=line[k,:2]-p
            ends.setdefault(tuple(np.rint(p*2)),[]).append((fid,sp.kind,i,d/max(.001,np.linalg.norm(d))))
    for pair in ends.values():
        if len(pair)!=2:continue
        (a,k,i,u),(b,t,j,v)=pair
        if u@v>-.90 or a==b:continue
        if k=='paved' and t in ('gravel','dirt'):yield b,j
        if t=='paved' and k in ('gravel','dirt'):yield a,i

def profile(s,v,half,length,step,key,phase,joins):
    loose=key in ('gravel','earth')
    edge=half-np.abs(v)
    fraction=np.clip(edge/.66,0.,1.)
    ends=np.clip((np.minimum(s,length-s)-5.)/5.,0.,1.)
    if loose:
        # Three or more samples per ripple even on the lighter two-metre grid.
        period=max(3.65,3.45*step)
        waves=np.sin(2*np.pi*s/period+phase+.24*np.sin(s*.13))
        intensity=.5+.5*np.sin(s*.053+phase)
        corrugation=.026*waves*intensity
        # Two wheel paths per lane, or one shared pair on narrow tracks.
        offset=np.abs(v) if half<2.65 else np.abs(np.abs(v)-half*.5)
        rut=-.029*np.exp(-((offset-.77)/.52)**2)*(.72+.28*np.sin(s*.07+phase))
        stones=.024*np.maximum(0,np.cos(.93*s+v*1.5+phase))**4*np.clip(1.55-edge,0,1)
        rough=corrugation+rut+stones
        for j in joins:
            run=(s if j==0 else length-s)+.2*v
            rough+=.025*np.exp(-((run-6.6)/1.65)**2)-.033*np.exp(-((run-9.4)/1.85)**2)
    else:
        rough=-.042*np.exp(-((edge-.68)/.6)**2)*(.5+.5*np.sin(s*.22+phase))**2
        # An intermittent settled repair with a shallow ridge at the uphill seam.
        t=(s+phase*24)%149
        wash=.018*np.exp(-((t-9)/1.8)**2)-.032*np.exp(-((t-13)/3.3)**2)
        rough+=wash*np.clip((np.sign(np.cos(phase))*v+1.2)/2.2,0,1)
        if key.startswith('poor'):rough+=.018*np.sin(s*.88+phase)*np.sin(s*.19)
    return np.clip(rough*ends*fraction,-.059,.038)

def apply(grid,x,y,step,network,tile):
    import roadrelief as rr,roads
    from collections import defaultdict
    tr=roads._TileRoads(network)
    joins=defaultdict(list)
    for fid,j in junctions(network):joins[fid].append(j)
    size=grid.shape[-1]
    for fid,sp,line,_ in network:
        if (sp.link or sp.cls in ('motorway','taxiway','runway','raceway') or sp.kind not in ('dirt','gravel','paved')
            or not 2.75<=sp.width<=12.5 or (sp.kmh or 0)>90):continue
        key=tile.material(fid,sp,line)
        sand=tile.cc=='TM' and key=='sand'
        edge=tile.cc=='TM' and key=='weathered' and not sp.urban
        if key not in ('poor','poor2','repaired','gravel','earth') and not sand and not edge:continue
        if sp.urban and key=='repaired':continue
        arc=ft._arclen(line)
        if arc[-1]<16:continue
        half=sp.width*.5
        # Project only lattice samples near a centreline. Select the nearest segment at bends.
        pts=[]
        for k,(a,b) in enumerate(zip(line[:-1,:2],line[1:,:2])):
            length=arc[k+1]-arc[k]
            if length<.01:continue
            lo=np.maximum(0,np.ceil((np.minimum(a,b)-half-[x,y])/step).astype(int))
            hi=np.minimum(size-1,np.floor((np.maximum(a,b)+half-[x,y])/step).astype(int))
            if np.any(lo>hi):continue
            j,i=np.mgrid[lo[1]:hi[1]+1,lo[0]:hi[0]+1].reshape(2,-1)
            u=(b-a)/length
            dx,dy=x+step*i-a[0],y+step*j-a[1]
            t=dx*u[0]+dy*u[1]
            v=dy*u[0]-dx*u[1]
            at=np.clip(t,0,length)
            d2=v*v+(t-at)**2
            ok=(d2<half*half)&(np.abs(t-at)<1.25)
            if ok.any():pts.append(np.column_stack((j[ok]*size+i[ok],d2[ok],arc[k]+at[ok],v[ok])))
        if not pts:continue
        flat,d,s,v=np.vstack(pts).T
        ix=np.lexsort((d,flat))
        ix=ix[np.r_[True,np.diff(flat[ix])!=0]]
        j,i=np.divmod(flat[ix].astype(int),size)
        xy=np.column_stack((x+i*step,y+j*step)).astype(float)
        cuts=roads._RoadCuts(tr,tr.fids!=fid,tr.half+1.5)
        good=~cuts.inside(xy)
        if not good.any():continue
        phase=ft._h01(fid,'tj-road')*2*np.pi
        dz=profile(s[ix][good],v[ix][good],half,arc[-1],step,'earth' if sand else key,phase,joins[fid])
        if edge and sp.cls in ('primary','trunk'):
            # Allow shoulder settlement but keep the through lanes smooth.
            dist=half-np.abs(v[ix][good])
            dz=np.minimum(0.,dz)*np.clip((1.22-dist)/.49,0.,1.)*.7
        if sand:
            import tmpavement
            dz=np.clip(dz+tmpavement.drift_height(tile.frame,xy[good],s[ix][good],v[ix][good],half,arc[-1]),-.059,.083)
        dz=rr._remaining_damage(tile.frame,sp,xy[good],dz)
        for op,layer in [(np.maximum,0),(np.minimum,1)]:
            op.at(grid[layer],(j[good],i[good]),dz)
