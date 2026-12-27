"""Build compact Uzbekistan land-cover lookups from OSM. Save PREFIX + each query under .runtime/<key>.json.
The industrial exclusions use the uzindustrial response from pack_uz_industry.py.
"""
from collections import defaultdict,Counter
from pathlib import Path
import base64,gzip,json
import numpy as np
from PIL import Image,ImageDraw
PREFIX='[out:json][timeout:210];area["ISO3166-1"="UZ"][admin_level=2]->.t;'
QUERIES={
  "uzwater91": "(way(area.t)[waterway=river];way(area.t)[waterway=canal][usage=irrigation];way(area.t)[waterway=canal][name];);out tags geom;",
  "uzgreen91": "(way(area.t)[leisure=park];way(area.t)[landuse=vineyard];way(area.t)[landuse=orchard][trees];way(area.t)[landuse=farmland][crop];way(area.t)[natural~\"^(salt_flat|bare_rock|scree)$\"];way(area.t)[natural=wetland][wetland=saltmarsh];way(area.t)[landuse=salt_pond];way(area.t)[genus~\"Juniperus|juniper\",i];);out tags geom;"
}

def encode(features):
    # Sparse 256-cell tiles avoid allocating a country-sized raster. Store sorted
    # row transitions, including the off transition on the right of each tile.
    tiles=defaultdict(list)
    def pieces():
        for p,w in features:
            if not w:yield p,w
            else:
                for i in range(0,len(p)-1,40):yield p[i:i+41],w
    for points,width in pieces():
        p=np.rint((np.asarray(points)-[55.,36.])*[5000,6400]).astype(int)
        i,j=np.maximum(0,(p.min(0)-width)//256)
        I,J=np.minimum((375,250),(p.max(0)+width)//256)
        if (I-i+1)*(J-j+1)>1600:raise ValueError('Check feature bounds')
        for a in range(i,I+1):
            for b in range(j,J+1):tiles[a,b].append((p,width))
    parts=[]
    for (x,y),shapes in tiles.items():
        img=Image.new('1',(256,256))
        draw=ImageDraw.Draw(img)
        for p,w in shapes:
            xy=(p-[x*256,y*256]).ravel().tolist()
            if w:draw.line(xy,1,w)
            else:draw.polygon(xy,1)
        r,c=np.nonzero(np.diff(np.asarray(img),axis=1,prepend=False,append=False))
        if len(r):parts.append((r+256*y)*100000+c+256*x)
    keys=np.sort(np.concatenate(parts)) if parts else np.empty(0,int)
    deltas=np.diff(keys,prepend=0)
    assert np.all((deltas>=0)&(deltas<2**32))
    return base64.b64encode(deltas.astype('<u4').tobytes()).decode('ascii')

def pack():
    layers=defaultdict(list)
    vineyards=[]
    stamps={}
    for key in (*QUERIES,'uzindustrial'):
        raw=json.loads(Path('.runtime/'+key+'.json').read_bytes())
        if raw.get('remark') or not raw.get('elements'):raise ValueError(key)
        stamps[key]=raw['osm3s']['timestamp_osm_base']
        for r in raw['elements']:
            t=r['tags']
            p=[(a['lon'],a['lat']) for a in r.get('geometry',())]
            if len(p)<2:continue
            if key=='uzwater91':
                if t.get('intermittent')=='yes' or t.get('tunnel','no')!='no' or t.get('covered')=='yes':continue
                wide=t['waterway']=='river'
                layers['wet'].append((p,11 if wide else 5))
                layers['channel'].append((p,3 if wide else 1))
                continue
            if len(p)<4 or p[0]!=p[-1]:continue
            land=t.get('landuse');crop=t.get('crop','').lower()
            if key=='uzindustrial':
                if land not in ('industrial','farmyard','quarry') and t.get('power') not in ('plant','substation'):continue
                k='works'
            elif t.get('leisure')=='park':k='park'
            elif t.get('natural') in ('bare_rock','scree'):k='rock'
            elif 'juniper' in t.get('genus','').lower():k='juniper'
            elif t.get('wetland')=='saltmarsh' or land=='salt_pond':k='saline'
            elif land=='vineyard' or crop=='grape':
                k='grape';vineyards.append([r['id'],p])
            elif land=='orchard':k='fruit'
            elif crop in ('хлопок','cotton','paxta'):k='cotton'
            elif crop:k='other'
            else:continue
            layers[k].append((p,0))
    counts=Counter({k:len(v) for k,v in layers.items()})
    out=dict(source='© OpenStreetMap contributors, ODbL 1.0 https://www.openstreetmap.org/copyright',
             stamps=stamps,counts=counts,vineyards=vineyards,layers={k:encode(v) for k,v in layers.items()})
    path=Path('server/data/uz_land.bin')
    path.write_bytes(gzip.compress(json.dumps(out,separators=(',',':')).encode(),mtime=0))
    print(counts,path.stat().st_size)
if __name__=='__main__':pack()
