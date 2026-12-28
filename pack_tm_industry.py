"""Build the TM site and corridor index using the v100 OSM extract."""
import sys,json,re,math,gzip,random
from collections import Counter
from pathlib import Path
from shapely import Polygon,LineString,box
from shapely.affinity import rotate,scale,translate
sys.path[:0]=['.runtime/osmlib','server','.runtime/server']
import osmium,turkmenistan as tm
PBF='.runtime/tm100.osm.pbf'
PATTERNS={
 'oilfield':'pumpjack pumpjack rack pumpjack tank pumpjack shed',
 'gasfield':'gaswell header gaswell rack gaswell',
 'gas':'gas compressor rack header flare gas rack tank',
 'refinery':'plant rack tank plant flare rack tank stack',
 'depot':'tank tank rack tank', 'compressor':'compressor rack header shed',
 'chemical':'chemical rack plant tank stack shed','workshop':'factory shed',
 'cotton':'cotton bales shed bales machinery','bales':'bales barn bales machinery',
 'textile':'textile shed stack','farm':'collective machinery barn silos barn',
 'pump':'pump','grid':'grid','tank':'tank','gaswell':'gaswell','pumpjack':'pumpjack',
 'flare':'flare','silo':'silo','header':'header'}
def classify(t,x):
    if any(t.get(k) not in (None,'no') for k in ('construction','proposed','abandoned','disused','demolished')):return ''
    if any(t.get(k) in ('construction','proposed','abandoned','disused','demolished') for k in ('building','landuse','status','power')):return ''
    land=t.get('landuse');mm=t.get('man_made');ind=t.get('industrial');b=t.get('building')
    name=' '.join(t.get(k,'') for k in ('name','name:en','name:tk','name:ru','product')).lower()
    if mm=='offshore_platform' or 'platform' in name or t.get('location') in ('offshore','underground','indoor'):return ''
    if t.get('power')=='substation' and t.get('substation') not in ('minor_distribution','traction'):return 'grid'
    if t.get('power') or t.get('shop') or t.get('amenity') or t.get('highway'):return ''
    if t.get('substation')=='compression' or re.search(r'compressor station|kompressor|компрессор',name):return 'compressor'
    if ind=='hydrocarbon_field':
        if 'oil field' in name and x<56:return 'pumpjack'
        if 'gas field' in name:return 'gaswell'
        return ''
    if mm=='flare':return 'flare'
    if mm=='gas_well':return 'gaswell'
    if mm=='petroleum_well':
        if t.get('substance')=='gas':return 'gaswell'
        if t.get('substance')=='oil' or x<56:return 'pumpjack'
        return 'header' # untyped well, use neutral collection equipment
    if mm=='storage_tank' or b=='storage_tank':
        return 'tank' if t.get('substance',t.get('content')) in ('oil','gas','fuel','petroleum','crude_oil','diesel') else ''
    if mm=='silo' or b=='silo':return 'silo'
    if mm=='pumping_station':
        if t.get('substance') in ('oil','gas','sewage','wastewater') or t.get('pumping_station') in ('sewage','wastewater') or ind in ('oil','gas'):return ''
        return 'pump' if t.get('pumping_station') in ('irrigation','water') or t.get('substance')=='water' or 'suw' in name else ''
    if land=='farmyard' or b in ('barn','cowshed','farm_auxiliary'):return 'farm'
    if not (land=='industrial' or mm=='works' or ind or b in ('industrial','factory')):return ''
    if re.search('camp|edarasi|ýaşaýyş|dükan|offices',name):return ''
    if ind=='refinery' or re.search('refinery|nebiti gaýtadan|нефтеперераб',name):return 'refinery'
    if 'bazasy' in name:return 'workshop'
    if re.search('karbam|carbam|himiýa zawody|chemical plant|fertili|ammiak|азот|химзавод',name) or ind in ('chemical','petrochemical') and 'bazasy' not in name:return 'chemical'
    if ind=='textile' or re.search('dokma|egirme|textil|tekstil|текстил',name):return 'textile'
    if 'pagta' in name and re.search('kabul|harman',name):return 'bales'
    if ind in ('cotton','cotton_gin') or re.search('pagta arass|cotton gin|хлопкоочист',name):return 'cotton'
    if ind=='gas':
        if re.search('baş desga|gaz toplumy|processing|газоперераб',name):return 'gas'
        if 'collection' in name:return 'header'
        return 'gasfield' if x>60 or 'käni' in name else 'header'
    if ind=='oil' or 'nebit terminal' in name:
        if re.search('tank farm|terminal|saklamak|nebit önümleri',name):return 'depot'
        if re.search('goturdepe|barsagelmez|oil field',name):return 'oilfield'
        return 'workshop'
    if ind in ('factory','workshop') or b in ('factory','industrial'):return 'workshop'
    return ''

def line_kind(t):
    if t.get('location')=='underground' or any(t.get(k,'no')!='no' for k in ('bridge','tunnel','covered','intermittent','disused','construction','proposed')):return ''
    if t.get('man_made')=='pipeline':
        if t.get('location') in ('overground','surface','overhead') and t.get('substance') in (None,'gas','oil'):return 'gaspipe'
    elif t.get('waterway')=='canal' and (t.get('usage')=='irrigation' or ('width' in t and not t.get('name') and not t.get('usage'))):
        if t.get('lining') in ('no','earth','natural') or t.get('surface') in ('ground','earth'):return ''
        if t.get('name') and not t.get('width'):return ''
        try:w=float(t.get('width','3').rstrip(' m'))
        except ValueError:return ''
        if 1.3<=w<=6:return 'canal' if w<=3.5 else 'widecanal'
    return ''

