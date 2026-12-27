"""Build the offline Uzbek index from public OSM. Save PREFIX + each query in .runtime/<key>.json."""
from pathlib import Path
import math,random,re,sys,gzip,json
from collections import Counter
from shapely import Polygon,LineString,box
from shapely.affinity import rotate,scale,translate
sys.path[:0]=['server','.runtime/server']
import russian
PREFIX='[out:json][timeout:210];area["ISO3166-1"="UZ"][admin_level=2]->.t;'
QUERIES={
  "uzindustrial": "(way(area.t)[landuse~\"^(industrial|quarry|farmyard)$\"];way(area.t)[man_made~\"^(works|mineshaft|pumping_station|petroleum_well|gas_well|silo|storage_tank)$\"];way(area.t)[power~\"^(plant|substation)$\"];way(area.t)[building~\"^(silo|cowshed|barn|farm_auxiliary)$\"];);out geom;",
  "uzplants": "(node(area.t)[man_made~\"^(works|mineshaft|pumping_station|petroleum_well|gas_well|silo|storage_tank)$\"];node(area.t)[power~\"^(plant|substation)$\"];relation(area.t)[power=plant];relation(area.t)[landuse~\"^(industrial|quarry|farmyard)$\"];nwr(area.t)[industrial~\"gas|oil|mine|cement|cotton|textile|quarry|refinery\"];nwr(area.t)[name~\"paxta toza|пахта тоз|хлопкоочист|хлопкозавод|цемент|sement zavod|насосная станция|nasos stans|gas processing|gazni qayta|neftni qayta|ипак фабрик|ipak fabrik|silk mill|to.qimachilik|элеватор|Muruntau|Мурунтау|Muruntov\",i];);out center;",
  "uzflow": "(way(area.t)[man_made=pipeline][substance~\"gas|oil\"];way(area.t)[waterway=canal][usage=irrigation];way(area.t)[waterway=canal][name][width];way(area.t)[waterway=canal][lining];way(area.t)[waterway=canal][surface=concrete];);out geom;"
}
SOURCE='© OpenStreetMap contributors, ODbL 1.0 https://www.openstreetmap.org/copyright'

def classify(t):
    if any(t.get(k) not in (None,'no') for k in ('construction','proposed','abandoned','disused')):return ''
    if any(t.get(k) in ('construction','proposed','abandoned','disused') for k in ('landuse','power','building','status')):return ''
    name=' '.join(t.get(k,'') for k in ('name','name:en','name:ru','name:uz','product','industrial')).lower()
    land=t.get('landuse');mm=t.get('man_made');ind=t.get('industrial');power=t.get('power')
    if power=='plant':
        source=t.get('plant:source','').split(';')
        if 'solar' in source:return 'solar'
        if set(source)&{'coal','gas','oil'}:return 'thermal'
        return ''
    if power=='substation':
        return 'grid' if t.get('location')!='indoor' and t.get('substation') not in ('minor_distribution','traction') else ''
    if power or t.get('amenity') or t.get('shop') or t.get('highway'):return ''
    if land=='quarry':return 'gold' if t.get('resource')=='gold' else 'pit'
    if mm=='mineshaft' or ind=='mine':return 'mine'
    if mm=='petroleum_well':return 'gaswell' if t.get('substance')=='gas' else 'pumpjack'
    if mm=='gas_well':return 'gaswell'
    if mm=='storage_tank':return 'tank' if t.get('substance') in ('oil','gas','petroleum','diesel','crude_oil') else ''
    if mm=='silo' or t.get('building')=='silo':return 'silo'
    if mm=='pumping_station':
        if t.get('pumping_station') in ('sewage','wastewater','gas','oil') or t.get('substance') in ('sewage','wastewater','gas','oil'):return ''
        if t.get('pumping_station') in ('water','irrigation') or t.get('substance')=='water' or re.search('suv|irrigation|nasos|насос',name):return 'pump'
        return ''
    if not (land in ('industrial','farmyard') or mm=='works' or ind or t.get('building') in
            ('industrial','factory','manufacture','farm_auxiliary','barn','cowshed')):return ''
    if ind=='refinery' or re.search('neftni qayta|нефтеперераб|oil refinery',name):return 'refinery'
    if re.search('gazni qayta|gaz[ -](kimyo|ximiya)|gas chemical|gas processing|газоперераб',name):return 'gas'
    if ind=='gas':return 'gaswell'
    if ind=='oil' or re.search('nefte? ?baza|нефтебаз',name):return 'depot'
    if re.search('цемент|sement|cement',name) and not re.search('блок|песок|магаз|строй матер|склад',name):return 'cement'
    if re.search('cotton_gin|paxta (?:toza|taza|zavod)|paxtasanoat|пахта (?:тоз|завод)|хлопкоочист|хлопко?завод',name):return 'cotton'
    if re.search('paxta (?:qabul|tayyor)|пахта қабул|хлопкопри',name):return 'bales'
    if re.search('ipak|ипак|ш[её]лко|silk',name):return 'silk'
    if re.search('textil|tekstil|текстил|to.qimachilik|тўқимачилик|weaving|spinning',name):return 'textile'
    if re.search('элеватор|elevator|don[ -]mahsulot|grain silo|ғалла',name):return 'grain'
    if land=='farmyard' or t.get('building') in ('barn','cowshed','farm_auxiliary'):return 'farm'
    return ''

