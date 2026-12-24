"""Russian planting strips and pedestrian rails on the native raised pavement."""
import math
import numpy as np
from rudetail import roll

LAWN=8
METAL="bne_ru_steel"
SURFACES=("bne_ru_meadow","bne_ru_parched","bne_ru_grit","bne_ru_fractured","bne_shadegrass","bne_thingrass")

def style(w,frame):
    if frame is None:return (0,0,0)
    from russian import HUBS
    x,y=w["pts"][len(w["pts"])//2][:2]
    lat,lon,_=frame.enu_to_geodetic(float(x),float(y),0.)
    scale=math.cos(math.radians(lat))
    central=any(math.hypot(lat-a,(lon-b)*scale)*111<r*.31 for a,b,r in HUBS)
    key=(w["fid"],w["side"])
    grass=roll(key,"turf")
    surface=roll(key,"paving")
    fence=roll(key,"steel")
    # Slots 3 and 4 remain reserved for gravel and damaged pavement.
    limits=(56,72,76,97,100) if central else (28,53,69,83,100)
    turf=next(mat for mat,limit in zip((0,1,2,5,6),limits) if grass<limit)
    return (turf,
            3 if surface<(1 if central else 15) else 4 if surface<(6 if central else 42) else 0,
            0 if fence<44 else 1 if fence<72 else 2)

def choice(walk,width):
    if (walk.get("district_keep") or not walk.get("ru_kerb") or walk.get("fid") is None or width<2.1
        or any(walk.get(k) for k in ("mapped","detached","median","mat","front_widths"))
        or walk.get("height",walk.get("h",.15))<.09):
        return None
    key=(walk["fid"],walk["side"])
    lawn,rail,_=walk.get("district_rates",(90,50,52))
    if not lawn:return False  # fully paved, still eligible for widening
    if roll(key,"verge")>=lawn:return None
    return roll(key,"rails")<rail

def prepare(walks,drives,props,frame=None,district=None):
    import roads,sidewalks
    # Store distances along the kerb so geotile frame changes preserve openings.
    lines=[(np.asarray(d["n"])[:,:2],float(d["w"])/2) for d in drives
           if d.get("w") and len(d.get("n",()))>=2]
    stops=[row[1:3] for row in props if str(row[0]).startswith("busshelter")]
    for w in walks or ():
        w["ru_kerb"]=True
        if "pts" not in w or "side" not in w or len(w["pts"])<2:continue
        width=w.get("w",roads.SIDEWALK["w"])
        if district and (w.get('mapped') or w.get('surface') or w.get('detached')
                         or w.get('median') or w.get('mat') or w.get('front_widths')
                         or w.get('town_mat',1)!=1 or w.get('brick')):
            w['district_keep']=True
            continue
        curb,n=sidewalks.run_geometry(w["pts"],w["side"],width,w.get("end_n"))
        arc=None
        if district and w.get('fid') is not None and width>=2.1:
            try:
                arc=district.classify(w,curb,n,width)
            except Exception:
                import logging
                logging.getLogger(__name__).exception('Street context skipped')
        if choice(w,width) is None:continue
        w["ru_style"]=style(w,frame)
        if w.get('district') in ('historic','frontage'):w['ru_style']=(-1,0,0)
        elif w.get('district')=='avenue':w['ru_style']=(0,0,0)
        cuts=[*w.get("drives",()),*w.get('path_cuts',())]
        if lines:cuts.extend(roads.walk_drives(w["pts"],lines,curb))
        if stops:
            a=curb[:-1,:2]
            d=np.diff(curb[:,:2],axis=0)
            lengths=np.linalg.norm(d,axis=1)
            starts=np.r_[0.,np.cumsum(lengths)]
            for p in stops:
                t=np.clip(((p-a)*d).sum(1)/np.maximum(lengths**2,1e-8),0,1)
                dist=np.linalg.norm(a+d*t[:,None]-p,axis=1)
                j=int(dist.argmin())
                if dist[j]<6:
                    s=starts[j]+t[j]*lengths[j]
                    cuts.append((float(s)-4,float(s)+4))
        w["ru_cuts"]=cuts
        if arc is not None:district.furnish(w,curb,n,width,arc)

def split_access(piece,cuts,profile=None):
    """Add stations on long spans so one driveway does not pave the entire block."""
    if not cuts and profile is None:return piece
    curb,out=piece[1:3]
    s=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(curb[:,:2],axis=0),axis=1))]
    if np.min(np.diff(s))<1e-5:return piece
    add=[x for a,b in cuts for x in (a-1.,b+1.) if 0<x<s[-1] and np.min(abs(s-x))>.1]
    if profile is not None:add.extend(x for x in profile[0] if np.min(abs(s-x))>.1)
    if not add:return piece
    stations=np.unique(np.r_[s,add])
    def sample(col):return np.interp(stations,s,col)
    result=list(piece)
    result[1]=np.column_stack([sample(v) for v in curb.T])
    result[2]=np.column_stack([sample(v) for v in out.T])
    if len(result)>13 and result[13]:
        data=dict(result[13])
        if data.get('marks') or data.get('front_widths'):return piece
        for key in ('hv','drop','roll'):
            if np.ndim(data.get(key))==1 and len(data[key])==len(s):
                data[key]=sample(data[key])
        result[13]=data
    return tuple(result)

