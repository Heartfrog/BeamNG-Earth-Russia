"""Build the TM planting atlas from the same Geofabrik extract as the industrial layer."""
import sys,json,re,zlib,struct
from pathlib import Path
from collections import defaultdict,Counter
import numpy as np
from PIL import Image,ImageDraw
sys.path[:0]=['.runtime/osmlib','server','.runtime/server']
import osmium
from tmland import CHANNEL,MAIN,RIVER,BANK,WORKS,SALT,ROCK,PARK,LAWN,FRUIT,FIELD,COTTON,ROTATE,OTHER,WOOD
def ways():
    keys=osmium.filter.KeyFilter('landuse','natural','waterway','water','power','crop','leisure','wetland')
    for f in osmium.FileProcessor('.runtime/tm100.osm.pbf').with_locations().with_filter(keys):
        if f.is_way() and len(f.nodes)>1:
            yield f.id,dict(f.tags),[(p.lon,p.lat) for p in f.nodes if p.location.valid()]
def pack():
    tiles=defaultdict(lambda:defaultdict(list))
    counts=Counter();plots=[]
    def add(mask,width=0):
        counts[mask]+=1
        p=np.rint((points-[52.,35.])*[10000,12800]).astype('i')
        for j in range(0,len(p)-1,20 if width else len(p)):
            q=p[j:j+21] if width else p
            i,b=np.maximum(0,(q.min(0)-width)//256)
            I,B=np.minimum((582,399),(q.max(0)+width)//256)
            for col in range(i,I+1):
                for row in range(b,B+1):tiles[row*600+col][mask].append((q,width))
    for fid,t,xy in ways():
        if len(xy)<2:continue
        x,y=xy[0]
        if not (51<x<68 and 34.5<y<43.6):continue
        lu=t.get('landuse');nat=t.get('natural');way=t.get('waterway')
        crop=t.get('crop','').lower()
        place=' '.join(t.get(k,'') for k in ('name','name:en','name:tk','name:ru','alt_name:tk')).lower()
        points=np.asarray(xy)
        if way in ('canal','river','ditch'):
            if t.get('tunnel','no')!='no' or t.get('covered')=='yes' or t.get('intermittent')=='yes':continue
            main=bool(re.search('garagum|karakum|каракум',place))
            river=way=='river'
            add(CHANNEL,9 if main or river else 3)
            if re.search('kollektor|коллектор|collector|şor suw|zeý|wastewater',place):continue
            if way=='ditch' and t.get('usage')!='irrigation':continue
            if main:add(MAIN,21)
            elif river:add(RIVER,23)
            else:add(BANK,9 if way=='canal' else 7)
            continue
        if len(xy)<4 or xy[0]!=xy[-1]:continue
        if lu in ('industrial','farmyard','quarry','military') or t.get('power') in ('plant','substation'):add(WORKS)
        elif t.get('water') in ('river','canal','reservoir') or nat=='water':
            if t.get('water') in ('river','canal') and t.get('intermittent')!='yes':
                add(RIVER if t['water']=='river' else BANK,13)
            if t.get('intermittent')=='yes':add(SALT)
            elif np.prod(np.ptp(points,axis=0))<1:add(CHANNEL)
        elif lu=='salt_pond' or t.get('wetland') in ('saltmarsh','salt_pan'):add(SALT)
        elif nat in ('bare_rock','scree'):add(ROCK)
        elif t.get('leisure') in ('garden','park'):add(PARK)
        elif lu=='grass':add(LAWN)
        elif lu in ('vineyard','orchard','plant_nursery') or crop=='grape':
            add(FRUIT)
            if lu=='orchard' and np.prod(np.ptp(points,axis=0))<.01:plots.append([fid,xy])
        elif lu=='farmland':
            add(FIELD)
            if crop=='cotton':add(COTTON)
            elif 'cotton' in crop:add(ROTATE)
            elif crop and crop not in ('unknown','yes'):add(OTHER)
        elif nat=='wood' or lu=='forest':add(WOOD)
    # Independent compressed pages for the streaming workers.
    offsets={};payload=bytearray()
    for key,layers in sorted(tiles.items()):
        row,col=divmod(key,600)
        a=np.zeros((256,256),'H')
        for mask,shapes in layers.items():
            img=Image.new('1',(256,256));d=ImageDraw.Draw(img)
            for p,w in shapes:
                coords=(p-[col*256,row*256]).ravel().tolist()
                if w:d.line(coords,1,w)
                else:d.polygon(coords,1)
            a[np.asarray(img)]|=mask
        if a.any():
            begin=len(payload)
            payload.extend(zlib.compress(a.astype('<u2',copy=False).tobytes(),5))
            offsets[key]=[begin,len(payload)]
    record=dict(source='© OpenStreetMap contributors, ODbL 1.0 https://www.openstreetmap.org/copyright via Geofabrik',
                pages=offsets,
                orchards=plots,counts={str(k):v for k,v in counts.items()})
    dst=Path('server/data/tm_land.bin')
    header=json.dumps(record,separators=(',',':')).encode()
    dst.write_bytes(struct.pack('<I',len(header))+header+payload)
    print(counts,len(offsets),dst.stat().st_size)
if __name__=='__main__':pack()
