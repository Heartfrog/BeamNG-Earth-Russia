"""Optional replay on Moldova OSM geometry. No game client or network is needed."""
from check_estates import b,np,geodesy,roads,ground
import mdindustry as kit,azoil,sys
from collections import Counter
sys.path.insert(0,'.runtime/osmlib')
import osmium

def sites():
    yield from [(45.47055,28.2061),(45.47035,28.21115),(47.27844,29.125)]
    rows=kit.data()['jobs']
    seen=set()
    for k in ('winery','elevator','sugar','cannery','thermal','limestone','grid','freight','ruin','machinery','silo'):
        matches=[r for r in rows if r[2]==k]
        for y,x,_,key,*_ in matches[::max(1,len(matches)//5)][:5]:
            if key not in seen:yield y,x
            seen.add(key)

def sample(points):
    # Group ways by proximity without building a second copy of the PBF.
    out=[[] for _ in points]
    from collections import defaultdict
    index=defaultdict(list)
    for i,(y,x) in enumerate(points):
        for a in (-1,0,1):
            for b in (-1,0,1):index[int(y*20)+a,int(x*20)+b].append(i)
    for w in osmium.FileProcessor('.runtime/md106.osm.pbf').with_locations().with_filter(osmium.filter.KeyFilter('highway','building','power','railway')):
        if not w.is_way() or len(w.nodes)<2 or not w.nodes[0].location.valid():continue
        y,x=w.nodes[0].lat,w.nodes[0].lon
        sites=index.get((int(y*20),int(x*20)))
        if not sites:continue
        h=.008 if 'building' in w.tags else .031
        nearby=[i for i in sites if abs(y-points[i][0])<h and abs(x-points[i][1])<h*1.45]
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
            if s and s.md_industry:
                pieces[s.md_industry]+=1
                hits.setdefault(s.md_industry,tuple(round(float(c),6) for c in center[:2]))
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
    import gzip,json
    from pathlib import Path
    cache=Path('.runtime/md_replay116.gz')
    if '--reuse' in sys.argv:
        saved,groups=json.loads(gzip.decompress(cache.read_bytes()))
        points=saved
    else:
        groups=sample(points)
        cache.write_bytes(gzip.compress(json.dumps([points,groups]).encode(),compresslevel=1))
    total=sum((replay(y,x,group,hits) for (y,x),group in zip(points,groups)),Counter())
    print(len(points),dict(total))
    print(hits)
    assert set(total)>=set('winery vats sugar cannery factory warehouse silo grid freight limestone thermal hydro terminal'.split())
