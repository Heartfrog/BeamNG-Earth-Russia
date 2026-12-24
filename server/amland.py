"""Armenian scenery bands. All points checked against the same border as buildings."""
import numpy as np
import russian

CITY,VALLEY,NORTH,SEVAN,SOUTH,UPLAND=range(1,7)

def profiles(y,x):
    y,x=np.broadcast_arrays(y,x)
    am=np.array(russian.borders().codes_at(np.column_stack((y.ravel(),x.ravel()))))=='AM'
    # Keep the Shirak plateau and high western slopes out of the Ararat farm mix.
    return np.where(am.reshape(y.shape),np.select([
        (40.08<y)&(y<40.27)&(44.36<x)&(x<44.66),
        (y>40.58)&(x>44.18),
        (x>44.92)&(y>39.91)&(y<=40.58),
        (x>45.22)|(y<39.66),
        (y<40.28)&(x<44.98)&(y>39.67)&(x>43.8)],
        [CITY,NORTH,SEVAN,SOUTH,VALLEY],default=UPLAND),0)

def street(props,y,x):
    region=int(profiles(y,x))
    if region not in (CITY,VALLEY):return
    for row in props:
        if row[0]!='deciduous' or len(row)<7:continue
        if int(row[4]*10)%10<(6 if region==CITY else 4):
            row[0]='poplar'
            row[6]=min(15.,row[6]*1.36)

def pixels(chm,x,y):
    return (np.floor((chm.y0-y)/chm.dy).astype(int),np.floor((x-chm.x0)/chm.dx).astype(int))

def sample(chm,mask,items,default=False):
    import vegetation as v
    r,c=pixels(chm,*v._to3857(items.lon,items.lat))
    ok=(r>=0)&(r<mask.shape[0])&(c>=0)&(c<mask.shape[1])
    out=np.full(len(r),default,bool)
    out[ok]=mask[r[ok],c[ok]]
    return out

def scatter_rates(lon,lat,cls,free,u,pb,pr):
    # Only evaluate potential new points. Native beach, slope and cover checks run next.
    import vegetation as v
    idx=np.flatnonzero(free&(u<.48)&np.isin(cls,[10,20,30,60]))
    if not len(idx):return
    z=profiles(lat[idx],lon[idx])
    pb[idx[(z==NORTH)&(cls[idx]==v.WC['tree'])]]=.46
    for cover,bush,rock in [('bare',0.,.14),('grass',.034,.012),('shrub',.15,.071)]:
        j=idx[(z==SOUTH)&(cls[idx]==v.WC[cover])]
        pb[j]=bush
        pr[j]=rock

def style(items,layer,lc):
    """Keep measured woods. Only thin inferred trees on open grass and scrub."""
    import vegetation as v
    if not len(items):return items
    z=profiles(items.lat,items.lon)
    if not z.any():return items
    cls=lc.sample(items.lon,items.lat) if lc is not None else np.zeros(len(z))
    forest=cls==v.WC['tree']
    openland=np.isin(cls,[v.WC['grass'],v.WC['shrub'],v.WC['bare']])
    u=v._hash01((items.lon*1e5).astype(int),(items.lat*1e5).astype(int),907)
    tree=items.kind==v.KIND_TREE
    shrub=items.kind==v.KIND_BUSH
    rock=items.kind==v.KIND_ROCK
    north=z==NORTH
    dry=((z==CITY)|(z==SOUTH)|(z==VALLEY))&~forest
    if layer=='trees':
        eligible=tree&np.isin(items.group,[v.G_CONIFER,v.G_DECIDUOUS,v.G_OAK_WEST,v.G_MEDITERRANEAN])
        items.group[north&eligible&(u<.86)]=v.G_DECIDUOUS
        items.group[north&(items.group==v.G_CONIFER_CLUMP)&(u<.86)]=v.G_DECIDUOUS_CLUMP
        items.rank[north&forest]*=.58
        items.group[eligible&(z==CITY)&(cls==v.WC['built'])&(items.height>6)&(u<.38)]=v.G_POPLAR
    else:
        items.group[north&shrub]=v.G_SHRUB
        items.rank[north&shrub]*=.54
        items.group[dry&shrub]=v.G_DESERT_SHRUB
        items.group[(z==SOUTH)&rock]=v.G_DESERT_ROCK
        items.rank[(z==SOUTH)&(rock|shrub)]*=.53
        items.scale[(z==SOUTH)&rock]*=1.18
    return items.take(~((z==SEVAN)&openland&((tree&(u<.71))|(shrub&(u<.58)))))

