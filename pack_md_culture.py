"""Pack OSM ways and points from Geofabrik Moldova. © OpenStreetMap contributors, ODbL.
Rebuild with pyosmium and Shapely. No network access required.
"""
import sys,json,math,zlib
from pathlib import Path
from collections import Counter
from shapely.geometry import Polygon
SPECIAL={218347979:'curchi',218347976:'winter',84193388:'george',84193424:'dormition',
         897536665:'hincu',897606389:'summer',897606396:'winter'}
WINGS={84193336,84193339,84193385,218348008,218348015,218348002,897606398,897606399}
ORTHODOX={'orthodox','russian_orthodox','romanian_orthodox','greek_orthodox','eastern_orthodox'}

def extract(path):
    import osmium
    features=[]
    for f in osmium.FileProcessor(path).with_locations().with_filter(osmium.filter.KeyFilter(
        'building','historic','name','amenity','religion','denomination','landuse','man_made')):
        if f.is_relation():continue
        if f.id not in WINGS and f.id not in SPECIAL and not (
            f.tags.get('historic')=='wayside_cross' or f.tags.get('man_made')=='cross' or
            f.tags.get('landuse')=='cemetery' or f.tags.get('amenity') in ('grave_yard','place_of_worship','community_centre','arts_centre')
            or f.tags.get('building') in ('church','chapel','cathedral','religious')
            or 'name' in f.tags and any(k in f.tags['name'].lower() for k in ('cultur','культур','biserica'))):continue
        if f.is_node():points=[(f.lat,f.lon)]
        elif f.is_closed() and all(n.location.valid() for n in f.nodes):points=[(n.lat,n.lon) for n in f.nodes]
        else:continue
        features.append((f.id,dict(f.tags),points))
    return features

def pack(features):
    # Main covered entry over the mapped Curchi access way. Keep the passage open.
    buildings=[[617885915,'gate',47.3339938,28.654093,108.8,17.6,5.5]]
    yards=[];crosses=[];seen=set()
    for i,t,c in features:
        den=t.get('denomination','');faith=t.get('religion','')
        amen=t.get('amenity');name=t.get('name','').lower()
        orth=den in ORTHODOX and faith in ('','christian')
        if len(c)==1:
            if (t.get('historic')=='wayside_cross' or t.get('man_made')=='cross') and faith in ('','christian'):
                crosses.append([i,*c[0]])
            continue
        if len(c)<4 or c[0]!=c[-1] or i in seen:continue
        seen.add(i)
        if i==160141579:continue  # Bender already has the dedicated Tkachenko hall.
        y,x=c[0];dy=111150.;dx=111320*math.cos(math.radians(y))
        p=Polygon([((b-x)*dx,(a-y)*dy) for a,b in c])
        if not p.is_valid:continue
        if t.get('landuse')=='cemetery' or amen=='grave_yard':
            if any(k in name for k in ('militar','воин','evre','евре','jewish','turc','musul')):continue
            if p.area>=90 and faith in ('','christian') and (orth or not den):
                yards.append([i,int(orth),c])
            continue
        tag=t.get('building')
        if any(k in name for k in ('minister','agricultur','физкультур','department','ministry')):continue
        if not tag or tag in ('no','ruins','construction','house','apartments','residential','school','hospital','detached','retail','commercial'):continue
        if any(k in t for k in ('abandoned','disused','ruins')):continue
        if i in SPECIAL:kind=SPECIAL[i]
        elif i in WINGS:kind='wing'
        elif orth and (amen=='place_of_worship' or tag in ('church','chapel','cathedral') or 'biserica' in name):
            kind='chapel' if tag=='chapel' or p.area<85 else 'parish'
        elif ('cultur' in name or 'культур' in name) and not faith and amen in (None,'community_centre','arts_centre') and p.area>125:
            kind='hall'
        else:continue
        q=p.minimum_rotated_rectangle
        a,b,d=list(q.exterior.coords)[:3]
        if math.dist(a,b)<math.dist(b,d):a,b=b,d
        w=math.dist(a,b);depth=q.area/w
        if w>100 or depth>58 or depth<3 or w<4.6 or p.area/q.area<.49:continue
        cy,cx=y+q.centroid.y/dy,x+q.centroid.x/dx
        if any(math.hypot((cy-Y)*dy,(cx-X)*dx)<R for Y,X,R in [(47.02606,28.83453,92),(47.30293,28.96788,32),(47.30136,28.97115,42)]):continue
        angle=(math.degrees(math.atan2(b[1]-a[1],b[0]-a[0]))+90)%180-90
        buildings.append([i,kind,round(cy,7),round(cx,7),round(angle,2),round(w,2),round(depth,2)])
    dest=Path(__file__).parent/'server/data/md_culture.bin'
    dest.write_bytes(zlib.compress(json.dumps([sorted(buildings),sorted(yards),sorted(crosses)],separators=(',',':')).encode(),9))
    print(Counter(k for i,k,*_ in buildings),len(yards),'cemetery outlines',len(crosses),'crosses')
if __name__=='__main__':pack(extract(sys.argv[1]))
