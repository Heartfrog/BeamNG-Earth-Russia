"""Optional footprint replay. Save the Overpass QUERY response as .runtime/uzhomes.json."""
from check_uzbekistan import uz,b,np,json,Path,geodesy,mapgeom,flat
from collections import Counter

from check_uzbekistan import REGIONS
SITES=list(REGIONS.values())
QUERY='[out:json][timeout:160];(way(around:235,41.3226,69.2225)[building];way(around:260,41.3226,69.2225)[highway];way(around:235,40.391,71.774)[building];way(around:260,40.391,71.774)[highway];way(around:235,39.662,66.972)[building];way(around:260,39.662,66.972)[highway];way(around:235,39.779,64.409)[building];way(around:260,39.779,64.409)[highway];way(around:235,41.384,60.369)[building];way(around:260,41.384,60.369)[highway];way(around:235,42.464,59.619)[building];way(around:260,42.464,59.619)[highway];way(around:235,37.242,67.299)[building];way(around:260,37.242,67.299)[highway];way(around:235,40.106,65.373)[building];way(around:260,40.106,65.373)[highway];way(around:235,41.483,69.59)[building];way(around:260,41.483,69.59)[highway];);out tags geom;'


def replay():
    data=json.loads(Path('.runtime/uzhomes.json').read_bytes())['elements']
    results=Counter()
    for lat,lon in SITES:
        frame=geodesy.EnuFrame(lat,lon)
        ids=[];points=[];classes=[];levels=[]
        for e in data:
            if 'building' not in e['tags']:continue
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
        street=[]
        for e in data:
            cls=e['tags'].get('highway')
            if not cls:continue
            pts=np.array([(p['lat'],p['lon']) for p in e['geometry']])
            if np.min(abs(pts[:,0]-lat))>.006 or np.min(abs(pts[:,1]-lon))>.008:continue
            xy=np.column_stack(frame.geodetic_to_enu(*pts.T,0.)[:2])
            street.append((xy,1.55 if cls in ('service','track') else 3.,cls,True))
        b.doors(items,street,-400,-400,[],ps_frame=frame,ps_box=(-400,-400,400,400))
        import yards
        yards.elevations(items,frame,-400,-400,flat)
        plots=[s.ps_yard for s,_,_ in items if s.uz_zone and s.ps_yard]
        print('  gates',len(plots),'half links',sum(len(p[7])%3 for p in plots))
        count=Counter(uz.choose(s,l,h) for s,l,h in items)
        print(uz.zone(lat,lon),len(items)-count[''],'of',len(items),dict(count))
        results.update(count)
        for spec,l,h in items:
            kind=uz.choose(spec,l,h)
            if not kind:continue
            assert spec.uz_zone and not spec.kg_zone
            for lite in (True,False):
                mesh=b.Mesh()
                if spec.ps_yard:uz.courtyard(mesh,spec,l,lite,b.MATERIALS)
                uz.draw(mesh,spec,b.drawn_ring(spec),l-.5,h+spec.height,lite,b.MATERIALS,kind)
                pos,uv,tri,_,_=mesh.arrays()
                assert np.isfinite(pos).all() and len(tri) and uv.min()>=0 and uv.max()<=1
    print('Total',sum(results.values())-results[''],'of',sum(results.values()))


if __name__=='__main__':replay()
