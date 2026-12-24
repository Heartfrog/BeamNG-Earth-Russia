"""Offline OSM inputs (Overpass JSON in .runtime, [out:json]).
azoil: area["ISO3166-1"="AZ"][admin_level=2]->.az;(nwr(area.az)["man_made"~"^(petroleum_well|oil_derrick|storage_tank|gasometer|flare|chimney|crane)$"];nwr(area.az)["industrial"~"oil|petro|refinery|port|terminal|depot|gas|shipyard"];nwr(area.az)["power"="substation"];nwr(area.az)["seamark:type"="crane"];nwr(area.az)["cargo"="container"];);out center;
azoilland: (way(39.90,49.20,40.66,50.43)["landuse"="industrial"];way(39.90,49.20,40.66,50.43)["man_made"="pipeline"]["location"~"overground|aboveground|surface"];way(39.90,49.20,40.66,50.43)["industrial"~"port|oil|refinery"];way(39.90,49.20,40.66,50.43)["harbour"="yes"];way(39.90,49.20,40.66,50.43)["landuse"="port"];way(39.90,49.20,40.66,50.43)["seamark:type"="harbour"];);out geom;
azgrids: area["ISO3166-1"="AZ"][admin_level=2]->.az;way(area.az)["power"="substation"];out geom;
azoilfield: area["ISO3166-1"="AZ"][admin_level=2]->.az;(way(area.az)["landuse"="oil_field"];rel(area.az)["landuse"="oil_field"];way(area.az)["industrial"="oil_field"];);out geom;
"""
from pathlib import Path
import math,random,json,sys,collections
from shapely.geometry import Polygon,Point,LineString
sys.path.insert(0,'.runtime/server')
import russian

def read(file):
    return json.loads(Path('.runtime/'+file+'.json').read_bytes())['elements']

# Restrict inferred layouts to known industrial parcels. Keep offshore platforms out.
SITES={1079579233:'bibi',1076165657:'refinery',371358613:'refinery',1363840844:'terminal',
       469717928:'terminal',353979497:'port',1092207373:'field',1097373394:'field',
       350401568:'terminal',1093667312:'terminal',1097583944:'terminal',1098050159:'terminal',
       1208895761:'refinery'}
def pack():
    rows=[];tanks=[]
    country=russian.borders()
    for w in read('azgrids'):
        t=w['tags']
        if t.get('building') or t.get('location') in ('indoor','underground') or t.get('substation') in ('minor_distribution','transformer'):continue
        if not w.get('geometry') or len(w['geometry'])<4:continue
        p=w['geometry'][0]
        poly=Polygon([((v['lon']-p['lon'])*85000,(v['lat']-p['lat'])*111100) for v in w['geometry']])
        inner=poly.buffer(-12)
        if inner.is_empty:continue
        point=inner.representative_point()
        y=p['lat']+point.y/111100;x=p['lon']+point.x/85000
        if country.at(y,x)=='AZ':rows.append([round(y,7),round(x,7),'grid',w['id'],0,0])
    for w in read('azoil'):
        t=w['tags'];p=w.get('center',w);y,x=p['lat'],p['lon']
        if country.at(y,x)!='AZ' or t.get('location') in ('underground','underwater','indoor') or t.get('disused')=='yes':continue
        if t.get('man_made')=='storage_tank' and t.get('content','oil') in ('oil','fuel','petroleum','diesel','gasoline') and t.get('substance','oil')=='oil':
            if w['type']=='way':tanks.append([round(y,7),round(x,7),w['id']])

    for w in read('azoilfield')+read('azoilland'):
        key=w['id'];t=w['tags']
        site='field' if t.get('landuse')=='oil_field' else SITES.get(key)
        pipe=t.get('man_made')=='pipeline' and not t.get('bridge') and not t.get('highway') and t.get('location')=='overground'
        if not pipe and not site:continue
        y0=w['geometry'][0]['lat'];x0=w['geometry'][0]['lon'];scale=111300*math.cos(math.radians(y0))
        pts=[((p['lon']-x0)*scale,(p['lat']-y0)*111100) for p in w['geometry']]
        rng=random.Random(key)
        def add(x,y,kind,yaw,length=0):
            lat=y0+y/111100;lon=x0+x/scale
            if country.at(lat,lon)=='AZ':
                rows.append([round(lat,7),round(lon,7),kind,key,round(yaw,5),round(length,3)])
        def spans(line,kind):
            p=list(line.simplify(.35).coords)
            for (x,y),(X,Y) in zip(p,p[1:]):
                L=math.hypot(X-x,Y-y)
                if L<.4:continue
                n=math.ceil(L/12)
                for i in range(n):
                    q=(i+.5)/n
                    add(x+q*(X-x),y+q*(Y-y),kind,math.atan2(Y-y,X-x),L/n)
        if pipe:
            # Discard Caspian causeways and offshore gathering networks.
            if y0>40.34 or key==1170484137:spans(LineString(pts),'pipe')
            continue
        poly=Polygon(pts).buffer(0)
        if poly.is_empty or poly.geom_type!='Polygon':continue
        if site in ('bibi','port','refinery','terminal'):spans(poly.exterior,'fence')
        inner=poly.buffer(-16)
        x,y,X,Y=poly.bounds
        spacing={'field':105,'bibi':49,'port':76,'terminal':95,'refinery':87}[site]
        for i in range(math.ceil((X-x)/spacing)):
            for j in range(math.ceil((Y-y)/spacing)):
                a=x+(i+rng.uniform(.25,.75))*spacing;b=y+(j+rng.uniform(.25,.75))*spacing
                pt=Point(a,b)
                if not inner.contains(pt):continue
                if site=='port':kind='crane' if poly.exterior.distance(pt)<87 and rng.random()<.47 else 'containers'
                elif site in ('field','bibi'):
                    kind=rng.choice(['jack']*10+['rig']*2+['rack']*2+['shed'])
                elif site=='refinery':kind=rng.choice(['plant']*4+['stack','flare','tank','rack','shed'])
                else:kind=rng.choice(['tank']*5+['rack','plant','shed'])
                if kind in ('flare','crane','stack') and any(r[2]==kind and r[3]==key and
                    math.hypot((r[0]-y0)*111100-b,(r[1]-x0)*scale-a)<(175 if kind=='crane' else 320) for r in rows):continue
                add(a,b,kind,.17 if site=='port' else rng.choice((.43,.49,-.37,1.19)))
    data={'source':'© OpenStreetMap contributors, ODbL 1.0 https://www.openstreetmap.org/copyright',
          'jobs':sorted(rows),'tanks':sorted(tanks)}
    Path('server/data/az_industry.json').write_bytes((json.dumps(data,ensure_ascii=False,separators=(',',':'))+'\n').encode())
    print(len(tanks),collections.Counter(r[2] for r in rows))
    print(collections.Counter(r[2] for r in rows if r[3]==1079579233))
if __name__=='__main__':pack()
