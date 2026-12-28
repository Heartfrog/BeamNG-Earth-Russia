"""Surface classification, draping, clipping and country tests against the prepared runtime."""
import json
from pathlib import Path
from PIL import Image
from check_roadpaint import MOS, JP, urban, elev, line, street, feature, geodesy, np, roadmesh, roads, rp
import regionalpavement as pv
import roadwear
from make_pavement import STYLES, PREFIX
from unittest.mock import patch


def way(frame, surface, smooth, cls, path, name='test'):
    f = feature(frame,path,fid=name)
    f.attrs.update(osm_surface=np.array([surface]),osm_smoothness=np.array([smooth]))
    f.attrs['class'] = np.array([cls])
    return f


def tile(surface,quality,cls='secondary',frame=MOS,tx=0,tier=2,extra=(),path=None,town=False):
    if path is None:
        path = np.array([[13.,128.,0.],[520.,128.,0.]])
    cell = way(frame,surface,quality,cls,path)
    near = []
    chunks = roads.build_tile(frame,tx,0,[cell,*extra],elev,urban if town else None,walks=[],wear=tier,roads_out=near)
    return chunks,near


def layers(chunks):
    return [c for c in chunks if c['m'].startswith(PREFIX)]


def classify():
    def pick(material,tag,quality,outer,roll,tier=2,cls='residential'):
        return pv.select(street._replace(surf=material,cls=cls),tag,quality,tier,outer,roll,.6)
    assert pick('asphalt','asphalt','excellent',True,.4)=='new'
    assert pick('asphalt','asphalt','good',True,.05)=='standard'
    assert pick('asphalt','asphalt','bad',False,.81)=='poor'
    assert pick('asphalt','asphalt','',True,.08)=='poor'
    assert pick('asphalt','asphalt','',False,.08)=='standard'
    assert pick('asphalt','asphalt','',True,.08,cls='motorway')=='standard'
    assert pick('concrete','concrete:plates','good',True,.01)=='slabs'
    assert pick('concrete','concrete:plates','bad',True,.9)=='broken'
    assert pick('concrete','concrete','good',False,.5,cls='motorway')=='concrete'
    assert pick('concrete','concrete','',True,.05,cls='motorway')=='concrete'
    assert pick('asphalt','asphalt','very_bad',True,.5,1)=='standard'
    assert pick('asphalt','asphalt','bad',True,.5,0) is None
    assert pick('concrete','concrete:lanes','bad',True,.35) is None
    assert pick('asphalt','asphalt','intermediate',True,.31)=='repaired'
    assert pick('asphalt','asphalt','intermediate',True,.8)=='weathered'
    for cc in rp.PROFILES:
        _,_,y,x,_ = next(r for r in rp.data()[0] if r[0]==cc)
        ch,_ = tile('asphalt','bad',frame=geodesy.EnuFrame(y,x))
        assert layers(ch) and any(c['m'] in ('bne_rs_worn','bne_rd_flaked') for c in ch),cc
    assert not layers(tile('asphalt','bad',frame=JP)[0])
    with patch.object(roadwear,'ENV_TIER',0):
        assert not layers(tile('asphalt','bad')[0])
    print('All supported countries, outskirts weighting, smoothness, road detail and exclusions passed')


def seams():
    for source,expected in [('asphalt','poor'),('concrete:plates','broken'),('concrete','broken'),
                            ('sett','setts'),('cobblestone','cobbles'),('paving_stones','pavers'),
                            ('gravel','gravel'),('compacted','gravel'),('dirt','earth'),('ground','earth')]:
        seam = []
        for x in (0,1):
            ch,_ = tile(source,'bad',tx=x)
            base = layers(ch)
            assert base and all(c['m'].startswith(PREFIX+expected) for c in base),(source,base[:1])
            if 'concrete' in source:
                assert not any(c['m']=='bne_crack_line' for c in ch)
            if expected in ('gravel','earth'):
                assert not any(c['m'].startswith('bne_dirt_') for c in ch)
            mesh = roadmesh.build(MOS,ch,elev,(0.,0.,0.),clip=(x*256,0,(x+1)*256,256))
            pts,tri,uv,mats,ids,fade = mesh
            assert np.isfinite(pts).all() and np.isfinite(uv).all() and np.isfinite(fade).all()
            assert mats[0].startswith(PREFIX) and tri.min()>=0 and tri.max()<len(pts)
            for i,m in enumerate(mats):
                if not m.startswith(PREFIX):
                    continue
                indices = np.unique(tri[ids==i])
                border = indices[np.abs(pts[indices,0]-256)<.001]
                if len(border):
                    seam.append((m,uv[border,1].mean()))
        assert len(seam)==2 and seam[0][0]==seam[1][0] and abs(seam[0][1]-seam[1][1])<1e-4,(source,seam)
    print('Adjacent road tiles have matching texture coordinates across ten input surface types')


def intersections():
    over = way(MOS,'asphalt','good','primary',np.array([[128.,1.,0.],[128.,256.,0.]]),'other')
    ch,network = tile('concrete:plates','bad',extra=[over])
    for c in layers(ch):
        if 'broken' in c['m']:
            xy = np.array(c['n'])[:,:2]
            assert np.all(xy[:,0]<124) or np.all(xy[:,0]>132)
    assert any('broken' in c['m'] for c in layers(ch))
    assert not layers(tile('grass','bad')[0])
    assert not layers(tile('asphalt','bad',tier=0)[0])
    assert not layers(tile('asphalt','bad',tier=1)[0])  # Basic uses the original asphalt
    assert any('concrete' in c['m'] for c in layers(tile('concrete','good',cls='motorway')[0]))
    path = np.array([[15.,130.,0.],[120.,130.,0.],[190.,150.,0.],[245.,172.,0.]])
    rough,net = tile('asphalt','bad',path=path)
    stock,baseline = tile('asphalt','bad',path=path,tier=0)
    assert net[0][1]==baseline[0][1] and np.array_equal(net[0][2],baseline[0][2])
    mesh = roadmesh.build(MOS,rough,lambda lat,lon:(lon-37.627)*2500.,(0.,0.,0.))
    assert np.ptp(mesh[0][:,2])>2 and np.isfinite(mesh[0]).all()
    print('Junction cuts, concrete motorway, hill draping and unchanged road specs passed')


def assets():
    mats = json.loads(Path('server/ps_assets/materials.json').read_bytes())
    for kind in STYLES:
        name = ('bne_rs_' if kind in ('blend','worn') else PREFIX)+kind
        mat = mats[name]
        assert mat['translucent'] and not mat['translucentZWrite']
        with Image.open('textures/'+name+'.color.png') as im:
            im.verify()
        for k,v in mat['Stages'][0].items():
            if k.endswith('Map'):
                assert (Path('textures')/v.split('/')[-1]).is_file()
    print(len(STYLES),'surface textures and mask files verified')


if __name__=='__main__':
    classify()
    seams()
    intersections()
    assets()
