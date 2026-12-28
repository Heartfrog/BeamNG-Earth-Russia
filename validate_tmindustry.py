"""Optional replay on TM OSM geometry. No game client or network is needed."""
from check_estates import b,np,geodesy,roads,ground
import tmindustry as kit,azoil,sys
from collections import Counter
sys.path.insert(0,'.runtime/osmlib')
import osmium

def sites():
    rows=kit.data()['jobs']+kit.data()['flow']
    seen=set()
    for k in ('chemical','gas','plant','pumpjack','gaswell','compressor','textile','cotton','pump','grid','collective','canal','widecanal','gaspipe','tank','flare'):
        n=0
        for y,x,kind,key,*_ in rows:
            if kind!=k or key in seen:continue
            seen.add(key)
            yield y,x
            n+=1
            if n>=5:break

def sample(points):
    # Group ways by proximity without building a second copy of the PBF.
    out=[[] for _ in points]
    for w in osmium.FileProcessor('.runtime/tm100.osm.pbf').with_locations().with_filter(osmium.filter.KeyFilter('highway','building','power','railway')):
        if not w.is_way() or len(w.nodes)<2 or not w.nodes[0].location.valid():continue
        y,x=w.nodes[0].lat,w.nodes[0].lon
        nearby=[i for i,(Y,X) in enumerate(points) if abs(y-Y)<.04 and abs(x-X)<.05]
        if not nearby:continue
        row=w.id,dict(w.tags),[(p.lat,p.lon) for p in w.nodes if p.location.valid()]
        for i in nearby:out[i].append(row)
    return out

def replay(y,x,rows,hits):
    f=geodesy.EnuFrame(y,x)
    near=[];rings=[];props=[];pieces=Counter()
    for key,t,g in rows:
        if len(g)<2:continue
        p=np.column_stack(f.geodetic_to_enu(*np.array(g).T,0.))
        if np.any(p.min(0)[:2]>500) or np.any(p.max(0)[:2]<-500):continue
        if 'building' in t:
            if len(g)<4:continue
            ring=p[:-1,:2];rings.append(ring)
            if np.sum(ring[:,0]*np.roll(ring[:,1],-1)-ring[:,1]*np.roll(ring[:,0],-1))<0:
                ring=ring[::-1].copy()
            center=f.enu_to_geodetic(*ring.mean(0),0.)
            s=b.plan(ring,{'class':t['building'],'height':9,'num_floors':1,'roof_shape':'flat'},lat=center[0],lon=center[1])
            if s and s.tm_industry:
                pieces[s.tm_industry]+=1
                hits.setdefault(s.tm_industry,tuple(round(float(c),6) for c in center[:2]))
        elif 'highway' in t or t.get('railway')=='rail':
            c=t.get('highway','rail')
            width={'footway':1.8,'path':1.5,'track':3.,'service':4.,'primary':10.,'rail':6}.get(c,7.)
            near.append((str(key),roads.Spec(width,'paved',False,c,False),p,width))
        elif t.get('power')=='line':props.extend(['pylon',*q[:2],0.,0.,1.,35.8,0.] for q in p)
    count=Counter()
    for i in (-1,0,1):
        for j in (-1,0,1):
            box=(i*256-128,j*256-128,i*256+128,j*256+128)
            jobs,_=azoil.prepare(f,box,[],near,rings,props,[],[],ground,None,[],None,kit)
            for k,c,*_ in jobs:
                count[k]+=1
                hits.setdefault(k,tuple(round(float(q),6) for q in f.enu_to_geodetic(*c,0.)[:2]))
    print(round(y,6),round(x,6),dict(pieces),dict(count))
    return count+pieces

if __name__=='__main__':
    points=list(sites())
    hits={}
    total=sum((replay(y,x,group,hits) for (y,x),group in zip(points,sample(points))),Counter())
    print(len(points),dict(total))
    print(hits)
    assert set(total)>=set('chemical gaswell pumpjack compressor gas plant flare tank factory cotton textile pump grid collective gaspipe canal'.split())
