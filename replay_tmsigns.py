"""Optional geometry replay. Needs .runtime/tmrawways.json from extract_tm_guides.py."""
from check_tmsigns import *
import json

def check(td):
    roads=[]
    for r in json.loads(Path('.runtime/tmrawways.json').read_bytes()):
        if r['tags']['highway']!='motorway':continue
        path=np.array([(p['lat'],p['lon']) for p in r['geometry']])
        roads.append((r['id'],path,path.min(0),path.max(0)))
    count=overhead=0
    for y,x,dy,dx,ref,intl,name,km in tm.data()['guides']:
        if ref:continue
        f=centered(y,x)
        rows=[]
        for i,path,lo,hi in roads:
            if not (lo[0]-.004<y<hi[0]+.004 and lo[1]-.006<x<hi[1]+.006):continue
            xy=np.column_stack(f.geodetic_to_enu(*path.T,0.))
            xy[:,2]=0
            rows.append((str(i),signroads.Spec(11.25,'motorway',True,1),xy,11.25))
        key=guides.panel(0,[name],[],str(km)+' km','freeway',td,'/test',guides.PROFILES['TM'])[0]
        mesh,faces=scene(f,{},td,roads=rows)
        if key in faces:
            count+=1
            if mesh[0][:,2].max()>6:overhead+=1
        else:print('Skipped',y,x,name,km)
    print('Mapped motorway approaches',count,'gantries',overhead)
    assert count==overhead==sum(not r[4] for r in tm.data()['guides'])

if __name__=='__main__':
    with tempfile.TemporaryDirectory() as td:check(td)
