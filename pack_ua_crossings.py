"""Build from an OSM Overpass JSON export of barrier=border_control (44,22,53,41)."""
import sys,json,math
from pathlib import Path
import numpy as np
sys.path.insert(0,'.runtime/server')
import russian,ukraine
def build():
    sites=[]
    nodes=json.loads(Path('.runtime/ua_nodes.json').read_bytes())['elements']
    for obj in sorted(nodes,key=lambda x:('name' not in x['tags'],x['id'])):
        y,x=obj['lat'],obj['lon']
        if russian.country(y,x)!='UA':continue
        tags=obj['tags']
        if tags.get('access')=='private' or tags.get('motor_vehicle')=='no' or 'railway' in tags:continue
        scale=np.array([111.,111*math.cos(math.radians(y))])
        if any(np.linalg.norm((np.array(site[:2])-[y,x])*scale)<1.35 for site in sites):continue
        a=np.arange(24)*math.pi/12
        offsets=np.outer([.06,.12,.25,.5,.8,1.2,1.8,2.6,4],np.ones(24)).reshape(-1,1)*np.tile(np.c_[np.sin(a),np.cos(a)],(9,1))
        codes=russian.borders().codes_at(offsets/scale+[y,x])
        cc=next((c for c in codes if c in ukraine.NEIGHBOURS),None)
        if cc:sites.append([y,x,cc,obj['id']])
    print({cc:sum(site[2]==cc for site in sites) for cc in ukraine.NEIGHBOURS})
    Path('server/data/ua_crossings.json').write_text(json.dumps(sites,indent=1)+'\n')
if __name__=='__main__':build()