def decorate(mesh,piece,origin,settings,base):
    """Reassign the inner slab triangles, retaining the exact road grade and crossfall."""
    rail,cuts,(grass,paving,fence)=settings
    if grass<0:return mesh,None
    p,t,uv,m=mesh
    curb=piece[1]-origin
    out=piece[2]
    d=np.diff(curb[:,:2],axis=0)
    length=np.linalg.norm(d,axis=1)
    s=np.r_[0.,np.cumsum(length)]
    if s[-1]<5 or np.min(length)<1e-5:return mesh,None
    # Select only the native strip between the kerb top and tactile pad edge.
    import fast
    near=fast._ef.points_near_segments(np.ascontiguousarray(p[:,:2]),np.ascontiguousarray(curb[:-1,:2]),
          np.ascontiguousarray(curb[1:,:2]),np.full(len(d),1.08))
    ids=np.flatnonzero(((m==1)|(m==3)| (m==5)|(m>=12)) & np.asarray(near,bool)[t].all(1))
    if not len(ids):return mesh,None
    strip=ids
    gaps=[(a-.85,b+.85) for a,b in [*piece[4],*cuts]]
    if gaps:
        # Leave both triangles of a bay paved if it straddles an opening.
        xy=p[t[ids],:2].reshape(-1,2)
        along=[]
        for start in range(0,len(xy),128):
            r=xy[start:start+128,None,:]-curb[None,:-1,:2]
            f=np.clip((r*d).sum(2)/length**2,0,1)
            ix=((r-f[:,:,None]*d)**2).sum(2).argmin(1)
            along.extend(s[ix]+length[ix]*f[np.arange(len(ix)),ix])
        stations=np.array(along).reshape(-1,3)
        low,high=stations.min(1),stations.max(1)
        keep=np.ones(len(ids),bool)
        for a,b in gaps:
            keep &= (high<=a)|(low>=b)
        ids=ids[keep]
    if not len(ids):return mesh,None
    # Duplicate only seam vertices for independent planar grass UVs.
    vertices,indices=np.unique(t[ids].ravel(),return_inverse=True)
    t=t.copy();m=m.copy()
    t[ids]=len(p)+indices.reshape(-1,3)
    m[ids]=base+grass-1 if grass else LAWN
    if paving:
        # Preserve kerbs, driveway openings and tactile pads.
        top=np.flatnonzero((m==1)|(m==3)|(m==5)|((m>=12)&(m<base)))
        top=np.setdiff1d(top,strip)
        m[top]=base+paving-1
        uv=uv.copy()
        slab=np.unique(t[top])
        uv[slab]=(p[slab,:2]+origin[:2])/3
    result=(np.vstack((p,p[vertices])),t,np.vstack((uv,(p[vertices,:2]+origin[:2])/3)),m)
    if not rail:return result,None
    path=curb.copy()
    path[:,:2]+=out*.34
    hv=piece[13].get("hv") if len(piece)>13 and piece[13] else None
    path[:,2]+=piece[6] if hv is None or np.size(hv)!=len(path) else hv
    return result,(path,s,gaps,fence)

