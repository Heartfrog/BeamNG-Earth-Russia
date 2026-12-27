"""Offline replay on mapped footprints. Save QUERY to .runtime/tjindustry_test.json."""
import json
from collections import Counter
from pathlib import Path
from check_tjindustry import b,kit,geodesy,roads,np,ground,BOX,azoil
QUERY="[out:json][timeout:155];(way[building](38.5371,68.2083,38.5491,68.2302);way[highway](38.5371,68.2083,38.5491,68.2302);way[power=line](38.5371,68.2083,38.5491,68.2302);way[building](38.3728,69.3403,38.3848,69.3623);way[highway](38.3728,69.3403,38.3848,69.3623);way[power=line](38.3728,69.3403,38.3848,69.3623);way[building](38.3652,69.3381,38.3772,69.3601);way[highway](38.3652,69.3381,38.3772,69.3601);way[power=line](38.3652,69.3381,38.3772,69.3601);way[building](37.2520,68.1228,37.2640,68.1448);way[highway](37.2520,68.1228,37.2640,68.1448);way[power=line](37.2520,68.1228,37.2640,68.1448);way[building](38.2866,68.9207,38.2986,68.9427);way[highway](38.2866,68.9207,38.2986,68.9427);way[power=line](38.2866,68.9207,38.2986,68.9427);way[building](40.1279,68.6126,40.1399,68.6346);way[highway](40.1279,68.6126,40.1399,68.6346);way[power=line](40.1279,68.6126,40.1399,68.6346);way[building](39.1471,69.2326,39.1591,69.2545);way[highway](39.1471,69.2326,39.1591,69.2545);way[power=line](39.1471,69.2326,39.1591,69.2545););out tags geom;"
def replay(y,x,data):
    f=geodesy.EnuFrame(y,x);near=[];rings=[];kinds=Counter();props=[]
    for e in data:
        p=e['geometry'];t=e['tags']
        if not p or abs(p[0]['lat']-y)>.029 or abs(p[0]['lon']-x)>.032:continue
        line=np.column_stack(f.geodetic_to_enu(*np.array([(a['lat'],a['lon']) for a in p]).T,0.))
        if 'building' in t:
            if len(line)<4:continue
            ring=line[:-1,:2]
            rings.append(ring)
            if np.sum(ring[:,0]*np.roll(ring[:,1],-1)-ring[:,1]*np.roll(ring[:,0],-1))<0:
                ring=ring[::-1].copy()
            if np.max(abs(ring.mean(0)))>600:continue
            center=f.enu_to_geodetic(*ring.mean(0),0.)
            spec=b.plan(ring,{'class':t['building'],'height':8,'num_floors':1,'roof_shape':'flat'},lat=center[0],lon=center[1])
            if spec.tj_industry:kinds[spec.tj_industry]+=1
        elif 'highway' in t:
            w={'footway':1.8,'path':1.5,'track':3.,'service':4.,'primary':10.}.get(t['highway'],7.)
            near.append((str(e['id']),roads.Spec(w,'paved',False,t['highway'],False),line,w))
        elif t.get('power')=='line':
            props.extend(['pylon',*q[:2],0.,0.,1.,35.8,0.] for q in line)
    counts=Counter()
    for i in range(-2,3):
        for j in range(-2,3):
            box=(i*256-128,j*256-128,i*256+128,j*256+128)
            jobs,_=azoil.prepare(f,box,[],near,rings,props,[],[],ground,None,[],None,kit)
            counts.update(r[0] for r in jobs)
            counts['dam']+=len(kit.crests(f,box,near,rings,props,[],ground,None))
            counts['pylon']+=len(kit.towers(f,box,props)[0])
    print(y,x,'footprints',dict(kinds),'separate',dict(+counts))
    return kinds+counts
if __name__=='__main__':
    raw=json.loads(Path('.runtime/tjindustry_test.json').read_bytes())
    assert not raw.get('remark')
    total=sum((replay(y,x,raw['elements']) for y,x in [[38.54315,68.21925],[38.37877,69.35132],[38.37123,69.34911],[37.258,68.13376],[38.29256,68.9317],[40.13389,68.62363],[39.15309,69.24355]]),Counter())
    assert all(total[k] for k in ('dam','pylon','cotton','potline','cement','hydro','pump','ruin'))
