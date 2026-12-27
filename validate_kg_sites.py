"""Optional offline placement replay. Save QUERY's Overpass response in .runtime/kgtestborder.json."""
from check_kzborder import rb,np,geodesy,roads,signroads,SimpleNamespace,patch,flat,json,Path
QUERY='[out:json][timeout:150];node(id:2273451883,2711238695,244525321,2273602635,2583224347,2711291895,2711130385,3569084901,10709406722,1864595511,9897415419,12230420192,2086827899,5050037581,1827188517,1870968330,1786247956,10709390004,3666174448,4478342958,6036730513,2514299565,7474711414,13298094000,12108528181,3072853603,4281064186,6054465061)->.sites;(way(around.sites:180)["highway"~"^(motorway|primary|secondary|tertiary|unclassified|trunk|residential|service)$"];way(around.sites:175)[building];);out tags geom;'


def reproduce(y,x,features):
    frame=geodesy.EnuFrame(y,x)
    pav,polys=[],[]
    for e in features:
        tags=e['tags']
        lat,lon=np.array([[p['lat'],p['lon']] for p in e['geometry']]).T
        if min(lat)>y+.003 or max(lat)<y-.003 or min(lon)>x+.004 or max(lon)<x-.004:continue
        line=np.column_stack(frame.geodetic_to_enu(lat,lon,0.))
        if 'building' in tags:
            polys.append(line[:,:2])
            continue
        cls=tags['highway']
        one=tags.get('oneway') in ('yes','1','-1')
        width=5.5 if one else 4.0 if cls=='service' else 6.0 if cls in ('unclassified','residential') else 8.
        if tags.get('width','').replace('.','').isdigit():width=float(tags['width'])
        direction=-1 if tags.get('oneway')=='-1' else int(one)
        spec=roads.Spec(width,'paved',False,cls,one,dir=direction)
        pav.append((str(e['id']),spec,line,width))
    class Parcels:
        def __len__(self):return len(polys)
        def xy_in(self,fr):return polys
        def parts(self,i,xy):return [[xy[i]]]
    md=SimpleNamespace(cell=lambda *a,**kw:SimpleNamespace(layers=dict(buildings=Parcels())))
    def context(load,*args):
        load('buildings')
        return SimpleNamespace(pavements=lambda *a,**kw:pav)
    with patch.object(signroads,'Context',side_effect=context):
        return rb.plan(md,frame,(-200,-200,200,200),flat,(None,None),([],[],[],[],[]))


if __name__=='__main__':
    features=json.loads(Path('.runtime/kgtestborder.json').read_bytes())['elements']
    total=0
    for lat,lon,cc,name in rb.SITES[rb.KG_START:rb.TJ_START]:
        jobs=[j for j in reproduce(lat,lon,features) if j[2]=='KG-'+cc]
        print(name,cc,len(jobs),[round(np.linalg.norm(j[0]-200)) for j in jobs])
        total+=bool(jobs)
    print('Sites with room on flat test terrain and approximate widths',total)
