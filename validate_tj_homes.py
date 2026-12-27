"""Optional footprint replay. Save the Overpass QUERY response as .runtime/tjhomes.json."""
from check_tajikistan import tj,b,np,json,Path,geodesy,mapgeom,flat
from collections import Counter

SITES=[[38.578,68.747],[40.288,69.616],[37.838,68.78],[38.523,68.551],[37.491,71.552],[39.493,67.605],[38.17,73.97],[39.02,70.36]]
QUERY='[out:json][timeout:150];'+'('+''.join(f'way(around:280,{y},{x})["building"];' for y,x in SITES)+');out tags geom;'


def replay():
    data=json.loads(Path('.runtime/tjhomes.json').read_bytes())['elements']
    results=Counter()
    for lat,lon in SITES:
        frame=geodesy.EnuFrame(lat,lon)
        ids=[];points=[];classes=[];levels=[]
        for e in data:
            ring=e['geometry']
            if len(ring)<4 or ring[0]!=ring[-1]:continue
            if abs(ring[0]['lat']-lat)>.005 or abs(ring[0]['lon']-lon)>.008:continue
            ids.append(str(e['id']))
            points.append([(p['lon'],p['lat']) for p in ring])
            cls=e['tags']['building']
            classes.append(cls)
            level=e['tags'].get('building:levels','')
            levels.append(int(level) if level.isdecimal() else None)
        if not ids:continue
        off=np.arange(len(ids)+1,dtype=np.int64)
        layer=mapgeom.Features('buildings',np.array(ids),np.full(len(ids),mapgeom.POLYGON,np.uint8),
              off,off,np.cumsum([0]+list(map(len,points))),np.vstack(points),
              attrs={'class':np.array(classes),'num_floors':np.array(levels,dtype=object)})
        layer.localize(frame)
        items=b.tile_buildings(frame,-400,-400,400,400,[layer],flat)
        count=Counter(tj.choose(s,l,h) for s,l,h in items)
        print(tj.zone(lat,lon),len(items)-count[''],'of',len(items),dict(count))
        results.update(count)
        for spec,l,h in items:
            kind=tj.choose(spec,l,h)
            if not kind:continue
            assert spec.tj_zone and not spec.kg_zone
            for lite in (True,False):
                mesh=b.Mesh()
                tj.draw(mesh,spec,b.drawn_ring(spec),l-.5,h+spec.height,lite,b.MATERIALS,kind)
                pos,uv,tri,_,_=mesh.arrays()
                assert np.isfinite(pos).all() and len(tri) and uv.min()>=0 and uv.max()<=1
    print('Total',sum(results.values())-results[''],'of',sum(results.values()))


if __name__=='__main__':replay()
