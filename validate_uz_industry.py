"""Offline replay on mapped footprints. Save QUERY and EXTRA to .runtime/uzindustry_test.json and .runtime/uzindustry_extra.json."""
import json
from collections import Counter
from pathlib import Path
from check_uzindustry import b,kit,geodesy,roads,np,ground,BOX,azoil
QUERY='[out:json][timeout:210];area["ISO3166-1"="UZ"][admin_level=2]->.t;(way(around:590,38.451074,65.810649)[building];way(around:590,38.451074,65.810649)[highway];way(around:590,38.451074,65.810649)[power=line];way(around:590,37.493965,67.406382)[building];way(around:590,37.493965,67.406382)[highway];way(around:590,37.493965,67.406382)[power=line];way(around:590,39.642693,66.940082)[building];way(around:590,39.642693,66.940082)[highway];way(around:590,39.642693,66.940082)[power=line];way(around:590,38.256875,67.920322)[building];way(around:590,38.256875,67.920322)[highway];way(around:590,38.256875,67.920322)[power=line];way(around:590,38.755879,65.889274)[building];way(around:590,38.755879,65.889274)[highway];way(around:590,38.755879,65.889274)[power=line];way(around:590,39.710712,66.672689)[building];way(around:590,39.710712,66.672689)[highway];way(around:590,39.710712,66.672689)[power=line];way(around:590,39.766882,64.31262)[building];way(around:590,39.766882,64.31262)[highway];way(around:590,39.766882,64.31262)[power=line];way(around:590,39.495571,64.698323)[building];way(around:590,39.495571,64.698323)[highway];way(around:590,39.495571,64.698323)[power=line];way(around:590,38.420473,66.375485)[building];way(around:590,38.420473,66.375485)[highway];way(around:590,38.420473,66.375485)[power=line];way(around:590,37.671618,66.633326)[building];way(around:590,37.671618,66.633326)[highway];way(around:590,37.671618,66.633326)[power=line];way(around:590,38.849548,66.4739)[building];way(around:590,38.849548,66.4739)[highway];way(around:590,38.849548,66.4739)[power=line];way(around:590,37.508975,66.858604)[building];way(around:590,37.508975,66.858604)[highway];way(around:590,37.508975,66.858604)[power=line];way(around:590,41.482691,64.58204)[building];way(around:590,41.482691,64.58204)[highway];way(around:590,41.482691,64.58204)[power=line];way(around:590,37.520832,67.394768)[building];way(around:590,37.520832,67.394768)[highway];way(around:590,37.520832,67.394768)[power=line];way(around:590,37.703033,67.00631)[building];way(around:590,37.703033,67.00631)[highway];way(around:590,37.703033,67.00631)[power=line];);out tags geom;'
EXTRA='[out:json][timeout:210];area["ISO3166-1"="UZ"][admin_level=2]->.t;(way(around:590,41.741651,60.214597)[building];way(around:590,41.741651,60.214597)[highway];way(around:590,41.741651,60.214597)[power=line];way(around:590,39.201821,66.836244)[building];way(around:590,39.201821,66.836244)[highway];way(around:590,39.201821,66.836244)[power=line];way(around:590,40.034242,65.350726)[building];way(around:590,40.034242,65.350726)[highway];way(around:590,40.034242,65.350726)[power=line];way(around:590,40.304491,71.97724)[building];way(around:590,40.304491,71.97724)[highway];way(around:590,40.304491,71.97724)[power=line];);out tags geom;'
SITES=[[38.451074,65.810649],[37.493965,67.406382],[39.642693,66.940082],[38.256875,67.920322],[38.755879,65.889274],[39.710712,66.672689],[39.766882,64.31262],[39.495571,64.698323],[38.420473,66.375485],[37.671618,66.633326],[38.849548,66.4739],[37.508975,66.858604],[41.482691,64.58204],[37.520832,67.394768],[37.703033,67.00631],[41.741651,60.214597],[39.201821,66.836244],[40.034242,65.350726],[40.304491,71.97724]]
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
            if spec.uz_farm:kinds[spec.uz_farm.removeprefix('works/')]+=1
        elif 'highway' in t:
            w={'footway':1.8,'path':1.5,'track':3.,'service':4.,'primary':10.}.get(t['highway'],7.)
            near.append((str(e['id']),roads.Spec(w,'paved',False,t['highway'],False),line,w))
        elif t.get('power')=='line':
            props.extend(['pylon',*q[:2],0.,0.,1.,35.8,0.] for q in line)
    counts=Counter()
    for i in range(-1,2):
        for j in range(-1,2):
            box=(i*256-128,j*256-128,i*256+128,j*256+128)
            jobs,_=azoil.prepare(f,box,[],near,rings,props,[],[],ground,None,[],None,kit)
            counts.update(r[0] for r in jobs)
    print(y,x,'footprints',dict(kinds),'separate',dict(+counts))
    return kinds+counts
if __name__=='__main__':
    raw=json.loads(Path('.runtime/uzindustry_test.json').read_bytes())
    extra=json.loads(Path('.runtime/uzindustry_extra.json').read_bytes())
    assert not raw.get('remark') and not extra.get('remark')
    raw['elements']+=extra['elements']
    total=sum((replay(y,x,raw['elements']) for y,x in SITES),Counter())
    print(dict(total))
    assert all(total[k] for k in ('gas','solar','truck','pit','thermal','gaspipe','grid','pumpjack','silk','textile','widecanal','canal','cotton','silos','elevator','cement','collective','pump','plant'))
