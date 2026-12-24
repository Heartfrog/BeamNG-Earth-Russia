"""Build from .runtime/azcrops.json, an OpenStreetMap Overpass JSON export.
area["ISO3166-1"="AZ"][admin_level=2]->.az;(way(area.az)["landuse"~"^(orchard|farmland|plantation)$"]["trees"~"apple|citrus|orange|tea|lemon|tangerine|mandarin",i];way(area.az)["landuse"~"^(orchard|farmland|plantation)$"]["crop"~"apple|citrus|orange|tea|lemon|tangerine|mandarin",i];way(area.az)["landuse"~"^(orchard|farmland|plantation)$"]["name"~"çay planta|çay bağı|sitrus|alma bağı",i];);out geom;
"""
import json
from pathlib import Path
data=json.loads(Path('.runtime/azcrops.json').read_bytes())
rows=[]
for way in data['elements']:
    t=way['tags']
    y=way['bounds']['minlat'];x=way['bounds']['minlon']
    if t.get('trees')=='tea_plants' or t.get('crop')=='tea':kind='az_tea_row'
    elif 41.12<y<41.75 and 48.12<x<48.97 and 'apple_trees' in t.get('trees',''):kind='az_apple'
    else:continue
    ring=[[p['lon'],p['lat']] for p in way['geometry']]
    if len(ring)>=4 and ring[0]==ring[-1]:rows.append([way['id'],kind,ring])
out=dict(source='© OpenStreetMap contributors, ODbL https://www.openstreetmap.org/copyright',plots=rows)
Path('server/data/az_crops.json').write_bytes(json.dumps(out,ensure_ascii=False,separators=(',',':')).encode())
print(len(rows),'mapped crop polygons')
