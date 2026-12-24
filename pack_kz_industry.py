"""Rebuild from Overpass extracts in .runtime with the prepared server on disk.
Queries use [out:json][timeout:110]; followed by AREA, query and out geom;
for ways, out center; for kzplant. OSM data © OpenStreetMap contributors, ODbL.
"""
from pathlib import Path
import gzip, json, math, random, sys
from collections import Counter
import numpy as np
from shapely.geometry import Polygon, Point
sys.path.insert(0,'.runtime/server')
import russian, windturbines

AREA='area["ISO3166-1"="KZ"][admin_level=2]->.kz;'
QUERIES={
    'kzworks':'(way(area.kz)[industrial~"oil|refinery|steel|mine|port|terminal|grain|petro|metallurg|elevator"];way(area.kz)[landuse~"^(oil_field|port|quarry|farmyard)$"];way(area.kz)[man_made=pipeline][location~"overground|aboveground|surface"];way(area.kz)[power=substation];);',
    'kzmore':'(way(area.kz)[landuse=industrial][name~"Элеватор|элеватор|шахта|Шахта|разрез|Разрез|порт |порты|НПЗ|нефтеперераб|металлург|зерно|нефтя|вахтов|Вахтов"];way(43.49,51.18,43.64,51.35)[landuse=industrial];way(47.02,51.89,47.12,52.02)[landuse=industrial];way(50.03,72.94,50.1,73.1)[landuse=industrial];);',
    'kzfactory':'(way(area.kz)[landuse=industrial][abandoned=yes];way(area.kz)["abandoned:landuse"=industrial];way(area.kz)[landuse=industrial][industrial~"factory|manufactur|machinery|farm"];way(area.kz)[landuse=industrial][name~"мұнай|диірмен|элеватор|комбинат|зауыт|завод|Элеватор|кеніш|теңіз порты"];way(area.kz)[landuse=residential][name~"Вахтов|вахтов|вахта|Вахта"];);',
    'kzplant':'(nwr(area.kz)[man_made~"^(petroleum_well|oil_derrick|storage_tank|flare|crane|silo|mineshaft|cooling_tower|works)$"];nwr(area.kz)[building~"^(silo|grain_elevator|abandoned|ruins|barn|cowshed)$"];nwr(area.kz)["generator:source"=wind];);',
}

def read(name):
    data=json.loads(Path('.runtime/'+name+'.json').read_bytes())
    if data.get('remark'):raise ValueError(data['remark'])
    return data['elements']

def classify(t,y,x):
    land=t.get('landuse')
    kind=t.get('industrial')
    name=t.get('name','').lower()
    if t.get('abandoned')=='yes' or t.get('abandoned:landuse')=='industrial':return ['ruin']
    if t.get('power')=='substation':return ['grid']
    if land=='farmyard':return ['barn','collective','silos','barn'] if y>48 else ['barn','collective','barn']
    if t.get('resource')=='coal' or 'угольный разрез' in name:return ['coal','coal','headframe'] if land!='quarry' else ['coal']
    if kind=='mine' or 'шахта' in name:return ['headframe','factory','shed']
    if kind in ('steelmaking','steel_mill','metallurgy'):return ['steel','factory','stack','steel','cooling']
    if kind=='port' and x<54 and y<48:return ['crane','containers','shed']
    if x<59 and land=='residential' and ('вахт' in name):return ['camp']
    if kind=='grain_elevator' or 'элеватор' in name or 'астық элеваторы' in name:return ['elevator','silos','barn']
    if (kind=='refinery' and x<60) or 'нефтеперераб' in name or 'мұнай-химия' in name or 'мұнай өңдеу' in name or 'нпз' in name:
        return ['plant','tank','rack','stack','flare','plant','rack']
    if kind=='oil_depot':return ['tank','rack']
    if kind=='oil' and ('нпс' in name or 'база' in name):return ['tank','rack']
    if (kind=='oil' and x<60) or land=='oil_field' or t.get('resource')=='oil':
        return ['jack','rack','jack','rig','tank','jack','flare','rack']
    if land=='industrial' and (kind in ('factory','manufacturing','machinery') or 'завод' in name or 'зауыт' in name):
        return ['factory','shed']
    return []

