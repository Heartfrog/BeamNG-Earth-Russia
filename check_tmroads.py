"""Turkmen surface, paint, terrain and elevated toll structure regression tests."""
from check_pavement import tile,layers,roadmesh,roads,rp,pv,geodesy,np,elev,urban,way
from check_roadcontinuity import build,road
from check_geroads import b,Job,verify
from check_roadrelief import sampler,exported,heightmap
from tempfile import TemporaryDirectory
from pathlib import Path
import tmawtart as art,tmroads,tmpavement as tm,surface,roadrelief,tjpavement
from unittest.mock import patch

ASH=geodesy.EnuFrame(37.913,58.378)
ARK=geodesy.EnuFrame(38.059,58.07)
DES=geodesy.EnuFrame(39.62,58.32)
def strip(f,cls='residential',n=2,mark='',quality='excellent'):
    return build([road('fresh',[[12,128],[238,128]],cls,n,mark,quality,f)],f)

def paint():
    for f in (ASH,ARK,geodesy.EnuFrame(55.754,37.627),geodesy.EnuFrame(38.57,68.78)):
        ch=strip(f)
        mat='bne_wear_var_rs_new'
        assert any(c['m']==mat for c in ch)
        p,tri,_,m,ids,_=roadmesh.build(f,ch,elev,(0.,0.,0.))
        def height(name):return np.median(p[np.unique(tri[ids==m.index(name)]),2])
        assert m.index('bne_rs_fresh_white')>m.index(mat) and height('bne_rs_fresh_white')>height(mat)+.008
        assert not any(c['m']=='line_white' for c in strip(f,mark='no'))
    for f in (ASH,ARK):
        ch=strip(f,'secondary',4,quality='')
        assert layers(ch)[0]['m'].endswith('_new')
        assert sum(c['m']=='line_white' for c in ch)>10
        assert not any(c['m']=='bne_rd_flaked' for c in ch)
    assert not rp.mapped_lanes(roads.Spec(4.5,'paved',True,'residential',False,lanes=2),{},4.5,2,True)
    print('Fresh centre lines, no-marking exclusions and mesh order passed')

def arkadag_markings():
    """Keep fresh markings above triangulated pavement after clipping, then export the client mesh."""
    import json,cdae
    from PIL import Image
    frame=geodesy.EnuFrame(38.06841,58.06388)
    f=road('avenue',[[12,174],[90,137],[138,113],[201,94],[242,89]],
           'primary',6,'','',frame)
    ch=build([f],frame)
    white=[c for c in ch if c['m']=='line_white']
    assert white and all(c.get('rs_fresh') for c in white)
    assert {3.,6.4} <= {c['tl'] for c in white}
    mat='bne_rs_fresh_white'
    record=json.loads(Path('server/ps_assets/materials.json').read_bytes())[mat]
    assert record['mapTo']==mat and record['translucent'] is False
    with Image.open('textures/'+mat+'.color.png') as im:
        assert im.mode=='RGB' and np.asarray(im).mean()>210
    def slope(la,lo):
        x,y,_=frame.geodetic_to_enu(la,lo,0.)
        return 232.-.009*x+.004*y+.012*np.sin(x/12.)
    def skin(rows):
        return roadmesh.build(frame,rows,slope,(0.,0.,0.),.025,clip=(0.,0.,256.,256.),
                              follow=True,q=1/128,drawn=slope)
    old=skin([dict(c,rs_fresh=False) for c in ch])
    new=skin(ch)
    def xyz(mesh,name):
        p,t,_,m,ids=mesh[:5]
        return p[t[ids==m.index(name)]]
    delta=xyz(new,mat)-xyz(old,'line_white')
    # roadmesh._shared merges vertices within a 0.1 mm grid.
    assert np.allclose(delta,[0.,0.,.009],atol=.0001)
    asphalt='bne_wear_var_rs_new'
    assert np.array_equal(xyz(new,asphalt),xyz(old,asphalt))
    assert mat not in old[3] and 'line_white' not in new[3]
    assert roadmesh.overlay_material(mat)
    snow=skin([dict(c,m='bne_rs_line_white_k1') if c['m']=='line_white' else c for c in ch])
    assert mat not in snow[3] and 'bne_rs_line_white_k1' in snow[3]
    with TemporaryDirectory() as tmp:
        path=str(Path(tmp)/'avenue.cdae')
        roadmesh.write(path,new,materials=[m if m.startswith('bne_rs_') else 'bne_rs_local_'+m for m in new[3]])
        names=[m['name'] for m in cdae.read(path)['materials']]
        assert mat in names and 'bne_rs_local_'+asphalt in names
    print('Arkadag six-lane bend, clipped terrain, local materials and winter remapping passed')