def rail_mesh(paths,material,limit):
    # Uprights every 2.5 m, two horizontal steel rails and square joint plates.
    vertices=[];faces=[];solid=[];sf=[]
    def beam(a,b,w,h,collision=False):
        v,f=(solid,sf) if collision else (vertices,faces)
        x,y=(b-a)[:2]
        normal=np.array([-y,x,0.])*(w*.5/math.hypot(x,y))
        up=np.array([0.,0.,h*.5])
        i=len(v)
        for pt in (a,b):v.extend((pt-normal-up,pt+normal-up,pt+normal+up,pt-normal+up))
        for j,k,l,r in ((0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)):
            f.extend(((i+j,i+k,i+l),(i+j,i+l,i+r)))
    z=np.array([0.,0.,1.])
    def plate(center,tangent):
        # Low-poly round covers at the welded joints, facing the carriageway.
        normal=np.cross(tangent,z)
        i=len(vertices)
        for side in (-.041,.041):
            for j in range(8):
                theta=j*math.pi/4
                vertices.append(center+side*normal+.067*(math.cos(theta)*tangent+math.sin(theta)*z))
        for j in range(8):
            k=(j+1)%8
            faces.extend(((i+j,i+k,i+8+k),(i+j,i+8+k,i+8+j)))
        for j in range(1,7):
            faces.extend(((i,i+j+1,i+j),(i+8,i+8+j,i+8+j+1)))
    for path,s,gaps,style_id in paths:
        levels=((.36,.78),(.22,.51,.8),(.15,.8))[style_id]
        last=2.2
        for left,right in sorted(gaps)+[(s[-1]-2.2,s[-1])]:
            end=min(left-.45,s[-1]-2.2)
            if end-last>=2.2:
                stations=np.linspace(last,end,math.ceil((end-last)/2.55)+1)
                joints=np.unique(np.r_[stations,s[(s>last)&(s<end)]])
                if len(vertices)+len(joints)*56>limit:break
                def at(q):return np.array([np.interp(q,s,col) for col in path.T])
                for q in stations:
                    a=at(q)
                    beam(a- [.03,0,0]+z*.39,a+[.03,0,0]+z*.39,.06,.83)
                    tangent=at(q+.1)-at(q-.1)
                    tangent[2]=0
                    tangent/=max(np.linalg.norm(tangent),1e-8)
                    if not style_id:
                        for h in levels:plate(a+z*h,tangent)
                for x,y in zip(joints,joints[1:]):
                    a,b=at(x),at(y)
                    if np.linalg.norm((a-b)[:2])<.002:continue
                    for h in levels:beam(a+z*h,b+z*h,.045,.045)
                    if style_id==2:
                        # Continue each diagonal across intermediate grade samples.
                        k=np.searchsorted(stations,(x+y)/2)
                        lo,hi=stations[k-1:k+1]
                        for start,end_h in ((.15,.8),(.8,.15)):
                            def brace(q):return start+(end_h-start)*(q-lo)/(hi-lo)
                            beam(a+z*brace(x),b+z*brace(y),.029,.042)
                    beam(a+z*.41,b+z*.41,.07,.82,True)
            last=max(last,right+.45)
    def mesh(v,f,mat):
        xyz=np.asarray(v)
        uv=(xyz-xyz[0])@np.array([[1.,.22],[-.32,1.],[.52,1.18]])
        return xyz,np.array(f,np.int64),uv,np.full(len(f),mat,np.int64)
    if sf:return mesh(vertices,faces,material),mesh(solid,sf,0)

