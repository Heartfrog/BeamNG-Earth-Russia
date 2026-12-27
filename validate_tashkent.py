"""Optional OSM replay. Save QUERY's Overpass response in .runtime/tashgeom.json."""
from check_tashkent import du,b,np,geodesy,mapgeom,flat
import json
from pathlib import Path
QUERY="[out:json][timeout:120];(way(id:44351799,44491343,325125766,528058882,663102409,878651866,1091887670,1330404732,1132560143,1132560145,1132560146,1132560147,191744107,191744108);way[building](around:280,41.32617,69.23652);way[building](around:55,41.30271,69.26728);way[\"building:part\"](around:110,41.31207,69.25195);nwr[historic](around:160,41.31643,69.2668);way[highway=pedestrian](around:155,41.31643,69.2668);node[railway=subway_entrance](41.238,69.14,41.4,69.42););out geom;"

def replay():
    data=json.loads(Path('.runtime/tashgeom.json').read_bytes())['elements']
    for key,(lat,lon,angle,w,d,h) in du.SITES.items():
        if key=='globe':continue
        frame=geodesy.EnuFrame(lat,lon)
        ids=[];points=[];classes=[]
        for e in data:
            t=e.get('tags',{})
            if not ('building' in t or 'building:part' in t):continue
            r=e.get('geometry',())
            if len(r)<4 or r[0]!=r[-1]:continue
            p=np.array([(i['lon'],i['lat']) for i in r])
            c=(p.max(0)+p.min(0))*.5
            if np.linalg.norm((c-[lon,lat])*[83700,111080])>max(w,d)*.65:continue
            ids.append(str(e['id']));points.append(p);classes.append(t.get('building','yes'))
        assert ids,key
        off=np.arange(len(ids)+1,dtype=np.int64)
        layer=mapgeom.Features('buildings',np.array(ids),np.full(len(ids),mapgeom.POLYGON,np.uint8),
              off,off,np.cumsum([0]+list(map(len,points))),np.vstack(points),attrs={'class':np.array(classes)})
        layer.localize(frame)
        models=[]
        for x in (-128,0):
            for y in (-128,0):
                models+=b.tile_buildings(frame,x,y,x+128,y+128,[layer],flat)
        hits=[s.uz_form for s,l,h in models]
        print(key,len(ids),'outlines',hits)
        assert hits.count(key)==1
        assert len(models)==1,key
if __name__=='__main__':replay()
