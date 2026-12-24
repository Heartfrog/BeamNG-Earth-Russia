"""Build after prepare. Overpass data © OpenStreetMap contributors, ODbL.
Prefix with [out:json][timeout:110];area["ISO3166-1"="KZ"][admin_level=2]->.kz;
kzstops.json (nwr(area.kz)[highway~"^(rest_area|services)$"];nwr(area.kz)[amenity=parking][hgv~"yes|designated|only"];nwr(area.kz)[tourism=motel];nwr(area.kz)[amenity~"^(fuel|cafe|shelter)$"];node(area.kz)[railway=level_crossing];);out center;
kzside.json (way(area.kz)[barrier=snow_fence];way(area.kz)[man_made=snow_fence];way(area.kz)[tunnel=culvert][waterway];way(area.kz)[barrier=jersey_barrier];way(area.kz)[barrier=fence][fence_type~"wire|livestock|electric|agricultural"];);out geom;
kztracks.json (way(area.kz)[highway~"^(track|service)$"][access=agricultural];way(area.kz)[highway=track][motor_vehicle=agricultural];way(area.kz)[highway=track][vehicle=agricultural];way(area.kz)[highway=track][tracktype=grade2][surface=gravel];);out geom;
kzworks.json (way(area.kz)[industrial~"oil|refinery|steel|mine|port|terminal|grain|petro|metallurg|elevator"];way(area.kz)[landuse~"^(oil_field|port|quarry|farmyard)$"];way(area.kz)[man_made=pipeline][location~"overground|aboveground|surface"];way(area.kz)[power=substation];);out geom; (shared with pack_kz_industry)
"""
from collections import defaultdict,Counter
from pathlib import Path
import sys,math,json,gzip
import numpy as np
from shapely.geometry import Polygon
sys.path.insert(0,'.runtime/server')
import russian

def read(key):
    d=json.loads(Path('.runtime/kz'+key+'.json').read_bytes())
    if 'remark' in d:raise ValueError(d['remark'])
    return d['elements']

def build():
    root=Path('server/data')
    guides=json.loads(gzip.decompress((root/'kz_guides.bin').read_bytes()))
    cities=np.asarray([(y,x,9000 if pop>280000 else 4200 if kind=='city' else 1800)
                       for y,x,kk,ru,en,kind,pop in guides['towns'] if kind!='village'])
    cells=defaultdict(list)
    def add(kind,p,ident,q=None):
        y,x=p
        if russian.borders().at(y,x)!='KZ':return
        key='%d:%d'%(y*100,x*100)
        cells[key].append([kind,round(y,7),round(x,7),ident]+([] if q is None else [round(t,7) for t in q]))
    # Count the services at a single interchange together. Keep the most useful stop.
    pins=[]
    for e in read('stops'):
        t=e['tags'];p=e.get('center',e);y,x=p['lat'],p['lon']
        if t.get('access') in ('private','no') or t.get('disused')=='yes':continue
        if t.get('railway')=='level_crossing':
            add('rail',(y,x),e['id']);continue
        k={'parking':'truck','shelter':'shelter','cafe':'cafe','fuel':'fuel'}.get(t.get('amenity'))
        if t.get('highway') in ('rest_area','services'):k='rest'
        if t.get('tourism')=='motel':k='motel'
        if not k or (k=='shelter' and t.get('shelter_type') not in
                     ('weather_shelter','picnic_shelter','sun_shelter','lean_to','basic_hut')):continue
        if np.any(np.hypot((cities[:,0]-y)*111195,(cities[:,1]-x)*73000)<cities[:,2]):continue
        pins.append((['truck','rest','motel','fuel','cafe','shelter'].index(k),e['id'],k,y,x))
    used=defaultdict(list)
    for rank,i,k,y,x in sorted(pins):
        key=int(y*10),int(x*10)
        if any(math.hypot((a-y)*111195,(b-x)*73000)<(1600 if other==k else 100)
               for j in range(key[0]-1,key[0]+2) for l in range(key[1]-1,key[1]+2)
               for other,a,b in used[j,l]):continue
        used[key].append((k,y,x))
        add(k,(y,x),i)
    for e in read('side')+read('tracks')+[w for w in read('works') if w['tags'].get('landuse')=='farmyard']:
        ident=e['id'];t=e['tags']
        ll=np.array([(p['lat'],p['lon']) for p in e['geometry']])
        if len(ll)<2:continue
        scale=np.array([111195,111195*math.cos(math.radians(ll[0,0]))])
        if t.get('tunnel')=='culvert':
            if 4<=np.linalg.norm((ll[-1]-ll[0])*scale)<=85:add('culvert',ll[0],ident,ll[-1])
            continue
        if t.get('highway') in ('track','service'):
            for line in (ll,ll[::-1]):
                for q in line[1:]:
                    d=(q-line[0])*scale
                    if np.linalg.norm(d)<13:continue
                    add('track',line[0],ident,line[0]+(q-line[0])*min(1,31/np.linalg.norm(d)))
                    break
            continue
        if t.get('landuse')=='farmyard':
            poly=Polygon((ll-ll[0])*scale)
            if not poly.is_valid or not 800<poly.area<450000:continue
            # Access is to the edge of a farmyard. Its centre may be hundreds of metres inside it.
            count=min(24,max(4,math.ceil(poly.length/52)))
            for j in range(count):
                c=poly.exterior.interpolate((j+.5)/count,normalized=True)
                add('farm',ll[0]+np.array(c.coords[0])/scale,ident)
            if ident%6:continue
            # Only a short stretch of one field edge. Do not enclose an unmapped gate.
            idx=np.linalg.norm(np.diff(ll,axis=0)*scale,axis=1).argmax()
            ll=ll[idx:idx+2];k='wire'
        elif t.get('man_made')=='snow_fence' or t.get('barrier')=='snow_fence':k='drift'
        elif t.get('barrier')=='jersey_barrier' and 'landuse' not in t:k='concrete'
        elif t.get('barrier')=='fence':k='wire'
        else:continue
        for a,b in zip(ll,ll[1:]):
            length=np.linalg.norm((b-a)*scale)
            if length<2:continue
            if k=='wire' and length>155:b=a+(b-a)*155/length;length=155
            count=math.ceil(length/(8 if k=='concrete' else 15))
            for j in range(count):
                add(k,a+(b-a)*j/count,ident,a+(b-a)*(j+1)/count)
    save=root/'kz_highways.bin'
    raw=json.dumps(dict(source=guides['source'],cells=cells),separators=(',',':')).encode()
    save.write_bytes(gzip.compress(raw,mtime=0))
    print(Counter(r[0] for rows in cells.values() for r in rows),save.stat().st_size)

if __name__=='__main__':build()