def build():
    from kzindustry import SIZES
    jobs=[];sites=[]
    ways={e['id']:e for name in list(QUERIES)[:3] for e in read(name)}
    for e in read('kzplant'):
        t=e['tags'];c=e.get('center',e);y,x=c['lat'],c['lon']
        if russian.borders().at(y,x)!='KZ':continue
        if windturbines._active_tags(t) and e['type']=='node':
            if not windturbines.small(t):
                jobs.append([y,round(x+9/(111250*math.cos(math.radians(y))),7),'kiosk',e['id'],0,0])
            continue
        k={'petroleum_well':'jack','oil_derrick':'rig','storage_tank':'tank','cooling_tower':'cooling',
           'flare':'flare','mineshaft':'headframe','silo':'silo'}.get(t.get('man_made'))
        k=k or {'grain_elevator':'elevator','silo':'silo','barn':'barn','cowshed':'collective'}.get(t.get('building'))
        if not k or (k=='jack' and t.get('substance') in ('gas','water','natural_gas')):continue
        if e['type']!='node':sites.append([y,x,k])
        if k not in ('collective','barn'):jobs.append([y,x,k,e['id'],0,0])
    for ident,e in sorted(ways.items()):
        t=e['tags'];ll=np.array([(p['lon'],p['lat']) for p in e['geometry']])
        x,y=ll[0];scale=np.array([111250*math.cos(math.radians(y)),111100])
        xy=(ll-ll[0])*scale
        rng=random.Random(ident)
        def add(p,k,a,l=0):
            lon,lat=ll[0]+p/scale
            if russian.borders().at(lat,lon)=='KZ':
                jobs.append([round(lat,7),round(lon,7),k,ident,round(a,6),round(l,3)])
        if t.get('man_made')=='pipeline':
            if t.get('substance') not in ('hydrocarbons','gas','oil',None) or x>60:continue
            for p,q in zip(xy,xy[1:]):
                d=q-p;L=np.linalg.norm(d)
                if L<2:continue
                n=math.ceil(L/23)
                for j in range(n):add(p+d*((j+.5)/n),'pipe',math.atan2(d[1],d[0]),L/n)
            continue
        kinds=classify(t,y,x)
        if not kinds or len(xy)<4 or not np.array_equal(xy[0],xy[-1]):continue
        poly=Polygon(xy)
        if not poly.is_valid or poly.area<550:continue
        d=max(np.diff(np.array(poly.minimum_rotated_rectangle.exterior.coords),axis=0),key=np.linalg.norm)
        yaw=math.atan2(d[1],d[0])
        small=kinds[0] in ('barn','grid','factory','ruin','camp')
        if kinds[0]=='barn':
            if rng.random()<.38:continue
            rng.shuffle(kinds)
        limit=min(5 if small else 140,max(1,math.ceil(poly.area/(9300 if small else 14500))))
        caps={'grid':1,'coal':12,'headframe':9,'steel':21,'plant':21,'crane':26,'elevator':8}
        limit=min(limit,caps.get(kinds[0],limit))
        occupied=[];bounds=poly.bounds
        for i in range(limit):
            k=kinds[i%len(kinds)]
            if kinds[0]=='jack' and i>=8 and k in ('flare','rig'):k='jack' if i%3 else 'rack'
            r=math.hypot(*SIZES[k][:2])+1
            for j in range(18):
                p=poly.representative_point() if i==j==0 else Point(rng.uniform(bounds[0],bounds[2]),rng.uniform(bounds[1],bounds[3]))
                if not poly.contains(p) or p.distance(poly.exterior)<r:continue
                if any(p.distance(q)<r+R+3 for q,R in occupied):continue
                add(np.array(p.coords[0]),k,yaw);occupied.append((p,r));break
    data=dict(source='© OpenStreetMap contributors • ODbL https://www.openstreetmap.org/copyright',
              jobs=sorted(jobs),sites=sorted(sites))
    path=Path('server/data/kz_industry.bin')
    path.write_bytes(gzip.compress(json.dumps(data,separators=(',',':')).encode(),mtime=0))
    print(len(sites),path.stat().st_size,Counter(r[2] for r in jobs))

if __name__=='__main__':build()
