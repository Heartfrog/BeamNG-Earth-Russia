"""Compact OSM cultural data. Inputs are Overpass exports in .runtime.
[out:json][bbox:38.8,43.4,41.35,46.7];(node["historic"~"^(memorial|monument|wayside_cross)$"];node["memorial"="khachkar"];node["artwork_type"="khachkar"];);out;
[out:json][bbox:38.8,43.4,41.35,46.7];(nwr["amenity"="place_of_worship"];way["building"~"^(church|cathedral|chapel|monastery)$"];nwr["amenity"="monastery"];);out center;
[out:json][bbox:38.8,43.4,41.35,46.7];way["building"~"^(yes|church|monastery|religious)$"]["name"~"վանք|վանական|Monastery|մենաստան|Վանք"];out center;
"""
import sys,json
from pathlib import Path
sys.path.insert(0,'.runtime/server')
import russian

def pack(file):
    rows=[]
    elements=json.loads(Path('.runtime/'+file+'.json').read_bytes())['elements']
    if file=='amfaith':elements+=json.loads(Path('.runtime/amvank.json').read_bytes())['elements']
    for f in {(o['type'],o['id']):o for o in elements}.values():
        p=f.get('center',f)
        if 'lat' not in p or russian.borders().at(p['lat'],p['lon'])!='AM':continue
        t=f['tags']
        name=' '.join(t.get(key,'') for key in ('name','name:hy','name:en','name:ru')).lower()
        if file=='amstones':
            kind=t.get('memorial','')
            if kind in ('plaque','statue','bust','pulpulak','bench','vehicle'):continue
            if t.get('artwork_type')=='khachkar' or any(w in name for w in ('խաչքար','хачкар','khachkar','khatchkar')):kind='khachkar'
            if kind not in ('khachkar','stele','obelisk','stone'):continue
        else:
            b=t.get('building','')
            den=t.get('denomination','').lower()
            if t.get('ruins')=='yes' or t.get('historic')=='ruins' or t.get('religion','christian')!='christian' or den not in ('','armenian_apostolic','armenian apostolic','armenian_orthodox') or b in ('ruins','mosque','synagogue') or any(w in name for w in ('ruins','ավերակ','catholic','կաթոլիկ','mosque','orthodox','православ','евангел','բողոքական')):
                kind='exclude'
            elif b in ('chapel','cathedral','monastery'):kind=b
            elif t.get('amenity')=='monastery' or any(s in name for s in ('վանք','վանական','մենաստան','monastery')):
                if f['type']=='relation' or (f['type']=='way' and not b):continue
                kind='monastery'
            elif b=='church' or den or any(w in name for w in ('եկեղեց','church','մատուռ','собор','церковь')):
                kind='chapel' if 'մատուռ' in name else 'church'
            else:continue
        rows.append([p['lat'],p['lon'],kind,f['type'][0]+str(f['id'])])
    print(file,{kind:sum(r[2]==kind for r in rows) for kind in sorted({r[2] for r in rows})})
    return sorted(rows)
if __name__=='__main__':
    obj={name:pack(name) for name in ('amstones','amfaith')}
    Path('server/data/am_culture.json').write_bytes((json.dumps(obj,separators=(',',':')).replace('],[','],\n[')+'\n').encode())
