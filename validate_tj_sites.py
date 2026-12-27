"""Optional offline placement replay. Save QUERY's Overpass response in .runtime/tjtestborder.json."""
from check_kzborder import rb,np,geodesy,roads,signroads,SimpleNamespace,patch,flat,json,Path
QUERY='[out:json][timeout:155];node(id:313658554,1784938460,1814641110,1871181093,2488987326,2500828691,3914202858,4875519175,5503012279,5503012280,12753672749,1412703177,1895028311,1943903548,8846375692,2248936130,3702538375,4851971672,5114854923,12946518933,10795322968)->.sites;(.sites;way(around.sites:205)["highway"~"^(motorway|primary|secondary|tertiary|unclassified|trunk|residential|service)$"];way(around.sites:190)[building];);out geom;'


def reproduce(y,x,features):
    frame=geodesy.EnuFrame(y,x)
    pav,polys,decks=[],[],[]
    for e in features:
        if e['type']!='way':continue
        tags=e['tags']
        lat,lon=np.array([[p['lat'],p['lon']] for p in e['geometry']]).T
        if min(lat)>y+.003 or max(lat)<y-.003 or min(lon)>x+.004 or max(lon)<x-.004:continue
        line=np.column_stack(frame.geodetic_to_enu(lat,lon,0.))
        if 'building' in tags:
            polys.append(line[:,:2])
            continue
        if tags.get('bridge','no')!='no':
            decks.append(dict(n=line,w=8.))
            continue
        if tags.get('tunnel','no')!='no':continue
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
        return rb.plan(md,frame,(-200,-200,200,200),flat,(None,None),([],[],[],[],decks))


if __name__=='__main__':
    features=json.loads(Path('.runtime/tjtestborder.json').read_bytes())['elements']
    pins={e['id']:(e['lat'],e['lon']) for e in features if e['type']=='node'}
    rows=json.loads(Path('server/data/tj_crossings.json').read_bytes())
    assert all(pins[k]==(y,x) for y,x,cc,name,k in rows)
    total=0
    for lat,lon,cc,name in rb.SITES[rb.TJ_START:rb.UZ_START]:
        jobs=[j for j in reproduce(lat,lon,features) if j[2]=='TJ-'+cc]
        print(name,cc,len(jobs),[round(np.linalg.norm(j[0]-200)) for j in jobs])
        total+=bool(jobs)
    print('Sites with room on flat test terrain and approximate widths',total)
    assert total==len(rows)
