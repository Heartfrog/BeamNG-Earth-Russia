"""Offline Moldova checkpoint replay on mapped roads and footprints with representative widths."""
from pathlib import Path
import gzip,json,sys

def collect():
    sys.path.insert(0,'.runtime/osmlib')
    import osmium
    from collections import defaultdict
    points=[r[:2] for r in json.loads(Path('server/data/md_crossings.json').read_bytes())]
    cells=defaultdict(set)
    for i,(y,x) in enumerate(points):
        for a in (-1,0,1):
            for b in (-1,0,1):cells[int(y*100)+a,int(x*100)+b].add(i)
    groups=[[] for _ in points]
    for way in osmium.FileProcessor('.runtime/md106.osm.pbf').with_locations().with_filter(osmium.filter.EntityFilter(osmium.osm.WAY)).with_filter(osmium.filter.KeyFilter('highway','building')):
        if len(way.nodes)<2:continue
        # Long approaches can start kilometres away. Include any way with a nearby vertex.
        coords=[(n.lat,n.lon) for n in way.nodes if n.location.valid()]
        targets=set()
        for y,x in coords:
            for i in cells.get((int(y*100),int(x*100)),()):
                if abs(y-points[i][0])<.004 and abs(x-points[i][1])<.006:targets.add(i)
        for i in targets:groups[i].append((way.id,dict(way.tags),coords))
    Path('.runtime/md_replay118.gz').write_bytes(gzip.compress(json.dumps([points,groups]).encode(),compresslevel=1))
    print(len(groups))


def replay():
    from check_kzborder import rb,geodesy,np,verify,b
    from check_estates import roads,signroads,patch,SimpleNamespace,flat
    pts,groups=json.loads(gzip.decompress(Path('.runtime/md_replay118.gz').read_bytes()))
    assert pts==[row[:2] for row in rb.MD_DATA]
    seen=set()
    for (y,x,cc,name,*_),rows in zip(rb.MD_DATA,groups):
        frame=geodesy.EnuFrame(y,x)
        rings=[];pav=[];bridges=[]
        for fid,t,nodes in rows:
            if len(nodes)<2:continue
            p=np.column_stack(frame.geodetic_to_enu(*np.asarray(nodes).T,0.))
            if (p.max(0)[:2]<-240).any() or (p.min(0)[:2]>240).any():continue
            if 'building' in t and len(p)>3:rings.append(p[:,:2])
            if 'highway' not in t:continue
            kind=t['highway']
            if kind in ('footway','steps','pedestrian','path','cycleway'):continue
            one=t.get('oneway') in ('yes','1','-1')
            width=4. if kind in ('service','track') else 5.6 if one else 8. if kind in ('primary','trunk') else 6.
            if t.get('bridge','no')!='no':bridges.append(dict(n=p,w=width))
            pav.append((str(fid),roads.Spec(width,'paved',False,kind,one,dir=-1 if t.get('oneway')=='-1' else int(one)),p,width))
        class Buildings:
            def __len__(self):return len(rings)
            def xy_in(self,frame):return None
            def parts(self,i,xy):return [[rings[i]]]
        md=SimpleNamespace(cell=lambda *a,**kw:SimpleNamespace(layers={'buildings':Buildings()}))
        def context(load,*args):
            load(0)
            return SimpleNamespace(pavements=lambda *a,**kw:pav)
        box=(-165,-165,165,165)
        with patch.object(signroads,'Context',side_effect=context):
            jobs=rb.plan(md,frame,box,flat,(None,None),([],[],[],[],bridges))
        own=[r for r in jobs if r[2].startswith('MD-')]
        print(cc,name,len(pav),len(rings),len(own),[tuple(round(float(z),6) for z in frame.enu_to_geodetic(*(j[0]-165),0.)[:2]) for j in own])
        if not own:continue
        assert len(own)<=2 and all(j[2].startswith('MD-'+cc) for j in own)
        if len(own)==2:
            def direction(j):return np.array([-j[1][1],j[1][0]])
            assert own[0][1]@own[1][1]<-.84
            assert rb.roof_clear((own[0][0],direction(own[0]),own[0][3],False,True),own[1][0],direction(own[1]),own[1][3])
        for a in own:
            for peer in jobs:
                if peer[2]=='UA-MD':assert np.linalg.norm(a[0]-peer[0])>=39.99
        verify(rb.mesh(jobs,b.Mesh,b.MATERIALS))
        seen.add((cc,name))
    print('Mapped sites with clear approaches',len(seen),'of',len(pts))
    assert len(seen)==len(pts) and {cc for cc,_ in seen}=={'RO','UA'}

if __name__=='__main__':
    if '--reuse' not in sys.argv:collect()
    replay()
