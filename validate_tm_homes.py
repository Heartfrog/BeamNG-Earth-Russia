"""Optional footprint replay. Save the Overpass QUERY response as .runtime/tmhomes.json."""
from check_uzbekistan import b,np,json,Path,geodesy,mapgeom,flat
from collections import Counter

import turkmenistan as tm
QUERY='[out:json][timeout:160];(way(around:315,37.9601,58.3261)[building];way(around:345,37.9601,58.3261)[highway];way(around:315,38.056,58.063)[building];way(around:345,38.056,58.063)[highway];way(around:315,37.6001,61.835)[building];way(around:345,37.6001,61.835)[highway];way(around:315,39.088,63.57)[building];way(around:345,39.088,63.57)[highway];way(around:315,41.84,59.97)[building];way(around:345,41.84,59.97)[highway];way(around:315,39.51,54.37)[building];way(around:345,39.51,54.37)[highway];way(around:315,40.02,52.96)[building];way(around:345,40.02,52.96)[highway];way(around:315,40.26,58.44)[building];way(around:345,40.26,58.44)[highway];way(around:315,38.43,56.28)[building];way(around:345,38.43,56.28)[highway];way(around:315,37.35,59.62)[building];way(around:345,37.35,59.62)[highway];way(around:315,37.94,58.365)[building];way(around:345,37.94,58.365)[highway];way(around:315,37.83,58.52)[building];way(around:345,37.83,58.52)[highway];way(around:315,41.83,59.94)[building];way(around:345,41.83,59.94)[highway];way(around:315,37.64,61.87)[building];way(around:345,37.64,61.87)[highway];way(around:315,39.49,54.34)[building];way(around:345,39.49,54.34)[highway];way(around:315,39.06,63.6)[building];way(around:345,39.06,63.6)[highway];way(around:315,38.98,63.55)[building];way(around:345,38.98,63.55)[highway];way(around:315,38.02,58.22)[building];way(around:345,38.02,58.22)[highway];way(around:315,40.02,52.99)[building];way(around:345,40.02,52.99)[highway];way(around:315,38.77,56.31)[building];way(around:345,38.77,56.31)[highway];way(around:315,40.8,58.56)[building];way(around:345,40.8,58.56)[highway];way(around:315,39.247,55.52)[building];way(around:345,39.247,55.52)[highway];);out geom;'
import re
SITES=[(float(y),float(x)) for y,x in re.findall(r'around:315,([\d.]+),([\d.]+)',QUERY)]
def replay():
    data=json.loads(Path('.runtime/tmhomes.json').read_bytes())['elements']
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
        plots=[s.ps_yard for s,_,_ in items if s.tm_zone and s.ps_yard]
        print('  gates',len(plots),'half links',sum(len(p[7])%3 for p in plots))
        count=Counter(tm.choose(s,l,h) for s,l,h in items)
        print(tm.zone(lat,lon),len(items)-count[''],'of',len(items),dict(count))
        results.update(count)
        for spec,l,h in items:
            kind=tm.choose(spec,l,h)
            if not kind:continue
            assert spec.tm_zone and not spec.kg_zone
            for lite in (True,False):
                mesh=b.Mesh()
                if spec.ps_yard:tm.courtyard(mesh,spec,l,lite,b.MATERIALS)
                tm.draw(mesh,spec,b.drawn_ring(spec),l-.5,h+spec.height,lite,b.MATERIALS,kind)
                pos,uv,tri,_,_=mesh.arrays()
                assert np.isfinite(pos).all() and len(tri) and uv.min()>=0 and uv.max()<=1
    print('Total',sum(results.values())-results[''],'of',sum(results.values()))


if __name__=='__main__':replay()
