"""Pack Kazakhstan OSM extracts in .runtime. Overpass queries after [out:json]:
area["ISO3166-1"="KZ"][admin_level=2]->.kz;
kzfaith: (nwr(area.kz)[amenity=place_of_worship];nwr(area.kz)[building~"^(mosque|mausoleum|church|cathedral|chapel)$"];nwr(area.kz)[tomb=mausoleum];nwr(area.kz)[historic=mausoleum];nwr(area.kz)[amenity=community_centre];);out center;
kzhall: (nwr(area.kz)[building][name~"үйі|сарайы|[Кк]ультуры|[Кк]луб|кесене|[Мм]авзолей|[Мм]азар"];);out center;
kzmem: (nwr(area.kz)[historic~"^(memorial|monument)$"];);out center;
kzcem: way(area.kz)[landuse=cemetery][religion=muslim];out geom;
"""
import json,sys,gzip,math
from pathlib import Path
from collections import Counter,defaultdict
import numpy as np
from shapely.geometry import Polygon
from shapely import contains_xy
sys.path.insert(0,'.runtime/server')
import russian
special={'w117854803':'yasawi','w240860325':'hazrat','w50648292':'ascension','r18901938':'grand'}
def read(f):
    return json.loads(Path('.runtime/'+f+'.json').read_bytes())['elements']
def build():
    sites={};cells=defaultdict(list);counts=Counter()
    for file in ('kzfaith','kzhall','kzmem'):
        for e in read(file):
            p=e.get('center',e);y,x=p['lat'],p['lon']
            if russian.borders().at(y,x)!='KZ':continue
            t=e['tags'];key=e['type'][0]+str(e['id'])
            if t.get('ruins')=='yes' or t.get('building') in ('construction','ruins','no'):continue
            b=t.get('building');name=t.get('name','').lower()
            if file=='kzmem':
                if b or t.get('memorial') in ('plaque','bust','statue','vehicle','grave','sculpture'):continue
                if t.get('memorial')=='war_memorial' or any(v in name for v in ('войн','побед','жеңіс','1941','1945','соғыс','вов','павшим')):kind='war'
                elif t.get('memorial') in ('obelisk','stele') or (t.get('historic')=='monument' and e['id']%5==0):kind='stele'
                else:continue
                cells[f'{int(y*100)}:{int(x*100)}'].append([kind,y,x,e['id']])
                counts[kind]+=1
                continue
            if not b and key[0]!='n':continue
            if key in special:kind=special[key]
            elif b=='mausoleum' or t.get('tomb')=='mausoleum' or t.get('historic')=='mausoleum' or any(v in name for v in ('кесене','мавзолей')):kind='tomb'
            elif t.get('denomination') in ('orthodox','russian_orthodox','eastern_orthodox') and t.get('religion','christian')=='christian':kind='orthodox'
            elif b=='mosque' or t.get('religion')=='muslim' and t.get('amenity')=='place_of_worship':kind='mosque'
            elif any(v in name for v in ('мәдениет үй','мәдениет сарай','дом культуры','дворец культуры','сельский клуб','ауыл клуб','клуб ауыл')):kind='hall'
            else:continue
            sites[key]=[y,x,kind,key]
    for e in read('kzcem'):
        if e['nodes'][0]!=e['nodes'][-1] or e['tags'].get('disused')=='yes':continue
        pts=np.array([[p['lon'],p['lat']] for p in e['geometry']])
        x,y=pts[0]
        if russian.borders().at(y,x)!='KZ':continue
        scale=np.array([111250*math.cos(math.radians(y)),111100])
        poly=Polygon((pts-pts[0])*scale).buffer(-4.)
        if poly.is_empty:continue
        l,b,r,t=poly.bounds
        gap=max(8.,math.sqrt((r-l)*(t-b)/105))
        X,Y=np.meshgrid(np.arange(l+2,r,gap),np.arange(b+2,t,gap*.88))
        ok=contains_xy(poly,X,Y)
        for i,(xx,yy) in enumerate(zip(X[ok],Y[ok])):
            lon,lat=pts[0]+[xx,yy]/scale
            cells[f'{int(lat*100)}:{int(lon*100)}'].append(['plot',round(lat,7),round(lon,7),int((e['id']+i*109)%10007)])
            counts['plot']+=1
    # Turkistan Museum, OSM way 117854745 in the archaeological park.
    sites['w117854745']=[43.2990265,68.2738903,'silk','w117854745']
    counts.update(row[2] for row in sites.values())
    print(counts)
    data=dict(source='© OpenStreetMap contributors, ODbL https://www.openstreetmap.org/copyright',sites=sorted(sites.values()),cells={k:json.dumps(v,separators=(',',':')) for k,v in cells.items()})
    Path('server/data/kz_culture.bin').write_bytes(gzip.compress(json.dumps(data,separators=(',',':')).encode(),mtime=0))
if __name__=='__main__':build()