def roads_test():
    f=geodesy.EnuFrame(38.163293,58.39967)
    road0=np.asarray(tmroads.data()['main'][0])[:,::-1]
    assert tmroads.aligned(road0) and not tmroads.aligned(road0+[.15,.05])
    from types import SimpleNamespace
    feat=SimpleNamespace(lonlat=road0,attrs={},coord_off=[0,len(road0)],ring_off=[0,1],part_off=[0,1])
    cols=dict(osm_lanes=[np.nan],has_w=[False],osm_w=[np.nan])
    sp=roads.Spec(8.,'paved',False,'motorway',True)
    assert tm.lanes(feat,[sp],cols)[0].lanes==3
    for other in [sp._replace(lanes=2),sp._replace(oneway=False),sp._replace(link=True)]:
        assert tm.lanes(feat,[other],cols)[0]==other
    for kind,cls,frame,key in [('asphalt','motorway',f,'new'),('asphalt','primary',DES,'weathered'),
                               ('dirt','track',DES,'sand'),('gravel','track',DES,'gravel'),
                               ('asphalt','secondary',geodesy.EnuFrame(37.83,58.34),'weathered')]:
        ch,_=tile(kind,'',cls,frame)
        mats=[c['m'] for c in ch]
        assert ('bne_tm_track' if key=='sand' else pv.PREFIX+key) in mats or (key=='weathered' and pv.PREFIX+'repaired' in mats),(key,set(mats))
    assert not layers(tile('asphalt','','primary',ASH,tier=0)[0])
    assert not layers(tile('asphalt','','primary',geodesy.EnuFrame(35.68,51.39))[0])
    for k,(w,d,h) in art.SIZE.items():
        j=Job(k,np.zeros(2),np.array([1.,0.]),0.,w)
        for lite in (True,False):verify(art.mesh(b,[j],np.zeros(2),lite))
        if k=='toll':
            m=art.mesh(b,[j],np.zeros(2),True,True)
            verify(m,True)
            p=m[0][m[2]]
            assert all(t[:,2].min()>5.9 or t[:,0].min()>w/2-1.4 or t[:,0].max()<-w/2+1.4 for t in p)
    print('Road classes, borders, settings and toll clearance passed')

def physics():
    step=heightmap.SQUARE
    n=int(256/step)
    with TemporaryDirectory() as folder:
        folder=Path(folder)
        for kind,cls,quality in [('dirt','track',''),('gravel','track',''),('concrete:plates','unclassified','bad'),('asphalt','residential','bad')]:
            drawn=sampler(kind,quality,cls,DES)
            with patch("check_roadrelief.MOS",DES):h,_,_=exported(folder,drawn,128,128,n)
            p=h[n//2-3:n//2+4]
            assert .01<np.ptp(p)<.18,(kind,np.ptp(p))
            print(kind,'height range in cm',round(np.ptp(p)*100,2))
    X,Y=np.meshgrid(np.arange(650),np.arange(126,131))
    y,x=DES.enu_to_geodetic(X,Y,0.)[:2]
    idx=np.full(y.shape,surface.DIRT)
    idx[0]=surface.ASPHALT
    before=np.full(y.shape,surface.GRASS)
    after=tm.traction(idx,before,dict(lat=y,lon=x))
    assert np.any(after==surface.SAND) and np.all(after[0]==surface.ASPHALT) and np.any(after==surface.DIRT)
    with patch.object(roadrelief,'strength',return_value=0.):
        assert np.array_equal(tm.traction(idx,before,dict(lat=y,lon=x)),idx)
    Z=[sampler(k,'','track',DES)(y,x) for k in ('dirt','gravel')]
    assert (Z[0]-Z[1]).max()>.03
    assert list(tjpavement.junctions([('a',roads.Spec(4,'paved',False,'unclassified',False),np.array([[0,0],[40,0]]),0),
        ('b',roads.Spec(4,'gravel',False,'track',False),np.array([[40,0],[80,0]]),0)]))==[('b',0)]
    print('Surface contacts, sand mask, drifts and road transitions passed')
if __name__=='__main__':
    paint();arkadag_markings();roads_test();physics()
