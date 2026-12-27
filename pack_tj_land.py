"""Pack local Overpass responses into compact riparian bands and known crop polygons."""
import json,gzip,base64
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw

PREFIX="[out:json][timeout:155];area[\"ISO3166-1\"=\"TJ\"][admin_level=2]->.t;"
QUERIES={"tjcrop":"(way(area.t)[landuse=farmland][crop];way(area.t)[landuse=orchard][trees];way(area.t)[landuse=farmland][name~\"пахта|хлоп|cotton\",i];);out geom;","tjriver":"(way(area.t)[waterway=river];way(area.t)[waterway=canal][usage=irrigation];);out geom;"}

def pack(root=Path('.runtime')):
    src={key:json.loads((root/(key+'.json')).read_text('utf8')) for key in QUERIES}
    img=Image.new('1',(26880,19200))
    draw=ImageDraw.Draw(img)
    count=0
    crops=[]
    for key,data in src.items():
        if data.get('remark') or not data['elements']:raise ValueError(key)
        for way in data['elements']:
            t=way['tags']
            p=[(a['lon'],a['lat']) for a in way['geometry']]
            if not all(-180<=x<=180 and -90<=y<=90 for x,y in p):raise ValueError(way['id'])
            if key=='tjcrop':
                if len(p)>=4 and p[0]==p[-1]:
                    crops.append([t.get('trees') or t.get('crop',''),p])
                continue
            if t.get('intermittent')=='yes' or t.get('tunnel','no')!='no' or len(p)<2:continue
            width=3 if t['waterway']=='canal' else 7 if t.get('name') else 5
            draw.line([(round((x-67)*3200),round((y-36.5)*4000)) for x,y in p],1,width)
            count+=1
    edges=[]
    for i in range(0,img.height,128):
        a=np.asarray(img.crop((0,i,img.width,i+128)),bool)
        r,c=np.nonzero(np.diff(a,axis=1,prepend=False,append=False))
        edges.extend(((r+i)*30000+c).tolist())
    body=dict(source='© OpenStreetMap contributors, ODbL 1.0',date=src['tjriver']['osm3s']['timestamp_osm_base'],
              waterways=count,crops=crops)
    # Delta coding keeps the per-worker index small even during the first lookup.
    deltas=np.diff(np.asarray([0,*edges],dtype='<i4'))
    body['deltas']=base64.b64encode(deltas.astype('<i4').tobytes()).decode('ascii')
    out=Path('server/data/tj_land.bin')
    out.write_bytes(gzip.compress(json.dumps(body,separators=(',',':')).encode(),mtime=0))
    print(count,'waterways,',len(crops),'crop areas,',len(edges),'edges,',out.stat().st_size,'bytes')

if __name__=='__main__':pack()
