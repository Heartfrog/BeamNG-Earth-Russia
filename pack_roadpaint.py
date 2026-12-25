"""Build the offline city sample. Data © OpenStreetMap contributors, ODbL 1.0.
Use --queries for the four Overpass queries. Save replies as .runtime/streetmarks0.json ... 3.
"""
import gzip, json, sys
from pathlib import Path

CITIES = [["RU","Moscow",55.7543,37.627,"centre"],
          ["RU","Vladivostok",43.119,131.89,"city"],
          ["BY","Minsk",53.902,27.562,"centre"],
          ["BY","Brest",52.093,23.691,"city"],
          ["UA","Kyiv",50.449,30.523,"centre"],
          ["UA","Lviv",49.842,24.029,"centre"],
          ["UA","Odesa",46.481,30.738,"city"],
          ["GE","Tbilisi",41.693,44.802,"centre"],
          ["GE","Batumi",41.651,41.637,"city"],
          ["AM","Yerevan",40.18,44.514,"centre"],
          ["AM","Gyumri",40.787,43.846,"city"],
          ["AZ","Baku",40.37,49.836,"centre"],
          ["KZ","Astana",51.128,71.43,"centre"],
          ["KZ","Almaty",43.253,76.946,"city"],
          ["KG","Bishkek",42.875,74.604,"centre"],
          ["KG","Osh",40.527,72.8,"city"],
          ["KG","Karakol",42.49,78.4,"town"],
          ["RU","Saint Petersburg",59.934,30.33,"centre"],
          ["RU","Kazan",55.792,49.122,"centre"],
          ["RU","Sochi",43.59,39.727,"city"]]
ROOT = Path(__file__).resolve().parent


def queries():
    for chunk in range(0, len(CITIES), 5):
        print('[out:json][timeout:100];(')
        for _, _, lat, lon, _ in CITIES[chunk:chunk+5]:
            area = f'(around:3500,{lat},{lon});'
            print('way["highway"][~"^(cycleway|parking)(:(left|right|both|lane|condition))*$"~"."]'+area)
            print('node["highway"="crossing"][~"^(crossing|crossing:markings|crossing:markings:colour)$"~"bicolour|unmarked|^no$|yellow|red"]'+area)
        print(');out geom;')


def pack():
    ways, crossings = {}, {}
    for i in range((len(CITIES)+4)//5):
        response = json.loads((ROOT/f'.runtime/streetmarks{i}.json').read_bytes())
        if response.get('remark'):
            raise ValueError(response['remark'])
        for e in response['elements']:
            t = e['tags']
            if e['type'] == 'node':
                detail = {word for k,v in t.items() if k.startswith('crossing:markings')
                          for word in v.lower().replace(';',':').replace('_',':').split(':')}
                kind = ('no' if t.get('crossing') == 'unmarked' or t.get('crossing:markings') == 'no'
                        else 'yellow' if 'yellow' in detail else 'red' if 'red' in detail
                        else 'pair' if 'bicolour' in detail else None)
                if kind:
                    crossings[e['id']] = [e['lat'],e['lon'],kind]
            elif t['highway'] in ('primary','secondary','tertiary','unclassified','residential','living_street'):
                tags = {k:v for k,v in t.items() if k.split(':')[0] in
                        ('cycleway','parking','bicycle','lane_markings','bus','turn','oneway')}
                geometry = [[round(p['lat'],6), round(p['lon'],6)] for p in e['geometry'] if p]
                if tags and len(geometry)>1:
                    ways[str(e['id'])] = [tags,geometry]
    data = dict(source='© OpenStreetMap contributors, ODbL 1.0',cities=CITIES,
                ways=ways,crossings=sorted(crossings.values()))
    (ROOT/'server/data/roadpaint.bin').write_bytes(gzip.compress(
        json.dumps(data,sort_keys=True,separators=(',',':')).encode(),mtime=0))
    print(len(ways),'ways and',len(crossings),'crossing controls')


if __name__ == '__main__':
    queries() if '--queries' in sys.argv else pack()
