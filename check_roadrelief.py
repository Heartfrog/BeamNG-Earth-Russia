"""Collision export, seam, exclusion, visual alignment and cache checks for 1.11.5."""
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from check_pavement import MOS, JP, np, way, elev, roads, roadmesh, pv
import blockcache, heightmap, roadrelief as rr


class EmptyTunnels:
    def parts(self,*args):
        return []


def sampler(surface,quality='bad',cls='residential',frame=MOS,path=None):
    if path is None:
        path = np.array([[-40.,128.,0.],[560.,128.,0.]])
    f = way(frame,surface,quality,cls,path)
    cell = lambda key:f
    def drawn(la,lo):
        return roads.block_arch_raise(EmptyTunnels(),cell,frame,la,lo,elev(la,lo),(-64,-64,640,320))
    return drawn


def exported(folder,drawn,cx,cy,size,chunks=None):
    keep = {}
    meta = heightmap.generate(MOS,drawn,str(folder/'block.png'),cx,cy,ground_at=(),
                              q=1/64,size=size,keep=keep,chunks=chunks)
    path = folder/'block.ter'
    heightmap.write_ter(str(path),keep['qgrid'],None,['Asphalt'])
    data = path.read_bytes()
    assert data[0]==9 and int.from_bytes(data[1:5],'little')==size
    heights = np.frombuffer(data,dtype='<u2',count=size**2,offset=5).reshape(size,size)
    assert np.array_equal(heights,keep['qgrid'])
    return heights*meta['q']+meta['zBase'],meta,heights


def physics(folder,kind):
    step = heightmap.SQUARE
    size = int(256/step)
    fn = sampler(kind)
    smooth,_,_ = exported(folder,elev,128,128,size)
    ground,info,grid = exported(folder,fn,128,128,size,heightmap.ChunkCache())
    dz = ground-smooth
    assert -.09<=dz.min()<-.02 and dz.max()<=.05
    assert dz.max()>0 if kind=='concrete:plates' else dz.max()==0
    assert not np.any(dz[np.abs(np.arange(size)*step-128)>3.5])
    j,i = np.unravel_index(np.argmin(dz),dz.shape)
    h = heightmap.height_at(grid,info['zBase'],info['maxHeight'],128,128,i*step,j*step)
    assert abs(h-ground[j,i])<1e-5
    # Fresh overlapping block from a different job, including the patch boundary.
    wide,_,_ = exported(folder,sampler(kind),256,256,2*size)
    assert np.array_equal(wide[:size,:size],ground)
    xy = np.column_stack([v.ravel() for v in np.meshgrid(np.arange(200,320,step),np.arange(124,134,step))])
    skin = roadmesh.drawn_ground(MOS,sampler(kind),xy,q=1/64,cell=step)
    assert np.allclose(skin,wide[(xy[:,1]/step).astype(int),(xy[:,0]/step).astype(int)],atol=1e-6)
    print(kind,'grid',step,'m, changed nodes',np.count_nonzero(dz),'range cm',100*dz.min(),100*dz.max())


def checks():
    la,lo,_ = MOS.enu_to_geodetic(*np.meshgrid(np.arange(512.),np.arange(124.,133.)),0.)
    for args in [('asphalt','good'),('concrete:plates','excellent'),('asphalt','bad','motorway'),
                 ('asphalt','bad','trunk'),('concrete','bad','primary'),('gravel','bad')]:
        z = sampler(*args)(la,lo)
        if len(args)>2 and args[2] in ('motorway','trunk'):
            # A shoulder strip can now affect the outermost samples, never the lane centre.
            assert not z[2:-2].any() and z.min()>=-.022,args
        else:
            assert not z.any(),args
    assert not sampler('asphalt',frame=JP)(*JP.enu_to_geodetic(np.arange(512.),128.,0.)[:2]).any()
    for kind in ('bridge','tunnel'):
        with patch.object(roads,'level_ranges',return_value=[(0.,1.,kind)]):
            assert not sampler('asphalt')(la,lo).any()
    fn = sampler('asphalt')
    ref = fn(la,lo)
    assert ref.min()<-.035
    rules = lambda: blockcache.ground_rules(True,None,None,None,None,None,None)
    normal = rules()
    with patch.dict(os.environ,BNE_ROAD_RELIEF='mild'):
        assert rules()!=normal and np.allclose(fn(la,lo),ref*.55)
    with patch.dict(os.environ,BNE_ROAD_RELIEF='off'):
        assert rules()!=normal and not fn(la,lo).any()
    with patch.dict(os.environ,BNE_PS_FLATS='off'):
        assert not fn(la,lo).any()
    assert not sampler('asphalt',path=np.array([[100.,128.,0.],[114.,128.,0.]]))(la,lo).any()
    a = way(MOS,'concrete:plates','bad','residential',np.array([[0.,128.,0.],[512.,128.,0.]]))
    b = way(MOS,'asphalt','good','secondary',np.array([[104.,0.,0.],[104.,280.,0.]]),'cross')
    with patch('mapcells.cells_for_frame_box',return_value=[0,1]):
        dz = rr._patch(MOS,lambda i:[a,b][i],0,0,1.)
        assert dz.any() and not dz[:,100:109].any()
    assert rr._patch(MOS,lambda k:None,0,0,1.) is None
    def unavailable(k):
        raise OSError('offline')
    assert rr._patch(MOS,unavailable,0,0,1.) is None


def art():
    import make_pavement as m
    for kind,marks in rr.PITS.items():
        seed = 5700+m.STYLES.index(kind)
        m.rand,m.rng = m.random.Random(seed),np.random.default_rng(seed)
        with patch.object(m,'chip',wraps=m.chip) as chip:
            m.texture(kind)
            assert set(marks)<={call.args[1:3] for call in chip.call_args_list}


if __name__=='__main__':
    with patch.dict(os.environ,BNE_ROAD_RELIEF='normal'), TemporaryDirectory() as folder:
        checks()
        for kind in ('asphalt','concrete:plates'):
            physics(Path(folder),kind)
        art()
    print('Terrain export, ground mesh, patch boundaries, cache switches and exclusions passed.')
