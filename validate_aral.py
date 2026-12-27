"""Optional flat-ground replay of highway and monument surroundings.
Save the two query responses as .runtime/wreck86.json and .runtime/road86.json.
"""
from check_aral import *
from pathlib import Path
import json
QUERIES=["[out:json][timeout:90];(nwr(43.786,59.019,43.798,59.05);way(41.91,60.80,41.94,60.85)[highway];way(42.007,61.01,42.03,61.045)[highway];way(41.84,61.29,41.87,61.33)[highway];);out geom;","[out:json][timeout:85];(way(41.6,62.4,42.4,64.6)[highway~\"^(primary|trunk|motorway)$\"];way(43.604,59.05,43.625,59.09)[highway];way(43.786,59.031,43.792,59.038)[highway];);out geom;"]
def replay():
    ways={}
    for f in ('wreck86','road86'):
        for row in json.loads(Path('.runtime/'+f+'.json').read_bytes())['elements']:
            if row['type']=='way' and row.get('geometry') and row.get('tags'):ways[row['id']]=row
    for pt in [NORTH,SOUTH,TOPRAK,AYAZ,CANAL,(42.0697503,63.7091857),(42.205987,63.2227457)]:
        frame=geodesy.EnuFrame(*pt)
        roads=[];rings=[]
        for fid,e in ways.items():
            p=np.array([(t['lat'],t['lon']) for t in e['geometry']])
            t=e['tags']
            if np.min(abs(p[:,0]-pt[0]))>.04 or np.min(abs(p[:,1]-pt[1]))>.04:continue
            pts=np.column_stack(frame.geodetic_to_enu(*p.T,0.))
            if np.any(pts[:,:2].min(0)>200.) or np.any(pts[:,:2].max(0)<-200.):continue
            if 'building' in t:rings.append(pts[:,:2])
            if 'highway' not in t:continue
            cls=t['highway']
            w=2 if cls in ('steps','path','footway') else 4 if cls in ('track','service') else 8
            roads.append((str(fid),AVENUE[0][1]._replace(cls=cls,width=w),pts,0.))
        items=displays(pt)
        jobs=plan(pt,roads=roads,rings=rings,items=items)
        print(pt,len(roads),'roads',len(items),'vessels',Counter(j.kind for j in jobs))
        if pt in (TOPRAK,AYAZ):assert any(j.kind=='wall' for j in jobs)
        if pt==CANAL:assert any(j.kind=='canal' for j in jobs)
        if pt[1]>62:assert all(j.kind in ('drift','saxaul') for j in jobs)
        for j in jobs:
            for _,sp,line,_ in roads:
                d=np.diff(line[:,:2],axis=0)
                q=j.c-line[:-1,:2]
                s=np.clip((q*d).sum(1)/np.maximum(.0001,(d*d).sum(1)),0,1)
                assert min(np.linalg.norm(q-s[:,None]*d,axis=1))>sp.width*.5
    print('Mapped corridors clear')
if __name__=='__main__':replay()