def field_rows(lu,chm,bounds,avoid,road,spacing,lc):
    """Small orchard strips along field axes. Lattice clipping preserves polygon holes."""
    import vegetation as v
    if lu is None or not len(lu) or lu.attrs.get('class') is None or not road.any():return v._empty()
    ids=getattr(lu,'ids',None)
    seen=set();pieces=[];count=0
    # Coarse road proximity is only a positive filter. Exclusions use the full grid.
    stride=max(1,int(12/spacing))
    h,w=road.shape
    rr,cc=np.nonzero(road)
    near=np.zeros((h//stride+1,w//stride+1),bool)
    near[rr//stride,cc//stride]=True
    near=v._dilate(near,5)
    m=1/np.cos(np.radians((bounds[1]+bounds[3])*.5))
    for i in np.flatnonzero((np.asarray(lu.kind)==3)&(np.asarray(lu.attrs['class']).astype(str)=='farmland')):
        if count>=420:break
        key=v._fid_key(ids[i] if ids is not None else str(lu.parts(int(i))))
        if key in seen or key%100>=36:continue
        seen.add(key)
        for part in lu.parts(int(i)):
            if count>=420:break
            if not part or len(part[0])<3:continue
            ring=np.array(part[0],float)
            xy=np.column_stack(v._to3857(ring[:,0],ring[:,1]))
            if not np.isfinite(xy).all() or np.ptp(xy,axis=0).min()<18*m:continue
            axis=v._edge_axis(xy)
            if not np.isfinite(axis).all():continue
            pts=v._lattice(xy,part[1:],axis,6*m,7.5*m,(key%6)*m,(key%7)*m)
            if pts is None or len(pts)<5:continue
            r,c=pixels(chm,*pts.T)
            ok=(r>=0)&(r<h)&(c>=0)&(c<w)
            ok[ok]&=~avoid[r[ok],c[ok]]&near[r[ok]//stride,c[ok]//stride]
            if not ok.any():continue
            lon,lat=v._to4326(*pts[ok].T)
            z=profiles(lat,lon)
            west,south,east,north=bounds
            keep=(lon>=west)&(lon<east)&(lat>south)&(lat<=north)&((z==VALLEY)|((z==SOUTH)&(key%100<11)))
            if lc is not None:keep&=np.isin(lc.sample(lon,lat),[v.WC['crop'],v.WC['grass']])
            # One tall, narrow row along a long parcel edge.
            transverse=np.array([-axis[1],axis[0]])
            wind=(pts[ok]@transverse-(xy@transverse).min()<10*m)&(z==VALLEY)&((key//100)%3!=0)
            ix=np.flatnonzero(keep)[:min(132,420-count)]
            if len(ix)<5:continue
            lon,lat,wind=lon[ix],lat[ix],wind[ix]
            u=v._hash01((lon*1e6).astype(int),(lat*1e6).astype(int),903).astype(np.float32)
            size=np.where(wind,10+4*u,3.6+1.4*u).astype(np.float32)
            pieces.append(v.Items(lon,lat,size,1+size*.12,np.full(len(ix),v.KIND_TREE,np.uint8),
                np.where(wind,v.G_POPLAR,v.G_DECIDUOUS).astype(np.uint8),u*.16,360*u,np.ones_like(u)))
            count+=len(ix)
            avoid[r[ok][ix],c[ok][ix]]=True
    return v._concat_all(pieces) if pieces else v._empty()

def landscape(bounds,lu,chm,blocked,paved,road,orchard,vines,lc,tree,scatter,edge,planted,hedges,rows,bales):
    import vegetation as v
    tree=style(tree,'trees',lc)
    scatter=style(scatter,'ground',lc)
    edge=style(edge,'ground',lc)
    metres=min(chm.dx,chm.dy)*np.cos(np.radians((bounds[1]+bounds[3])*.5))
    clear=v._dilate(blocked|paved,max(1,int(np.ceil(3.6/metres))))
    if len(planted):
        z=profiles(planted.lat,planted.lon)
        fruit=(z==VALLEY)|(z==SOUTH)
        planted.group[fruit]=v.G_DECIDUOUS
        planted.height[fruit]=3.6+planted.rank[fruit]*8
        planted.radius[fruit]=1+planted.height[fruit]*.12
        planted=planted.take((z==0)|~sample(chm,clear,planted,True))
    if len(rows):
        rows=rows.take((profiles(rows.lat,rows.lon)==0)|~sample(chm,clear,rows,True))
    if lu is not None and len(lu) and lu.attrs.get('class') is not None and 'farmland' in lu.attrs['class']:
        fields=np.zeros_like(clear)
        v._mask_polys(lu,fields,chm,0.,select=np.asarray(lu.attrs['class'])=='farmland')
        avoid=clear|v._dilate(~fields|orchard|vines,max(1,int(np.ceil(2.6/metres))))
        occupied=np.zeros_like(clear)
        for part in (tree,bales):
            r,c=pixels(chm,*v._to3857(part.lon,part.lat))
            ok=(r>=0)&(r<clear.shape[0])&(c>=0)&(c<clear.shape[1])
            occupied[r[ok],c[ok]]=True
        avoid|=v._dilate(occupied,max(1,int(np.ceil(4/metres))))
        extra=field_rows(lu,chm,bounds,avoid,road,metres,lc)
        if len(extra):
            shrubs=np.zeros_like(clear)
            r,c=pixels(chm,*v._to3857(extra.lon,extra.lat))
            shrubs[r.clip(0,len(shrubs)-1),c.clip(0,shrubs.shape[1]-1)]=True
            shrubs=v._dilate(shrubs,max(1,int(np.ceil(2/metres))))
            hedges=hedges.take(~sample(chm,shrubs,hedges))
            planted=v._concat(planted,extra)
    return tree,scatter,edge,planted,hedges,rows,bales

def verges(region,box,lines,roads,drives,objects,spans,stations,ground,bands,widths,circles,jobs):
    import furniture,zlib
    origin=np.array(box[:2])
    points=[]
    for fid,sp,p,_ in lines:
        if sp.link or sp.kind!='paved' or fid in circles or len(p)<2:continue
        if sp.cls not in ('trunk','primary','secondary','tertiary','residential','unclassified'):continue
        if sp.urban and region!=CITY and sp.cls=='residential':continue
        if not 4.5<=sp.width<=22:continue
        arc=furniture._arclen(p)
        lo,hi=np.minimum(p[1:,:2],p[:-1,:2]),np.maximum(p[1:,:2],p[:-1,:2])
        hit=np.flatnonzero(((lo<=np.array(box[2:])+20)&(hi>=origin-20)).all(1))
        if not len(hit) or not np.isfinite(arc[-1]):continue
        for s in range(max(12,int(arc[hit[0]]//12)*12),int(min(arc[-1]-10,arc[hit[-1]+1]+12)),12):
            k=zlib.crc32(f'grass-{fid}-{s}'.encode())
            if k%100>=(85 if region in (NORTH,SEVAN) else 58):continue
            a,c,b=furniture._at(p,np.array([s-2,s,s+2],float))[0][:,:2]
            if np.linalg.norm(b-a)<3.92:continue
            u=(b-a)/np.linalg.norm(b-a)
            n=np.array([-u[1],u[0]])*(1 if k&128 else -1)
            q=c+n*(sp.width*.5+max(widths.get(fid,0),2.4 if sp.urban else .4)+1.2+(k%8)*.17)
            if not furniture._owns(box,*q) or not roads.clear(q,None,1.18) or not drives.clear(q,None,1.25):continue
            if np.any(((q>spans[:,0]-1)&(q<spans[:,1]+1)).all(1)):continue
            if np.any(((objects-q)**2).sum(1)<4) or np.any(((stations-q)**2).sum(1)<256):continue
            if any(np.linalg.norm(q-origin-j[1])<4 for j in jobs):continue
            points.append((q,u,c,k))
            if len(points)>=42:break
        if len(points)>=42:break
    if not points:return []
    q,u,c=[np.stack([row[i] for row in points]) for i in range(3)]
    n=np.c_[-u[:,1],u[:,0]]
    z=np.asarray(ground(np.vstack([q,q+u,q-u,q+.5*n,q-.5*n,c])),float).reshape(6,-1)
    ok=np.isfinite(z).all(0)&(np.ptp(z[:5],axis=0)<.18)&(abs(z[5]-z[0])<1.2)
    if bands is not None:ok&=~bands.points(q,1.)
    return [('am_grass',q[i]-origin,u[i],region,z[0,i],points[i][3]) for i in np.flatnonzero(ok)[:32]]

def grass(a,g,k,region):
    # Tapered blades in small hummocks, slightly buried to follow the sampled shoulder.
    palette={CITY:(17,18,19),VALLEY:(18,19,20),NORTH:(20,21,22),
             SEVAN:(19,20,22),SOUTH:(17,18,19),UPLAND:(18,19,20)}[region]
    for i in range(3 if a.lite else 10):
        r=(k*1664525+1013904223+i*15485863)&0xffffffff
        x=(r%137)/76-.89
        y=((r>>9)%71)/100-.35
        h=(.18+((r>>13)%26)/100)*(.68 if region==CITY else 1.)
        for dx,dy in ((.15,.04),(-.04,.13)):
            pts=[a.pt(x-dx,y-dy,g-.12),a.pt(x+dx,y+dy,g-.12),
                 a.pt(x+.11+dx*.15,y+dy*.15,g+h),a.pt(x+.11-dx*.15,y-dy*.15,g+h*.88)]
            col=palette[(r>>21)%3]
            a.q(pts,0,col)
            a.q(pts[::-1],0,col)
