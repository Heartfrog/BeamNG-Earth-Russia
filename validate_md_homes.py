"""Optional OSM replay. Pass a Moldova Geofabrik PBF once, with pyosmium installed."""
import sys,json
from pathlib import Path
sys.path.insert(0,'.runtime/osmlib')
import osmium
SITES=[[47.022,28.835],[46.986,28.86],[47.053,28.867],[47.761,27.93],[47.308,28.972],[47.382,28.826],[48.16,28.3],[46.3,28.65],[46.85,29.61],[45.905,28.196],[47.214,27.806],[47.14,28.607],[46.83,28.58],[47.56,28.68],[47.06,28.737],[47.92,28.94]]
cells={(int(a*100)+i,int(b*100)+j) for a,b in SITES for i in (-1,0,1) for j in (-1,0,1)}
def collect(path):
 data=[]
 for e in osmium.FileProcessor(str(path)).with_locations().with_filter(osmium.filter.KeyFilter('building','highway')):
  if not e.is_way():continue
  if not any(n.location.valid() and (int(n.lat*100),int(n.lon*100)) in cells for n in e.nodes):continue
  geo=[dict(lat=n.lat,lon=n.lon) for n in e.nodes if n.location.valid()]
  if len(geo)<2 or not any(abs(y-geo[0]['lat'])<.007 and abs(x-geo[0]['lon'])<.010 for y,x in SITES):continue
  data.append(dict(tags={k:v for k,v in e.tags if k in ('building','building:levels','highway')},geometry=geo,id=e.id))
 return data

from check_uzbekistan import b,np,geodesy,mapgeom,flat
from collections import Counter
import moldova as md

def replay():
    local=Path('.runtime/md106.json')
    if len(sys.argv)>1:local.write_text(json.dumps(collect(sys.argv[1])),encoding='utf8')
    data=json.loads(local.read_bytes())
    extras=Counter()
    tagged=Counter()
    gates=0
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
        plots=[s.ps_yard for s,_,_ in items if s.md_zone and s.ps_yard]
        gates+=len(plots)
        extras.update(o[0] for p in plots if len(p)>8 for o in p[8])
        tagged.update(bool(md.choose(s,l,h)) for s,l,h in items if s.cls in md.shared.HOME_CLASSES|md.shared.FLAT_CLASSES)
        count=Counter(md.choose(s,l,h) for s,l,h in items)
        print(md.zone(lat,lon),len(items)-count[''],'of',len(items),dict(count))
        results.update(count)
        # Check both LOD meshes for a sample of each style and courtyard type.
        rendered=Counter()
        for spec,l,h in items:
            kind=md.choose(spec,l,h)
            if not kind:continue
            key=kind,tuple(o[0] for o in spec.ps_yard[8]) if spec.ps_yard and len(spec.ps_yard)>8 else ()
            if rendered[key]>=2:continue
            rendered[key]+=1
            assert spec.md_zone and not spec.kg_zone
            for lite in (True,False):
                mesh=b.Mesh()
                if spec.ps_yard:md.courtyard(mesh,spec,l,lite,b.MATERIALS)
                md.draw(mesh,spec,b.drawn_ring(spec),l-.5,h+spec.height,lite,b.MATERIALS,kind)
                pos,uv,tri,_,_=mesh.arrays()
                assert np.isfinite(pos).all() and len(tri) and uv.min()>=0 and uv.max()<=1
    print('Gates',gates,extras,'Tagged residential',tagged)
    assert gates and extras['md_well'] and tagged[True]
    print('Total',sum(results.values())-results[''],'of',sum(results.values()))


if __name__=='__main__':replay()
