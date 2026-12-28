"""Offline OSM import for Moldovan agricultural parcels, watercourses and woodland."""
import sys, gzip, json
from collections import Counter
sys.path.insert(0,'.runtime/osmlib')
import osmium

def extract(source='.runtime/md106.osm.pbf'):
    counts=Counter()
    keys=osmium.filter.KeyFilter('natural','landuse','waterway','leisure')
    with gzip.open('.runtime/md_green.json.gz','wt',encoding='utf8') as out:
        def write(kind,fid,pts,holes=()):
            if len(pts)<2:return
            counts[kind]+=1
            out.write(json.dumps([kind,fid,pts,holes],separators=(',',':'))+'\n')
        for f in osmium.FileProcessor(source).with_locations().with_filter(osmium.filter.EntityFilter(osmium.osm.WAY)).with_filter(keys):
            t=f.tags
            if t.get('natural')=='cliff':kind='cliff'
            elif t.get('waterway')=='river':
                name=' '.join(t.get(k,'') for k in ('name','name:ro','name:ru','name:uk','name:en')).lower()
                kind='prut' if 'prut' in name or 'прут' in name else 'dniester' if any(k in name for k in ('nistru','dniester','днестр','дністер')) else 'river'
            else:continue
            write(kind,f.id,[(n.lon,n.lat) for n in f.nodes if n.location.valid()])
        for f in osmium.FileProcessor(source).with_areas().with_filter(osmium.filter.EntityFilter(osmium.osm.AREA)).with_filter(keys):
            t=f.tags
            land=t.get('landuse')
            if t.get('natural')=='water' or t.get('waterway')=='riverbank':kind='water'
            elif land in ('industrial','quarry','construction','railway','farmyard','cemetery','military','landfill'):kind='avoid'
            elif land=='forest' or t.get('natural')=='wood':kind='wood'
            elif land in ('orchard','vineyard'):kind=land
            elif land=='farmland':
                crop=t.get('crop','')
                kind='sun' if 'sunflower' in crop else 'known' if crop else 'farm'
            elif t.get('natural')=='bare_rock':kind='rock'
            elif t.get('leisure') in ('park','garden'):kind='park'
            elif land=='grass':kind='lawn'
            else:continue
            for outer in f.outer_rings():
                write(kind,f.orig_id()*(1 if f.from_way() else -1),[(n.lon,n.lat) for n in outer],
                      [[(n.lon,n.lat) for n in hole] for hole in f.inner_rings(outer)])
    print(counts)

if __name__=='__main__':extract()
