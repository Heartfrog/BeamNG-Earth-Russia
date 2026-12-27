"""Compile northern Tajik OSM records from Overpass JSON. Offline once packaged."""
import gzip,json,sys
from pathlib import Path

QUERIES={
    "north": "area[\"ISO3166-1\"=\"TJ\"][admin_level=2]->.tj;(nwr(area.tj)(39.13,67.2,41.16,71.1)[amenity~\"^(marketplace|place_of_worship)$\"];nwr(area.tj)(39.13,67.2,41.16,71.1)[building~\"^(mosque|madrasa|mausoleum|bazaar|marketplace)$\"];nwr(area.tj)(39.13,67.2,41.16,71.1)[name~\"чойхона|чайхана|мадраса|мақбара|панҷшанбе|гумбаз|мавзолей|teahouse|чайхона|масҷид|масчид|мавзолей\",i];nwr(area.tj)(39.13,67.2,41.16,71.1)[historic~\"mausoleum|tomb\"];);out center;",
    "sughdsites": "area[\"ISO3166-1\"=\"TJ\"][admin_level=2]->.tj;(way(area.tj)(39.13,67.2,41.16,71.1)[amenity=marketplace];nwr(40.2784,69.6304,40.2799,69.63195);way(519417985);way(39.90805,68.9958,39.90879,68.9967)[building];);out geom;",
    "sughdtrade": "area[\"ISO3166-1\"=\"TJ\"][admin_level=2]->.tj;(nwr(area.tj)(39.13,67.2,41.16,71.1)[shop~\"^(greengrocer|farm|bakery|convenience|clothes|fabric|shoes|butcher|kiosk|tailor)$\"];nwr(area.tj)(39.13,67.2,41.16,71.1)[name~\"панҷшанбе|бозор|рынок|медресе|осо[р]хона|чойхонаи\",i][!highway];);out center;",
    "sughdgeo": "(way(241983506);way(1286562511);way(1376079325);way(244834947);way(288805595);way(40.2779,69.6298,40.2804,69.6345)[building];way(40.2849,69.615,40.2879,69.6184)[building];way(39.915,69.006,39.917,69.009)[building];way(40.2848,69.615,40.2879,69.6184)[barrier];);out geom;"
}

def build(folder):
    rows={}
    for file in QUERIES:
        data=json.loads((folder/(file+'.json')).read_bytes())
        if data.get('remark'):raise ValueError(data['remark'])
        for e in data['elements']:
            if e.get('tags'):rows.setdefault(e['type'][0]+str(e['id']),{}).update(e)
    sites=[];markets=[];stops=[];walls=[]
    for key,e in rows.items():
        t=e['tags'];n=t.get('name','').lower();fid=e['id']
        p=e.get('center',e)
        geom=[[r['lon'],r['lat']] for r in e.get('geometry',[])]
        if 'lat' in p:y,x=p['lat'],p['lon']
        elif geom:x,y=[(min(i)+max(i))/2 for i in zip(*geom)]
        else:continue
        if fid in (1376079328,1376081322,1376081323) and geom:
            walls.append([fid,geom]);continue
        if t.get('highway') or t.get('public_transport') or t.get('religion') not in ('muslim','islam',None):continue
        if t.get('amenity')=='marketplace':
            if len(geom)>=4 and geom[0]==geom[-1]:markets.append([fid,geom[:-1]])
            kind='market'
        elif t.get('building')=='mosque' or (t.get('amenity')=='place_of_worship' and t.get('religion')=='muslim') or any(w in n for w in ('масҷид','масчид')):kind='mosque'
        elif 'мадраса' in n or 'медресе' in n:kind='madrasa'
        elif any(w in n for w in ('мавзолей','мақбара')):kind='tomb'
        elif any(w in n for w in ('чойхона','чайхана','чайхона','teahouse')):kind='tea'
        elif t.get('shop') in ('greengrocer','farm'):kind='fruit'
        elif t.get('shop') in ('convenience','fabric','tailor','clothes','bakery','shoes','butcher','kiosk'):kind='shops'
        else:continue
        sites.append([y,x,kind,key])
        if kind in ('tea','fruit','market') and key.startswith('n'):stops.append([y,x,kind,fid])
    out=dict(sites=sorted(sites),markets=markets,stops=sorted(stops),walls=walls)
    print({k:len(v) for k,v in out.items()})
    assert len(sites)>140 and len(walls)==3 and len(markets)>10
    raw=json.dumps(out,separators=(',',':')).encode()
    Path('server/data/tj_sughd.bin').write_bytes(gzip.compress(raw,mtime=0))

if __name__=='__main__':build(Path(sys.argv[1] if len(sys.argv)>1 else '.runtime'))
