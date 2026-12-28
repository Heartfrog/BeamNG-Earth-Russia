"""Country-specific highway furniture on the existing render-only sign mesh."""
from dataclasses import dataclass
import math,kmplates,itertools
import numpy as np
import furniture,fast,signmesh,euguardrails,islands,russian

MATERIAL='bne_highway_markers'

@dataclass(frozen=True)
class Profile:
    front:int
    reverse:int
    height:float
    width:float
    spacing:float
    slope:float
    snow:bool=False
    chevrons:tuple=(8,9)  # right, left
    classes:tuple=('motorway','trunk','primary','secondary')

# Representative scenery presets. Distances are gameplay choices, not surveyed.
PROFILES={'KZ':Profile(0,1,1.08,.15,120.,.065),'AZ':Profile(0,1,1.04,.15,46.,.06),'UA':Profile(0,1,1.0,.14,50.,.05),'RU':Profile(0,1,1.05,.145,50.,.065),
          'BY':Profile(2,3,.98,.13,50.,0.)}
REGIONS={('RU',z):Profile(0,1,1.12,.15,48.,.065,True)
         for z in ('North','Siberia','Sakhalin')}

def profile(frame,box):
    x,y,X,Y=box
    la,lo,_=frame.enu_to_geodetic((x+X)/2,(y+Y)/2,0.)
    import azguides,kzguides,kgguides,tjguides,uzguides,tmguides
    if 45.35<la<48.6 and 26.5<lo<30.3:
        import mdguides
        if mdguides.interior(frame,box):return 'MD',Profile(0,1,1.04,.15,50.,.06)
    if tmguides.interior(frame,box):return 'TM',Profile(0,1,1.08,.15,80.,.065)
    if uzguides.interior(frame,box):return "UZ",Profile(0,1,1.08,.15,46.,.065)
    if tjguides.interior(frame,box):return "TJ",Profile(0,1,1.08,.15,46.,.065)
    if kgguides.interior(frame,box):return "KG",Profile(0,1,1.08,.15,46.,.065)
    if kzguides.interior(frame,box):
        exposed=la>=50. or any(k=='snow' and abs(y-la)<.044 and abs(x-lo)<.062
                               for y,x,k in kzguides.data()['hazards'])
        return 'KZ',Profile(0,1,1.12,.15,105.,.065,True) if exposed else PROFILES['KZ']
    if azguides.interior(frame,box):
        # Tighter post spacing on northern mountain approaches.
        if azguides.azerbaijan.zone(la,lo)=='North':return 'AZ',Profile(0,1,1.13,.15,38.,.06)
        return 'AZ',PROFILES['AZ']
    cc=russian.country(float(la),float(lo))
    if cc not in PROFILES or not russian.interior(frame,box):return None
    return cc,REGIONS.get((cc,russian.zone(float(la),float(lo))),PROFILES[cc])

def candidates(roads,box,style):
    rings=islands.ring_fids(roads)
    for fid,sp,line,_ in roads:
        if (sp.cls not in style.classes or sp.link or sp.urban or sp.kind!='paved'
            or sp.width<4.8 or fid in rings or len(line)<2 or (sp.oneway and not sp.dir)
            or 0<(sp.kmh or 0)<60):continue
        if sp.cls=='secondary' and furniture._h01(fid,'equip')>.48:continue
        direction=sp.dir if sp.oneway else 0
        # Use a stable physical end for the station origin, even with reversed map geometry.
        if tuple(line[-1,:2])<tuple(line[0,:2]):
            line=line[::-1]
            direction=-direction
        length=furniture._arclen(line)[-1]
        if length<32:continue
        step=style.spacing/2
        phase=furniture._h01(fid,'verge-stations')*step
        if style.spacing>90 and length<style.spacing:
            # A road broken into many short map ways must not get a pair per way.
            phase*=2
        s=np.arange(phase,length-9,step)
        if not len(s):continue
        pts,tan=furniture._at(line,s)
        ahead,_=furniture._at(line,s+19)
        behind,_=furniture._at(line,s-19)
        for i,(at,p,d) in enumerate(zip(s,pts,tan)):
            if at<9 or np.linalg.norm(d)<.99:continue
            u=p[:2]-behind[i,:2];v=ahead[i,:2]-p[:2]
            cross=u[0]*v[1]-u[1]*v[0]
            turn=math.atan2(cross,u@v)
            if abs(turn)>.85:continue
            bend=abs(turn)>.065
            if i%2 and not bend and length>55:continue
            for side in ((direction,) if direction else (1,-1)):
                travel=d*side
                right=np.array([travel[1],-travel[0]])
                # At an outside bend on a two-way road this face sees a left turn.
                board=(turn*side>.144 and min(at,length-at)>=20 and sp.cls!='motorway')
                kind='bend' if board else 'snow' if style.snow and i%4==0 else 'post'
                xy=p[:2]+right*(sp.width/2+(2.05 if board else 1.35))
                if not furniture._owns(box,*xy):continue
                yield kind,xy,travel,p[:2],bool(direction),fid