def metric(y):return 111195*math.cos(math.radians(y))
def build():
    from tmindustry import SIZES
    areas=[];sites=[];jobs=[];flow=[]
    def add(y,x,k,key,yaw=0):
        if tm.zone(y,x):jobs.append([round(y,7),round(x,7),k,key,round(yaw,7),0])
    for f in osmium.FileProcessor(PBF).with_locations().with_filter(osmium.filter.KeyFilter('industrial','landuse','man_made','power','building','waterway','pipeline')):
        if f.is_relation():continue
        key=f.id;t=dict(f.tags)
        if f.is_node():
            y,x=f.lat,f.lon
            k=classify(t,x)
            if k and tm.zone(y,x):
                sites.append([y,x,k])
                if k in ('pumpjack','gaswell','flare','tank','silo','header','pump','compressor'):add(y,x,k,key)
            continue
        if len(f.nodes)<2 or not f.nodes[0].location.valid():continue
        kind=line_kind(t)
        if kind:
            path=LineString([(n.lon,n.lat) for n in f.nodes if n.location.valid()]).simplify(.000003)
            for (x,y),(X,Y) in zip(path.coords,list(path.coords)[1:]):
                dx=(X-x)*metric((y+Y)/2);dy=(Y-y)*111195
                L=math.hypot(dx,dy)
                if L<1:continue
                n=math.ceil(L/150)
                for i in range(n):
                    a=y+(Y-y)*(i+.5)/n;o=x+(X-x)*(i+.5)/n
                    if tm.zone(a,o):flow.append([round(a,7),round(o,7),kind,key,round(math.atan2(dy,dx),7),round(L/n,3)])
            continue
        kind=classify(t,f.nodes[0].lon)
        if not kind or not f.is_closed() or len(f.nodes)<4:continue
        poly=Polygon([(n.lon,n.lat) for n in f.nodes if n.location.valid()])
        if not poly.is_valid:poly=poly.buffer(0)
        if poly.is_empty or poly.geom_type!='Polygon':continue
        x,y=poly.centroid.coords[0]
        if not tm.zone(y,x):continue
        if t.get('building') and not t.get('landuse'):
            sites.append([y,x,kind])
            if kind not in ('tank','silo','pump','grid'):continue
        xs=metric(y)
        local=scale(translate(poly,-x,-y),xfact=xs,yfact=111195,origin=(0,0))
        if local.area<5:continue
        areas.append((kind,key,list(poly.simplify(.000004).exterior.coords)))
        corners=list(local.minimum_rotated_rectangle.exterior.coords)
        dx,dy=max(((X-x0,Y-y0) for (X,Y),(x0,y0) in zip(corners,corners[1:])),key=lambda d:math.hypot(*d))
        yaw=math.atan2(dy,dx)%math.pi
        if kind in ('tank','silo','pump','flare','header'):
            add(y,x,kind,key,yaw);continue
        site=rotate(local,-yaw,origin=(0,0),use_radians=True)
        l,b,R,T=site.bounds
        rng=random.Random(key)
        pattern=PATTERNS[kind].split()
        if kind=='farm' and site.area<3200:pattern=['barn','machinery']
        if kind in ('gasfield','oilfield','gas','refinery','depot','chemical','cotton','farm','compressor'):
            repeat=min(12,int(site.area/82000))
            # A large site has many process trains but few stacks and flare towers.
            pattern+=[k for k in pattern if k not in ('flare','stack','compressor','chemical')]*repeat
        used=[]
        for k in pattern:
            A,B,_=SIZES[k]
            if R-l<2*A or T-b<2*B:continue
            for trial in range(22):
                X,Y=(0.,0.) if not used and not trial else (rng.uniform(l+A,R-A),rng.uniform(b+B,T-B))
                radius=math.hypot(A,B)+1
                if any(math.hypot(X-U,Y-V)<rad+radius for U,V,rad in used):continue
                if not site.contains(box(X-A,Y-B,X+A,Y+B)):continue
                ex=X*math.cos(yaw)-Y*math.sin(yaw);ny=Y*math.cos(yaw)+X*math.sin(yaw)
                add(y+ny/111195,x+ex/xs,k,key,yaw)
                used.append((X,Y,radius));break
    areas.sort(key=lambda r:Polygon(r[2]).area)
    src='© OpenStreetMap contributors, ODbL 1.0 https://www.openstreetmap.org/copyright via Geofabrik'
    out=dict(source=src,areas=areas,sites=sorted(sites),jobs=sorted(jobs),flow=sorted(flow))
    Path('server/data/tm_industry.bin').write_bytes(gzip.compress(json.dumps(out,separators=(',',':')).encode(),mtime=0))
    for name in ('areas','sites','jobs','flow'):
        print(name,len(out[name]),Counter(r[0 if name=='areas' else 2] for r in out[name]))
if __name__=='__main__':build()
