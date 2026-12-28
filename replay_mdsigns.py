"""Replay mapped OSM road geometry with flat elevations and representative road widths."""
from check_md_signs import *
import json,collections

def replay(td):
    idx=collections.defaultdict(list)
    for r in json.loads(Path('.runtime/mdrawways.json').read_bytes()):
        t=r['tags'];cls=t['highway']
        if cls.endswith('_link'):continue
        path=np.array([(p['lat'],p['lon']) for p in r['geometry']])
        lo,hi=path.min(0),path.max(0)
        for i in range(int((lo[0]-.004)*100),int((hi[0]+.004)*100)+1):
            for j in range(int((lo[1]-.006)*100),int((hi[1]+.006)*100)+1):
                idx[i,j].append((r['id'],path,t))
    count=collections.Counter()
    for y,x,dy,dx,ref,intl,n,km in md.data()['guides']:
        a=centered(y,x)
        if not md.interior(a,box):continue
        rows=[]
        for i,path,t in idx[int(y*100),int(x*100)]:
            xy=np.column_stack(a.geodetic_to_enu(*path.T,0.));xy[:,2]=0.
            one=t.get('oneway') in ('yes','1','-1') or t.get('junction')=='roundabout'
            w=3.5*int(t['lanes']) if t.get('lanes','').isdigit() else 7.
            rows.append((str(i),signroads.Spec(w,t['highway'],one,(-1 if t.get('oneway')=='-1' else 1) if one else 0),xy,w))
        local=md.profile(p,y,x)
        key=guides.panel(0,[n],[ref]+intl[:2],str(km)+' km','road',td,'/test',local)[0]
        mesh,faces=scene(a,{},td,roads=rows)
        if key in faces:
            flag='east' if local.style.get('east') else ref[0]
            if count[flag]<2 or n in ('CHIȘINĂU','TIRASPOL') and km==10:print(y,x,ref,intl,n,km)
            count[flag]+=1
            if mesh[0][:,2].max()>6:count['overhead']+=1
    print(count)
    assert min(count[k] for k in ('M','R','G','L','east','overhead'))>0
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as td:replay(td)
