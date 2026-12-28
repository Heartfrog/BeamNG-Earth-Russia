"""Build-only. Map input from extract_md_industry.py, © OpenStreetMap contributors, ODbL."""
from collections import Counter
from pathlib import Path
import math,json,gzip,random,sys,re
from shapely import Polygon,LineString,box,Point,STRtree
from shapely.affinity import scale,rotate,translate
sys.path[:0]=['server','.runtime/server']
import moldova,mdindustry

PATTERNS={
 'wine':'winery vats press vats','food':'cannery cases warehouse cases','sugar':'sugar warehouse silos cases',
 'grain':'elevator silos warehouse silos','farm':'machinery barn collective cases',
 'grid':'grid','works':'','warehouse':'','abandoned':'ruin','freight':'freight containers cases',
 'hydro':'hydro intake intake','thermal':'thermal stack grid warehouse','quarry':'crusher limestone limestone limestone',
 'cargo':'crane containers gantry cases containers freight','liquid':'tank tank tank','portgrain':'loader silos loader',
 'tank':'tank','silo':'silo'}
def classify(t,x,y):
    if any(t.get(k) in ('proposed','construction','demolished','razed') for k in ('building','landuse','status','power')):return ''
    if t.get('location') in ('underground','indoor') or t.get('construction') not in ('no',None):return ''
    land=t.get('landuse');b=t.get('building');ind=t.get('industrial');mm=t.get('man_made')
    name=' '.join(t.get(k,'') for k in ('name','name:ro','name:ru','name:en','product')).lower()
    port=45.465<y<45.478 and 28.19<x<28.22
    if t.get('abandoned:building') in ('industrial','warehouse','factory') or t.get('disused:building') in ('industrial','factory','warehouse') or t.get('abandoned:landuse')=='industrial':return 'abandoned'
    if land=='industrial' or b in ('industrial','factory','warehouse') or mm=='works':
        if any(t.get(k)=='yes' for k in ('abandoned','disused','ruins')) or re.search('abandonat|заброш|^fost[au] ',name):return 'abandoned'
    if t.get('power')=='plant':
        if t.get('plant:source')=='hydro':return 'hydro'
        if re.search('грэc|грэс|cet-nord|electrică cu termoficare',name):return 'thermal'
        return ''
    if t.get('power')=='substation' and t.get('substation') not in ('minor_distribution','traction'):return 'grid'
    if t.get('power') or t.get('amenity') or t.get('shop'):return ''
    if land=='quarry' and re.search('limestone|calcar|известняк',str(t.get('resource',''))+name):return 'quarry'
    if mm=='silo' or b=='silo':return 'silo'
    if mm=='storage_tank' and (port or t.get('content') in ('oil','fuel','wine','vegetable_oil')):return 'tank'
    if land=='railway':return 'freight'
    if port and ind=='port':return 'portgrain' if 'cerealiere' in name else 'cargo'
    if port and (ind=='oil' or 'uleiuri vegetale' in name):return 'liquid'
    if t.get('craft')=='winery' or ind=='winery' or b=='winery':return 'wine'
    if land=='farmyard' or b in ('barn','farm_auxiliary','cowshed'):return 'farm'
    if not (land=='industrial' or ind or b in ('factory','manufacture','industrial','warehouse') or mm=='works'):return ''
    if re.search('vinări|vinari|fabrica de vin|vinicol|cram[aă]|wine[rs]|винзавод|винодель|винный завод|комбинат вин',name):return 'wine'
    if re.search('zah[ăa]r|südzucker|сахар',name):return 'sugar'
    if re.search('conserv|canning|canned_food|консерв|sucuri|procesare.*fruct|prelucrare.*fruct',name):return 'food'
    if re.search('elevator|cereal|siloz|элеватор|зерно|grain',name) or ind in ('grain','grain_elevator'):return 'grain'
    if b=='warehouse' or ind=='warehouse':return 'warehouse'
    if ind in ('agriculture','farm'):return 'farm'
    if b in ('industrial','factory','manufacture') or ind in ('factory','workshop') or mm=='works' or (land=='industrial' and not ind):return 'works'
    return ''