def plan(frame,box,roads,props,barriers,obstacles,rings,ground,bands=None):
    selected=profile(frame,box)
    if selected is None:return []
    cc,style=selected
    if not any(sp.cls in style.classes and not sp.urban for _,sp,_,_ in roads):
        return []
    pavement=fast.Others([(fid,sp.width/2,line) for fid,sp,line,_ in roads])
    blocked=fast.Others([(i,float(r.get('w') or 4)/2,r['n']) for i,r in enumerate(obstacles) if 'n' in r])
    rails=euguardrails._rail_segments(barriers)
    walls=np.array([(np.min(r,0)[:2],np.max(r,0)[:2]) for r in rings if len(r)]).reshape(-1,2,2)
    existing=[r for r in props if len(r)>=3 and isinstance(r[1],(int,float,np.number))]
    pts=np.array([r[1:3] for r in existing],float).reshape(-1,2)
    limits=np.array([22 if str(r[0]).startswith('eu_chevron') else
                     17 if str(r[0]).startswith('eu_marker') else 3 for r in existing])
    sites=[]
    for kind,xy,travel,road,divided,fid in itertools.chain(
            kmplates.candidates(frame,box,roads,cc), () if cc in ('TJ','KG','UZ','TM','MD') else candidates(roads,box,style)):
        if not pavement.clear(xy,fid,5.):continue
        if not pavement.clear(xy,None,.85) or not blocked.clear(xy,None,3.):continue
        if euguardrails._near_barrier(xy,rails,.88 if isinstance(kind,int) else 2.2):continue
        if np.any(((xy>walls[:,0]-1.4)&(xy<walls[:,1]+1.4)).all(1)):continue
        radius=np.minimum(limits,2.8) if isinstance(kind,int) else limits
        if np.any(((pts-xy)**2).sum(1)<radius**2):continue
        if any(np.linalg.norm(xy-p[1])<9 for p in sites):continue
        sites.append((kind,xy,travel,road,divided))
        if len(sites)>=96:break
    if not sites:return []
    xy=np.stack([p[1] for p in sites])
    skip=bands.points(xy,1.) if bands is not None else np.zeros(len(sites),bool)
    samples=np.vstack((xy,xy+[.23,0],xy-[.23,0],xy+[0,.23],xy-[0,.23],[p[3] for p in sites]))
    z=np.asarray(ground(samples),float).reshape(6,-1)
    lat,lon,_=frame.enu_to_geodetic(*xy.T,0.)
    out=[]
    for i,(kind,q,d,road,divided) in enumerate(sites):
        if skip[i] or not np.isfinite(z[:,i]).all():continue
        if np.ptp(z[:5,i])>.23 or abs(z[0,i]-z[-1,i])>.85:continue
        if (russian.borders().at if cc in ("AZ","KZ","KG","TJ","UZ","TM","MD") else russian.country)(float(lat[i]),float(lon[i]))!=cc:continue
        out.append((kind,np.r_[q,z[0,i]],d,style,divided))
    return out

def uv(tile):
    x,y,w,h=(128*tile,0,128,512) if tile<8 else ((tile-8)*512,512,512,512)
    return [((x+4+(w-8)*u)/1024,1-(y+4+(h-8)*v)/1024)
            for u,v in ((0,1),(1,1),(1,0),(0,0))]

def draw(mesh,material,job):
    kind,p,tangent,style,divided=job
    mesh.transform(p,tangent)
    def face(points,tile):mesh.face(material,points,uv(tile))
    def prism(x,y,w,bottom,top,front,back,side,slope=0):
        # A tapered crown and buried foot, with different faces for opposing traffic.
        a,b=x-w,x+w
        low=[(a,-y,bottom),(b,-y,bottom),(b,y,bottom),(a,y,bottom)]
        high=[(X,Y,top-(slope if X==b else 0)) for X,Y,_ in low]
        for j,tile in enumerate((front,side,back,side)):
            k=(j+1)%4
            face([low[j],low[k],high[k],high[j]],tile)
        face(high,side)
    if kind=='bend':
        prism(0,.035,.035,-.22,1.46,5,5,5)
        prism(0,.045,.45,1.18,2.08,style.chevrons[1],5 if divided else style.chevrons[0],5)
    else:
        prism(0,.048,style.width/2,-.16,style.height,style.front,style.reverse,6,style.slope)
        if kind=='snow':
            prism(0,.022,.022,style.height-.07,2.22,4,4,4)

def append(signs,jobs,box):
    if not jobs:return signs
    target=signs[0][0] if signs else signmesh.Mesh((*box[:2],0.))
    names=list(getattr(target,'materials',signmesh.MATERIALS))
    if MATERIAL not in names:names.append(MATERIAL)
    # Stage locally so a malformed feature cannot corrupt an existing sign batch.
    mesh=signmesh.Mesh(target.origin)
    base=len(target.p)
    for job in jobs:
        if base+len(mesh.p)+88>60000:break
        if isinstance(job[0],int):
            if kmplates.MAT not in names:names.append(kmplates.MAT)
            kmplates.draw(mesh,names.index(kmplates.MAT),job)
            continue
        draw(mesh,names.index(MATERIAL),job)
    if not mesh.p:return signs
    target.materials=names
    target.p.extend(mesh.p)
    target.uv.extend(mesh.uv)
    target.t.extend((a+base,b+base,c+base) for a,b,c in mesh.t)
    target.tm.extend(mesh.tm)
    return signs or [(target,[])]