PATTERNS={
 'farm':'collective machinery barn silos barn machinery','cotton':'cotton bales barn bales machinery',
 'bales':'bales barn bales','textile':'textile shed stack','silk':'silk barn','grain':'elevator silos barn silos',
 'pump':'pump','gas':'gas plant rack flare gas tank rack stack','gaswell':'gaswell',
 'refinery':'plant rack tank tank flare plant rack tank stack','depot':'tank tank tank rack',
 'pumpjack':'pumpjack','silo':'silo','tank':'tank','mine':'headframe crusher heap',
 'gold':'pit truck crusher heap truck heap','pit':'pit crusher heap truck',
 'cement':'cement silos stack heap','thermal':'thermal cooling cooling grid stack factory',
 'grid':'grid','solar':'solar'}
def inside(y,x):return russian.borders().at(y,x)=='UZ'
def metric(y):return 111195*math.cos(math.radians(y))

def build():
    from uzindustry import SIZES
    datasets={}
    for k in QUERIES:
        d=json.loads(Path('.runtime/'+k+'.json').read_bytes())
        if d.get('remark'):raise ValueError(d['remark'])
        datasets[k]=d['elements']
    areas=[];sites=[];jobs=[];flow=[];seen=set()
    def add(y,x,k,key,yaw):
        if inside(y,x):jobs.append([round(y,7),round(x,7),k,key,round(yaw,6),0])
    for r in datasets['uzindustrial']+datasets['uzplants']:
        key=r['id'];t=r['tags'];kind=classify(t)
        if not kind or (r['type'],key) in seen:continue
        seen.add((r['type'],key))
        if 'geometry' not in r:
            p=r.get('center',r);y,x=p['lat'],p['lon']
            if not inside(y,x):continue
            sites.append([y,x,kind])
            if r['type']=='node' and kind in ('silo','pump','pumpjack','gaswell','mine','tank','cotton','silk','textile'):
                add(y,x,PATTERNS[kind].split()[0],key,0.)
            continue
        xy=[(p['lon'],p['lat']) for p in r['geometry']]
        if len(xy)<4 or xy[0]!=xy[-1]:continue
        poly=Polygon(xy)
        if not poly.is_valid:poly=poly.buffer(0)
        if poly.is_empty or poly.geom_type!='Polygon':continue
        x,y=poly.centroid.coords[0]
        if not inside(y,x):continue
        if t.get('building') and not t.get('landuse'):
            sites.append([y,x,kind]);continue
        xs=metric(y)
        local=scale(translate(poly,-x,-y),xfact=xs,yfact=111195,origin=(0,0))
        if local.area<25:continue
        if kind not in ('pit','gold','solar','grid'):
            areas.append([kind,key,[[round(a,7),round(b,7)] for a,b in poly.exterior.coords]])
        rect=list(local.minimum_rotated_rectangle.exterior.coords)
        dx,dy=max([(a-c,b-d) for (a,b),(c,d) in zip(rect,rect[1:])],key=lambda d:math.hypot(*d))
        yaw=0. if kind=='solar' else math.atan2(dy,dx)
        site=rotate(local,-yaw,origin=(0,0),use_radians=True)
        l,b,R,T=site.bounds
        if kind=='solar':
            # East-west rows, consistently spaced even where a solar field crosses tiles.
            A,B,_=SIZES['solar']
            for i in range(math.ceil((l+A)/46),math.floor((R-A)/46)+1):
                for j in range(math.ceil((b+B)/46),math.floor((T-B)/46)+1):
                    X,Y=i*46,j*46
                    if site.contains(box(X-A,Y-B,X+A,Y+B)):add(y+Y/111195,x+X/xs,'solar',key,0.)
            continue
        rng=random.Random(key)
        pattern=PATTERNS[kind].split()
        if kind=='farm' and site.area<3200:pattern=['barn','machinery']
        if kind in ('pit','gold') and site.area<24000:pattern=['heap','crusher']
        if kind in ('gold','pit') and site.area>150000:
            pattern+=['pit','heap','truck','heap']*min(32,int(site.area/150000))
        if kind in ('gas','refinery','depot') and site.area>75000:
            pattern+=pattern[:3]*min(10,int(site.area/85000))
        used=[]
        for k in pattern:
            A,B,_=SIZES[k]
            if R-l<2*A or T-b<2*B:continue
            for trial in range(18):
                X,Y=(0.,0.) if not used and not trial else (rng.uniform(l+A,R-A),rng.uniform(b+B,T-B))
                radius=math.hypot(A,B)+1
                if any(math.hypot(X-U,Y-V)<rad+radius for U,V,rad in used):continue
                if not site.contains(box(X-A,Y-B,X+A,Y+B)):continue
                ex=X*math.cos(yaw)-Y*math.sin(yaw);ny=Y*math.cos(yaw)+X*math.sin(yaw)
                add(y+ny/111195,x+ex/xs,k,key,yaw)
                used.append((X,Y,radius));break
    for r in datasets['uzflow']:
        t=r['tags']
        if t.get('tunnel') or t.get('covered')=='yes' or t.get('bridge') or t.get('intermittent')=='yes':continue
        if t.get('waterway')=='canal':
            if t.get('usage')!='irrigation' and t.get('lining')!='concrete' and t.get('surface')!='concrete':continue
            if t.get('lining') in ('no','earth','natural') or t.get('surface') in ('earth','ground'):continue
            # Avoid putting a small flume down the middle of a named main canal.
            if 'width' not in t and t.get('name') and 'concrete' not in (t.get('lining'),t.get('surface')):continue
            if re.search('kollektor|коллектор|coolant|collector',t.get('name',''),re.I):continue
            try:w=float(t.get('width','3').lower().rstrip(' m'))
            except ValueError:continue
            if not 1.3<=w<=6:continue
            kind='canal' if w<=3.5 else 'widecanal'
        elif t.get('substance')=='gas' and t.get('location') in ('overhead','overground'):kind='gaspipe'
        else:continue
        path=LineString([(p['lon'],p['lat']) for p in r['geometry']]).simplify(.000005)
        for (x,y),(X,Y) in zip(path.coords,list(path.coords)[1:]):
            L=math.hypot((Y-y)*111195,(X-x)*metric((y+Y)/2))
            if L<1:continue
            n=math.ceil(L/180)
            for i in range(n):
                a=y+(Y-y)*(i+.5)/n;o=x+(X-x)*(i+.5)/n
                if inside(a,o):flow.append([round(a,7),round(o,7),kind,r['id'],round(math.atan2((Y-y)*111195,(X-x)*metric(a)),6),round(L/n,3)])
    out=dict(source=SOURCE,date=d['osm3s']['timestamp_osm_base'],areas=areas,sites=sorted(sites),jobs=sorted(jobs),flow=sorted(flow))
    Path('server/data/uz_industry.bin').write_bytes(gzip.compress(json.dumps(out,separators=(',',':')).encode(),mtime=0))
    for name in ('areas','sites','jobs','flow'):
        print(name,len(out[name]),Counter(r[0 if name=='areas' else 2] for r in out[name]))
if __name__=='__main__':build()
