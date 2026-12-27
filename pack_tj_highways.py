"""OSM © OpenStreetMap contributors, ODbL. Save each Overpass query in .runtime/<key>.json."""
from pathlib import Path
import json,gzip,re,math
from collections import Counter,defaultdict
import numpy as np

QUERIES={
  "tjpasts": '[out:json][timeout:150];area["ISO3166-1"="TJ"][admin_level=2]->.t;(nwr(area.t)[landuse=pasture];nwr(area.t)[farmyard];nwr(area.t)[animal];nwr(area.t)[livestock];nwr(area.t)[landuse=farmyard];nwr(area.t)[name~"кошара|чарогоҳ|чорво|отара|кошар|скот|чӯпон",i];);out center;',
    "tjprotect": "[out:json][timeout:150];area[\"ISO3166-1\"=\"TJ\"][admin_level=2]->.t;(way(area.t)[highway][tunnel];way(area.t)[highway][covered];way(area.t)[man_made~\"avalanche|snow_shed\"];way(area.t)[highway][bridge][highway~\"^(primary|secondary|tertiary|trunk|unclassified)$\"];);out geom;",
    "tjstops": "[out:json][timeout:150];area[\"ISO3166-1\"=\"TJ\"][admin_level=2]->.t;way(area.t)[highway~\"^(motorway|trunk|primary|secondary|tertiary|unclassified|track)$\"]->.r;(node(w.r)[mountain_pass=yes][ele];node(w.r)[natural=saddle][ele];nwr(area.t)[barrier=toll_booth];nwr(area.t)[highway=toll_gantry];nwr(area.t)[tourism=viewpoint];node(area.t)[historic=memorial];node(area.t)[highway~\"^(rest_area|passing_place|services)$\"];nwr(area.t)[barrier=cattle_grid];nwr(area.t)[meadow=pasture];nwr(area.t)[animal_keeping];nwr(area.t)[building~\"^(cowshed|stable|livestock|sheepfold)$\"];node(area.t)[traffic_sign~\"1[.]26|cattle|livestock\"];);out center;",
    "tjmain": "[out:json][timeout:150];area[\"ISO3166-1\"=\"TJ\"][admin_level=2]->.t;(way(area.t)[highway][toll=yes];way(area.t)[highway~\"^(trunk|primary|secondary)$\"][surface];way(area.t)[highway~\"^(trunk|primary|secondary)$\"][smoothness];);out geom;"
}

def pack():
    def load(name):
        d=json.loads(Path('.runtime/'+name+'.json').read_bytes())
        assert 'remark' not in d,d.get('remark')
        return d['elements']
    def line(r):
        return [[p['lat'],p['lon']] for p in r['geometry']]
    cells=defaultdict(list)
    passes=[];galleries=[];tolls=[];tubes=[];ways={}
    for r in load('tjmain'):
        t=r['tags']
        if t.get('toll')=='yes' and t['highway'] in ('trunk','primary','secondary','motorway'):
            tolls.extend(line(r))
        if t.get('smoothness') or t.get('toll')=='yes':
            ways[str(r['id'])]=[t.get('smoothness',''),t.get('toll')=='yes']
    tolls=np.asarray(tolls)
    for r in load('tjprotect'):
        t=r['tags']
        points=line(r)
        if t.get('tunnel')=='avalanche_protector' or t.get('covered')=='avalanche_protector':
            galleries.append(points)
        elif t.get('tunnel')=='yes' and t.get('ref')=='РБ01':
            length=np.linalg.norm(np.diff(points,axis=0)*[111100,86900],axis=1).sum()
            # The short covered sections on the Anzob approaches are tagged tunnel=yes.
            if 38.91<points[0][0]<39.14 and length<500:
                galleries.append(points)
            elif r['id'] in (32695421,32695629,296761295):
                for p in (points[0],points[-1]):tubes.append([*p,{32695421:0,32695629:1,296761295:2}[r['id']]])
    plazas=[]
    pasture=[r for r in load('tjpasts') if re.search('қӯтан|shepherd|corral|livestock|sheep|чарогоҳ|кошар|чорво',r['tags'].get('name',''),re.I)]
    for r in sorted(load('tjstops')+pasture,key=lambda e:e['type']=='node'):
        p=r.get('center',r);y,x=p['lat'],p['lon'];t=r['tags'];seed=r['id']
        if t.get('barrier')=='toll_booth' or t.get('highway')=='toll_gantry':
            if np.min(np.linalg.norm((tolls-[y,x])*[111100,86900],axis=1))>35:continue
            if any(math.hypot((y-a)*111100,(x-b)*86900)<110 for a,b in plazas):continue
            plazas.append((y,x))
            kind='toll'
        elif 'ele' in t and (t.get('mountain_pass')=='yes' or t.get('natural')=='saddle'):
            h=round(float(t['ele']))
            if not 1500<=h<5200:continue
            name=t.get('name:tg') or t.get('name','')
            name=re.sub(r'^(перевал|ағбаи|гузаргоҳи) +','',name,flags=re.I)
            if not re.search('[А-Яа-я]',name):name=''
            label=('АҒБАИ '+name.upper()).strip() if name else 'АҒБА'
            if seed==1813617910:label='ҲУШАНГ • АК-БАЙТАЛ'
            seed=len(passes);passes.append([label,h]);kind='pass'
        elif t.get('tourism')=='viewpoint':kind='lookout'
        elif t.get('historic')=='memorial':kind='memorial'
        elif 'highway' in t:kind='bay'
        else:kind='herd'
        cells[f'{int(y*100)}:{int(x*100)}'].append([kind,y,x,seed])
    print(Counter(row[0] for rows in cells.values() for row in rows),len(galleries),len(ways),tubes)
    assert 0<len(passes)<=56 and len(tubes)==6 and len(galleries)
    result=dict(passes=passes,galleries=galleries,cells=cells,tubes=tubes,ways=ways)
    Path('server/data/tj_highways.bin').write_bytes(gzip.compress(json.dumps(result,separators=(',',':')).encode(),mtime=0))

if __name__=='__main__':pack()