def boulevard(walks,props,frame,box,elev,rings,lines):
    """Plan the same tapered offsets for the skin, collision and tree rows."""
    import sidewalks,roads,furniture,russian,rudetail,fast
    bounds=[(np.min(r,axis=0)[:2],np.max(r,axis=0)[:2]) for r in rings if len(r)]
    walls=np.array(bounds).reshape(-1,2,2)
    obstacles=[(np.asarray(q)[:,:2],float(r)) for q,r,*_ in lines if len(q)>1]
    if obstacles:
        starts=np.ascontiguousarray(np.vstack([q[:-1] for q,r in obstacles]),float)
        ends=np.ascontiguousarray(np.vstack([q[1:] for q,r in obstacles]),float)
        widths=np.concatenate([np.full(len(q)-1,r+1.25) for q,r in obstacles])
    def clear(xy):
        ok=np.ones(len(xy),bool)
        if obstacles:
            ok &= ~np.asarray(fast._ef.points_near_segments(np.ascontiguousarray(xy),starts,ends,widths),bool)
        for lo,hi in walls[((walls[:,0]<xy.max(0)+1.6)&(walls[:,1]>xy.min(0)-1.6)).all(1)]:
            ok &= ~((xy>lo-1.6)&(xy<hi+1.6)).all(1)
        return ok
    for w in walks or ():
        if 'ru_style' not in w or w.get('marks'):continue
        key=w['fid'],w['side']
        if roll(key,'avenue')>=w.get('district_rates',(90,50,52))[2]:continue
        width=w.get('w',roads.SIDEWALK['w'])
        curb,n=sidewalks.run_geometry(w['pts'],w['side'],width,w.get('end_n'))
        xy=curb[:,:2]
        axis=xy[-1]-xy[0]
        size=np.linalg.norm(axis)
        if size<29:continue
        axis/=size
        normal=np.array([-axis[1],axis[0]])*w['side']
        along=(xy-xy[0])@axis
        lengths=np.linalg.norm(np.diff(xy,axis=0),axis=1)
        if np.any(np.diff(along)<=.98*lengths) or np.min(lengths)<.01:continue
        s=np.linspace(0,size,math.ceil(size/2)+1)
        base=xy[0]+s[:,None]*axis+np.interp(s,along,(xy-xy[0])@normal)[:,None]*normal
        arc=np.interp(s,along,np.r_[0.,lengths.cumsum()])
        extra=1.6 if roll(key,'breadth')<55 else 2.8
        paved=w['ru_style'][0]<0
        if paved:extra=1.0 if width>=3 else 1.6
        free=np.minimum(s,size-s)-3
        for a,b in [*w.get('ramps',()),*w.get('ru_cuts',())]:
            free=np.minimum(free,np.maximum(a-arc,arc-b)-2)
        back=base+(width+extra)*normal
        rear=back+1.9*normal
        ok=clear(back)&clear(back-extra*.5*normal)
        def ground(points):
            lat,lon,_=frame.enu_to_geodetic(*points.T,0.)
            return np.asarray(frame.geodetic_to_enu(lat,lon,elev(lat,lon))[2])
        if not ok.any():continue
        z,zb,zr=np.split(ground(np.vstack([base,back,rear])),3)
        ok &= abs(z-zb)<.24
        for stop in s[~ok]:free=np.minimum(free,abs(s-stop)-2)
        offset=extra*np.clip(free/6,0,1)
        if not np.any(offset>=extra):continue
        w['ru_extra']=(s,offset)
        if paved:continue
        lat,lon,_=frame.enu_to_geodetic(*base[len(s)//2],0.)
        zone=russian.zone(float(lat),float(lon))
        palms=False
        if zone in ('GE_Adjara','GE_West'):
            import gecoast
            palms=gecoast.near(lat,lon,gecoast.BATUMI+gecoast.RESORTS) and roll(key,'palm')<68
        for row in range(2):
            if roll(key,'backline' if row else 'frontline')>=(30 if row else 82):continue
            sites=rear if row else base+(extra*.5+.46)*normal
            valid=clear(sites)&(offset>=extra)&np.isfinite(zr if row else z)
            trees=np.array([p[1:3] for p in props if len(p)>=3 and isinstance(p[1],(int,float,np.number))],float).reshape(-1,2)
            step=4+roll(key,('spacing',row))%3
            for i in range(5+row*2,len(s)-4,step):
                if not valid[i]:continue
                x,y=sites[i]
                if not furniture._owns(box,x,y) or np.any(((trees-sites[i])**2).sum(1)<6.25):continue
                token=key,row,i
                h=(zr[i] if row else z[i]+.10)-.06
                props.append([rudetail.species(zone,(key,row)),float(x),float(y),float(h),
                              roll(token,'turn')*3.6,1.,6.5+roll(token,'size')*.035,roll(token,'rank')*.01])
                if palms and not row:
                    # Keep the tree as fallback until the tile accepts the palm mesh.
                    w.setdefault('ge_palms',[]).append(props[-1])

def widen(mesh,piece,origin,profile,grass=None):
    if mesh is None:return mesh
    p,t,uv,m=mesh
    if not len(p):return mesh
    curb=piece[1][:,:2]-origin[:2]
    axis=curb[-1]-curb[0]
    axis/=np.linalg.norm(axis)
    normal=np.array([-axis[1],axis[0]])
    if normal@piece[2][0]<0:normal=-normal
    dist=(p[:,:2]-curb[0])@axis
    across=p[:,:2]@normal-np.interp(dist,(curb-curb[0])@axis,curb@normal)
    shift=np.interp(dist,*profile)*np.clip((across-.15)/.60,0,1)
    p=p.copy()
    p[:,:2]+=shift[:,None]*normal
    if grass is not None:
        if grass<0:
            # Keep stone courses at their original scale through a taper.
            top=(m==1)|(m==3)|(m==5)|(m>=12)
            ids=np.setdiff1d(np.unique(t[top]),np.unique(t[~top]))
        else:ids=np.unique(t[m==grass])
        uv=uv.copy()
        uv[ids]=(p[ids,:2]+origin[:2])/(2 if grass<0 else 3)
    return p,t,uv,m
