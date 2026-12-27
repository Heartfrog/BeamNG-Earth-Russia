"""Optional footprint replay. Save the Overpass QUERY response as .runtime/uzrcheck.json."""
from check_uzbekistan import uz,b,np,json,Path,geodesy,mapgeom,flat
from collections import Counter

from check_osh import meshes
import fergana
SITES=[[40.47593,71.717258],[40.479048,71.720305],[40.46594,71.74393],[40.46197,71.67335],[40.493529,71.73705],[40.660818,72.086702],[40.391,71.774],[40.482759,71.583276],[40.352463,71.461362],[39.84313,64.46624]]
QUERY="[out:json][timeout:145];(way(around:198,40.47593,71.717258)[building];way(around:240,40.47593,71.717258)[highway];way(around:220,40.47593,71.717258)[landuse];way(around:198,40.479048,71.720305)[building];way(around:240,40.479048,71.720305)[highway];way(around:220,40.479048,71.720305)[landuse];way(around:198,40.46594,71.74393)[building];way(around:240,40.46594,71.74393)[highway];way(around:220,40.46594,71.74393)[landuse];way(around:198,40.46197,71.67335)[building];way(around:240,40.46197,71.67335)[highway];way(around:220,40.46197,71.67335)[landuse];way(around:198,40.493529,71.73705)[building];way(around:240,40.493529,71.73705)[highway];way(around:220,40.493529,71.73705)[landuse];way(around:198,40.660818,72.086702)[building];way(around:240,40.660818,72.086702)[highway];way(around:220,40.660818,72.086702)[landuse];way(around:198,40.391,71.774)[building];way(around:240,40.391,71.774)[highway];way(around:220,40.391,71.774)[landuse];way(around:198,40.482759,71.583276)[building];way(around:240,40.482759,71.583276)[highway];way(around:220,40.482759,71.583276)[landuse];way(around:198,40.352463,71.461362)[building];way(around:240,40.352463,71.461362)[highway];way(around:220,40.352463,71.461362)[landuse];way(around:198,39.84313,64.46624)[building];way(around:240,39.84313,64.46624)[highway];way(around:220,39.84313,64.46624)[landuse];);out geom;"
def scenery(data,frame,lat,lon):
    from check_fergana import layer,AVENUE,zero,verify
    from collections import Counter
    import azinfra
    roads=[];rings=[];fields=[]
    bounds=(-128.,-128.,128.,128.)
    for e in data:
        t=e['tags']
        p=np.array([(v['lon'],v['lat']) for v in e['geometry']])
        xy=np.column_stack(frame.geodetic_to_enu(p[:,1],p[:,0],0.))
        if np.any(xy[:,:2].min(0)>210.) or np.any(xy[:,:2].max(0)<-210.):continue
        if 'building' in t:rings.append(xy[:,:2])
        if t.get('landuse') in ('farmland','vineyard','orchard'):
            fields.append(layer(p,t['landuse'],str(e['id']),'land_use'))
        if 'highway' in t:
            kind=t['highway']
            width=4 if kind in ('service','track','path','footway','living_street') else 6.5
            roads.append((str(e['id']),AVENUE[0][1]._replace(cls=kind,width=width),xy,0.))
    args=(frame,bounds,roads,[],[],[],[],[],rings,[],[],None,zero,[],None,fields)
    water,trees,jobs=fergana.plan(*args)
    count=Counter(j.kind for j in jobs+water)
    print('Scenery',lat,lon,len(trees),dict(count))
    output=azinfra.attach(fergana.art.attach(None,jobs,bounds),water,bounds)
    if output:
        for m in output[0]:verify(m);verify(m[6])
        if output[2] is not None:verify(output[2],True)

def replay():
    data=json.loads(Path('.runtime/uzrcheck.json').read_bytes())['elements']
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
        scenery(data,frame,lat,lon)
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
        count=Counter(s.uz_farm or uz.choose(s,l,h) for s,l,h in items)
        print(lat,lon,dict(count))
        results.update(count)
        for spec,l,h in items:
            if fergana.active(spec,l,h):meshes([(spec,l,h)],fergana.art.MAT)
    assert all(results[k]>0 for k in ['silk','textile','mosque','bazaar'])
    print(results)
if __name__=='__main__':replay()
