"""Pack OSM Overpass TSV exports. Run after prepare.py with paths as arguments.
Query per extent: [out:csv(::id,::lat,::lon,distance;false)];node["highway"="milestone"]["distance"](S,W,N,E);out;
"""
import gzip,json,re,sys
from pathlib import Path
from collections import Counter,defaultdict
sys.path.insert(0,'.runtime/server')
import russian

def pack(files,ua=False):
    nodes={}
    for file in files:
        for row in Path(file).read_text('utf-8-sig').splitlines():
            fields=row.split('\t')
            if len(fields)!=4:continue
            ident,lat,lon,value=fields
            match=re.fullmatch(r'(\d{1,4})(?:[.,]0+)?\s*(?:km|км)?',value.strip(),re.I)
            if match and ident.isdigit():nodes[int(ident)]=(float(lat),float(lon),int(match[1]))
    if not nodes:raise ValueError('No integer milestones')
    counts=Counter()
    cells=defaultdict(list)
    codes=russian.borders().codes_at([v[:2] for v in nodes.values()])
    for (ident,(lat,lon,km)),cc in zip(nodes.items(),codes):
        if cc not in (('UA',) if ua else ('RU','BY')):continue
        counts[cc]+=1
        cells[f'{int(lat*10)}:{int(lon*10)}'].append([lat,lon,km,ident])
    if (counts['UA'] if ua else min(counts['RU'],counts['BY']))<1:raise ValueError('Missing country')
    print(counts)
    data=json.dumps(dict(cells= cells,credit='OpenStreetMap contributors, ODbL 1.0 https://www.openstreetmap.org/copyright'),separators=(',',':'),sort_keys=True)
    Path('server/data/ua_km.bin' if ua else 'server/data/ru_by_km.bin').write_bytes(gzip.compress(data.encode(),mtime=0))
if __name__=='__main__':pack([p for p in sys.argv[1:] if p!='--ua'],'--ua' in sys.argv)