def build():
    sites=[];jobs=[];areas=[];rails=[];sidings=[];plots=[]
    rows=json.loads(Path('.runtime/md_industrial.json').read_bytes())
    for key,t,p in rows:
        if t.get('railway')=='rail' and len(p)>1:
            line=LineString(p)
            rails.append(line)
            if t.get('service')=='yard':sidings.append((key,line))
            continue
        x,y=p[0]
        kind=classify(t,x,y)
        if not kind:continue
        if len(p)==1:
            if moldova.zone(y,x):
                sites.append([y,x,kind])
                if kind in ('silo','tank'):jobs.append([y,x,kind,key,0.,0])
            continue
        if len(p)<4 or p[-1]!=p[0]:continue
        poly=Polygon(p,t.get('_holes',()))
        if not poly.is_valid:poly=poly.buffer(0)
        if poly.geom_type!='Polygon' or poly.is_empty:continue
        x,y=poly.centroid.coords[0]
        if not moldova.zone(y,x) and not (kind=='hydro' and any(moldova.zone(v,u) for u,v in p)):continue
        # Buildings are reskinned in place. Only site polygons receive additional equipment.
        if t.get('building') and not t.get('landuse'):
            sites.append([y,x,kind])
            if kind not in ('silo','tank','grid'):continue
        if kind=='grid' and poly.area<3.e-8:continue
        s=poly.simplify(.000003)
        areas.append((kind,key,list(s.exterior.coords),[list(h.coords) for h in s.interiors]))
        plots.append((kind,key,poly))
    railindex=STRtree(rails)
    def add(y,x,kind,key,yaw):
        if moldova.zone(y,x):jobs.append([round(y,7),round(x,7),kind,key,round(yaw,6),0])
    for kind,key,poly in plots:
        x,y=poly.centroid.coords[0];xs=111195*math.cos(math.radians(y))
        if kind in ('tank','silo'):
            add(y,x,kind,key,0);continue
        if not PATTERNS[kind]:continue
        local=scale(translate(poly,-x,-y),xfact=xs,yfact=111195,origin=(0,0))
        corners=list(local.minimum_rotated_rectangle.exterior.coords)
        dx,dy=max(((b[0]-a[0],b[1]-a[1]) for a,b in zip(corners,corners[1:])),key=lambda d:math.hypot(*d))
        yaw=math.atan2(dy,dx)%math.pi
        site=rotate(local,-yaw,origin=(0,0),use_radians=True)
        l,b,R,T=site.bounds
        rng=random.Random(key);used=[]
        pattern=PATTERNS[kind].split()
        if kind=='farm' and site.area<4000:pattern=['machinery','barn']
        if kind=='thermal' and site.area>350000:pattern+=['cooling','stack','cooling']
        if kind=='cargo':pattern*=3
        if kind=='freight' and not any(rails[i].intersects(poly) for i in railindex.query(poly)):continue
        for name in pattern:
            A,B,_=mdindustry.SIZES[name]
            if R-l<2*A or T-b<2*B:continue
            for trial in range(24):
                X,Y=(0.,0.) if not used and not trial else (rng.uniform(l+A,R-A),rng.uniform(b+B,T-B))
                radius=math.hypot(A,B)+.6
                if any(math.hypot(X-U,Y-V)<rad+radius for U,V,rad in used):continue
                if not site.contains(box(X-A,Y-B,X+A,Y+B)):continue
                ex=X*math.cos(yaw)-Y*math.sin(yaw);ny=Y*math.cos(yaw)+X*math.sin(yaw)
                add(y+ny/111195,x+ex/xs,name,key,yaw)
                used.append((X,Y,radius));break
    # Small transshipment pads along the outer tracks of mapped marshalling yards.
    yards=[poly for kind,key,poly in plots if kind in ('freight','works','cargo','warehouse','grain','liquid','portgrain')]
    yard_index=STRtree(yards)
    for key,line in sidings:
        if line.length<.001:continue
        a=line.interpolate(.45,normalized=True);b=line.interpolate(.55,normalized=True)
        p=line.interpolate(.5,normalized=True)
        xs=111195*math.cos(math.radians(p.y))
        yaw=math.atan2((b.y-a.y)*111195,(b.x-a.x)*xs)
        for side in (-1,1):
            x=p.x-side*13*math.sin(yaw)/xs;y=p.y+side*13*math.cos(yaw)/111195
            q=Point(x,y)
            if not any(yards[i].contains(q) for i in yard_index.query(q)):continue
            if railindex.query(q,predicate='dwithin',distance=.000085).size:continue
            add(y,x,'freight' if key%3 else 'cases',key,yaw)
    areas.sort(key=lambda r:Polygon(r[2]).area)
    src='© OpenStreetMap contributors, ODbL 1.0 https://www.openstreetmap.org/copyright via Geofabrik Moldova'
    payload=dict(source=src,sites=sorted(sites),areas=areas,jobs=sorted(jobs))
    Path('server/data/md_industry.bin').write_bytes(gzip.compress(json.dumps(payload,separators=(',',':')).encode(),mtime=0))
    for k in ('areas','sites','jobs'):print(k,len(payload[k]),Counter(r[0 if k=='areas' else 2] for r in payload[k]))
if __name__=='__main__':build()
