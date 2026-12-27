"""Exercise OSM alignments from pack_uz_guides.py on a flat reference terrain."""
from check_kghighways import geodesy,roads,box,np
import uzhighways as h
import json
from pathlib import Path
from collections import Counter
from shapely.geometry import LineString,Point
from shapely.strtree import STRtree

def validate():
    ways=[w for w in json.loads(Path('.runtime/uzways.json').read_bytes())['elements']
          if h.data()['ways'].get(str(w['id']),[''])[0] in ('A380','A373') and not w['tags'].get('tunnel')]
    tree=STRtree([LineString([(p['lon'],p['lat']) for p in w['geometry']]) for w in ways])
    counts=Counter();seen=set()
    for k,y,x,key in [r for group in h.data()['cells'].values() for r in group]+[('gallery',*p[0],0) for p in h.data()['galleries']]:
        f=geodesy.EnuFrame(y,x)
        rows=[]
        for i in tree.query(Point(x,y).buffer(.003)):
            way=ways[i];t=way['tags'];a=np.array([[p['lat'],p['lon']] for p in way['geometry']])
            p=np.column_stack(f.geodetic_to_enu(*a.T,0.))
            one=t.get('oneway') in ('yes','-1')
            sp=roads.Spec(9.6 if one else 8.,'paved',False,t['highway'],one,dir=-1 if t.get('oneway')=='-1' else 1,mountain=x>70)
            rows.append((str(way['id']),sp,p,0.))
        def ground(pts):return np.full(len(pts),2268. if x>70 else 115.)
        pads=h.surfaces(f,box,rows,[],[],[],[],ground,None)
        jobs=h.plan(f,box,rows,[],[],[],[],pads,[],[],ground)
        kinds={j.kind for j in jobs}
        if pads:kinds.add('pull-off')
        for kind in sorted(kinds):
            counts[kind]+=1
            if kind not in seen:
                print(kind,y,x)
                seen.add(kind)
    print(counts)
    assert {'fuel','cafe','lorry','parking','gallery','pass','snow'}<=seen
if __name__=='__main__':validate()
