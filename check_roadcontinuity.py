"""Regression tests for texture import, through lanes and real junction cuts."""
from pathlib import Path
from PIL import Image
from check_pavement import MOS,JP,np,pv,way,roads,roadmesh,elev,urban,tile,layers,street
from check_roaddetail import ids
import railtags


def import_sizes():
    files = sorted(Path('textures').glob('*.color.png'))
    assert files
    for f in files:
        with Image.open(f) as im:
            assert all(n>=16 and not n&(n-1) for n in im.size),(f,im.size)
            im.verify()
    with Image.open('textures/bne_rd_details.color.png') as im:
        assert im.size==(2048,2048) and im.mode=='RGBA'
    print(len(files),'textures verified at BeamNG-compatible dimensions')


def road(name,line,cls='secondary',count=4,mark='',quality='',frame=MOS):
    f = way(frame,'asphalt',quality,cls,np.asarray(line,float),name)
    f.attrs.update(osm_lanes=np.array([str(count)]),osm_maxspeed=np.array(['50']))
    if mark:
        f.attrs[railtags.lane_attr('lane_markings')] = np.array([mark])
    return f


def build(cells,frame=MOS):
    return roads.build_tile(frame,0,0,cells,elev,urban,walks=[],wear=2)


def continuity():
    # A 13.2 m street split into two map features at a side entrance.
    segments = [road('a',[[22,128],[122,128]]),road('b',[[122,128],[239,128]])]
    ch = build(segments)
    assert not layers(ch) and 6 not in ids(ch)
    paint = [np.asarray(c['n']) for c in ch if c['m']=='line_white']
    for a,b in [(25,118),(126,236)]:
        assert len({round(float(p[0,1]),1) for p in paint if a<p[:,0].mean()<b})>=3
    for q in ('intermediate','bad','good','excellent'):
        ch = build([road('test',[[16,128],[240,128]],quality=q)])
        assert all(c['m'] not in ('bne_rd_flaked','bne_rs_worn') for c in ch)
        assert any(c['m']=='line_white' for c in ch)
    def has_paint(mark,count=2,frame=MOS):
        ch = build([road('local',[[6,128],[248,128]],'residential',count,mark,frame=frame)],frame)
        return any(c['m']=='line_white' for c in ch)
    assert has_paint('yes') and not has_paint('no') and not has_paint('')
    assert has_paint('',4) and not has_paint('no',4) and not has_paint('yes',2,JP)
    a,b = segments
    a.attrs['src_record'] = np.array(['w368271@5'])
    b.attrs['src_record'] = np.array(['w368271@5'])
    sp = street._replace(cls='unclassified',surf='asphalt',urban=False)
    t = pv.Tile(MOS,pv.regionalpaint.region(MOS,(0,0,256,256)),{'a':(a,0,sp),'b':(b,0,sp)},2)
    line = np.array([[10.,128.],[240.,128.]])
    assert t.material('a',sp,line)==t.material('b',sp,line)
    print('Mapped lane gates, through-lane visibility and stable road splits passed')


def cuts():
    cross = way(MOS,'asphalt','good','primary',np.array([[128.,0.],[128.,255.]]),'cross')
    ch,_ = tile('concrete:plates','bad',extra=[cross])
    p,tri,uv,mats,mi,fade = roadmesh.build(MOS,ch,elev,(0.,0.,0.),clip=(0.,0.,256.,256.))
    ix = np.unique(tri[np.isin(mi,[i for i,m in enumerate(mats) if m.startswith(pv.PREFIX+'broken')])])
    x = p[ix,0]
    assert np.all((x<124)|(x>132))
    assert np.allclose(fade[ix[x==x[x<128].max()],1],1.,atol=.001)
    assert np.allclose(fade[ix[x==x[x>128].min()],1],0.,atol=.001)
    assert np.allclose(fade[ix[x==256],1],.5,atol=.001)
    assert np.isfinite(uv).all()
    print('Both sides fade at the junction and stay fully textured at the tile boundary')


def junction_surfaces():
    # Two sections of the same freshly paved road, crossed by a branch.
    def arm(name,a,b,cls='residential'):
        return road(name,[a,b],cls,2,quality='excellent')
    west = arm('w',(4,128),(128,128))
    east = arm('e',(128,128),(248,128))
    north = arm('z',(128,240),(128,128))
    south = arm('s',(128,128),(128,6))
    full = arm('m',(4,128),(248,128))
    for cells in ([west,east],[west,east,north],[west,east,north,south],
                  [full,north],[full,arm('n',(128,240),(128,6),'service')]):
        chunks = build(cells)
        overlay = layers(chunks)
        assert overlay and all(c['m']==pv.PREFIX+'new' for c in overlay)
        assert overlay==layers(build(cells[::-1]))
        # A small circle inside the junction is covered by exactly one
        # approach at each probe. Test both directions across a map split.
        for delta in (-2.,2.):
            q = np.array([128.+delta,129.])
            hits = 0
            for c in overlay:
                a,b = np.array(c['n'])[[0,-1],:2]
                along = (b-a)/np.linalg.norm(b-a)
                s = (q-a)@along
                if 0<s<np.linalg.norm(b-a) and np.linalg.norm(q-a-s*along)<c['w']/2:
                    hits += 1
                    if all(c is not south for c in cells):
                        assert abs(along[0])>.99
            assert hits==1,(hits,cells)
        # Inspect the actual exported opacity coordinates at the centre.
        p,tri,uv,mats,mi,fade = roadmesh.build(MOS,chunks,elev,(0.,0.,0.),clip=(0.,0.,256.,256.))
        ix = np.unique(tri[mi==mats.index(pv.PREFIX+'new')])
        mid = ix[(np.abs(p[ix,:2]-128)<5.5).all(axis=1)]
        assert len(mid) and np.allclose(fade[mid,1],.5,atol=.001),fade[mid]
    print('Split, unsplit, T and four-way surfaces retain one fully visible layer')


def cover_alpha():
    with Image.open('textures/bne_rd_details.color.png') as image:
        cell = np.asarray(image)[:512,:512]
        y,x = np.indices(cell.shape[:2])
        r = np.hypot(x-256,y-256)
        assert cell[r>175,3].max()==0
        assert cell[r<118,3].mean()>210
        assert cell[(r>140)&(r<150),3].mean()<55
        assert cell[cell[:,:,3]==0,:3].min()>80
    print('Circular manhole, feathered edge and neutral transparent padding passed')


if __name__=='__main__':
    import_sizes()
    continuity()
    cuts()
    junction_surfaces()
    cover_alpha()
