"""Compile Geofabrik Moldova data extracted by extract_md_guides.py. OSM contributors, ODbL."""
import json,sys,re,zipfile,gzip
from pathlib import Path
from collections import defaultdict
sys.path[:0]=['server','.runtime/server']
import numpy as np,mdrefs as md,russian
from pack_kg_guides import route_graph,metres,cell

def read(k):return json.loads(Path('.runtime/mdraw'+k+'.json').read_bytes())
def encode(o):return json.dumps(o,ensure_ascii=False,separators=(',',':')).encode()
def save(key,**fields):
    Path('server/data/md_'+key+'.bin').write_bytes(gzip.compress(encode(dict(source='© OpenStreetMap contributors, ODbL',**fields)),mtime=0))
def pos(r):return r['lat'],r['lon']
def inside(p):return russian.borders().at(*p)=='MD'
def text(s,ru=False):
    v=md.upper(s).split(' (')[0].replace('„','').replace('”','').replace('"','').strip('«» ')
    return v if re.fullmatch("[А-ЯЁ0-9 .'«»-]+" if ru else "[A-ZĂÂÎȘȚ0-9 .'«»-]+",v) else ''

def build():
    towns=[];sites=[];terminals=[];pins=defaultdict(list);services=defaultdict(list)
    for row in read('towns'):
        t=row['tags'];p=pos(row)
        if not inside(p):continue
        if t.get('aeroway')=='terminal':
            if 'VIP' not in md.upper(t.get('name')) and metres(p,(46.935,28.934))<2500 and all(metres(p,q)>300 for q in terminals):terminals.append(p)
            continue
        if t.get('highway')=='milestone':
            n=t.get('distance','')
            if re.fullmatch(r'[0-9]{1,3}(?:\.0+)?',n):pins[cell(p)].append([*p,int(float(n)),row['id']])
            continue
        ro=text(t.get('name:ro')) or text(t.get('name'))
        ru=text(t.get('name:ru'),True) or text(t.get('name'),True)
        if not ro:continue
        if t.get('place') in ('city','town','village'):
            towns.append([*p,ro,ru,text(t.get('name:en')) or ro,t['place'],int(re.sub('[^0-9]','',t.get('population','')) or 0)])
        elif 'winery' in t.values() or re.search(r'^VINĂRIA |^COMBINATUL DE VINURI ',ro):
            if 'ABANDON' in md.upper(t.get('name')) or t.get('disused')=='yes':continue
            for key,name in [('CRICOVA','CRICOVA'),('MILEȘTII MICI','MILEȘTII MICI'),('CASTELUL MIMI','CASTELUL MIMI'),('PURCARI','PURCARI')]:
                if key in ro:ro=name;break
            if len(ro)<=36 and all(metres(p,q)>(2500 if q[2]==ro else 180) for q in sites if q[4]):sites.append([*p,ro,ru,True])
        elif t.get('tourism') in ('museum','attraction') or t.get('historic') in ('castle','fort','archaeological_site'):
            if 3<len(ro)<=36 and all(metres(p,q)>160 for q in sites):sites.append([*p,ro,ru,False])
    for r in read('notices'):
        t=r['tags'];p=pos(r)
        v={'fuel':'fuel','hospital':'hospital','restaurant':'food','cafe':'food','hotel':'bed','motel':'bed'}.get(t.get('amenity') or t.get('tourism'))
        if v and t.get('access') not in ('private','no') and inside(p):services[cell(p)].append([*p,v])
    links=defaultdict(list)
    for r in read('routes'):
        for i in r['ways']:links[i]+=md.routes(r['tags']['ref'],r['tags'].get('network',''))
    selected=[]
    for w in read('ways'):
        t=w['tags']
        if t['highway'].endswith('link') or not inside(pos(w)):continue
        refs=md.routes([t.get('ref'),t.get('int_ref'),*links[w['id']]])
        if not refs:continue
        t['ref']=';'.join(r for r in refs if not r.startswith('E')) or refs[0]
        t['int_ref']=';'.join(r for r in refs if r.startswith('E') and r!=t['ref'])
        selected.append(w)
    boards,paths=route_graph(selected,towns,md,inside,allow_international=True)
    save('guides',towns=towns,sites=sites,guides=boards,services=services,terminals=terminals)
    save('paths',cells=paths)
    save('km',cells=pins)
    print(len(towns),len(boards),len(sites),sum(s[4] for s in sites),terminals,sum(map(len,pins.values())),sum(map(len,paths.values())),flush=True)

def addresses():
    # Group before writing so that a tile does not have to decode an entire city.
    cells=defaultdict(list)
    rows=read('addr')
    for i in range(0,len(rows),8192):
        part=rows[i:i+8192]
        for row,cc in zip(part,russian.borders().codes_at(np.array([pos(a) for a in part]))):
            if cc!='MD':continue
            y,x=pos(row);t=row['tags']
            name=t['addr:street']
            ru=bool(re.search('[А-Яа-яЁё]',name))
            n=md.number(t['addr:housenumber'],ru);s=md.street(name,ru)
            if n and s:cells[f'{int(y*100)}:{int(x*100)}'].append([round(x,6),round(y,6),s,n])
    with zipfile.ZipFile('server/data/md_addresses.bin','w') as z:
        for k,part in sorted(cells.items()):
            z.writestr(zipfile.ZipInfo(k),encode(part),compress_type=zipfile.ZIP_DEFLATED)
        z.comment='© OpenStreetMap contributors, ODbL'.encode()
    print(sum(map(len,cells.values())),'addresses',len(cells),'cells')

if __name__=='__main__':
    build()
    addresses()
