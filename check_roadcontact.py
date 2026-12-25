"""Exercise the four physical detail types through the 1.11.5 .ter and road mesh pipelines."""
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch
import os
from check_roadrelief import MOS, JP, EmptyTunnels, exported, way, elev, roads, roadmesh, heightmap, np
from check_pavement import urban
from check_roaddetail import ids
import blockworker, drivefeat, mapcells, railways, roadrelief as rr


def exercise(folder,highway=False,fid='0'):
    step = heightmap.SQUARE
    size = int(256/step)
    def ix(m):
        return int(round(m/step))
    cls = 'motorway' if highway else 'residential'
    line = np.array([[0.,128.,0.],[256.,128.,0.]])
    f = way(MOS,'asphalt','good',cls,line,fid)
    f.attrs.update(osm_lanes=np.array(['2']),osm_maxspeed=np.array(['100' if highway else '40']))
    rail = way(MOS,'','','rail',np.array([[190.,0.,0.],[190.,256.,0.]]),'track')
    rail.attrs.update(subtype=np.array(['rail']),osm_railway=np.array(['rail']))
    lat,lon,_ = MOS.enu_to_geodetic(72.,128.,0.)
    tags = {'traffic_calming':'hump'}
    md = SimpleNamespace(drive_tags=SimpleNamespace(nodes=lambda *args:[(123,lon,lat,tags)]))
    urb = None if highway else urban
    st = SimpleNamespace(md=md,surface=SimpleNamespace(urban=urb))
    cells = [f,rail]
    def drawn(la,lo):
        return roads.block_arch_raise(EmptyTunnels(),lambda i:cells[i],MOS,la,lo,elev(la,lo),(0,0,256,256))
    with patch.object(blockworker,'_st',return_value=st), patch.object(mapcells,'cells_for_frame_box',return_value=[0,1]):
        ch = roads.build_tile(MOS,0,0,cells,elev,urb,walks=[],wear=2,drive={'nodes':[(72.,128.,tags,123)]})
        index = ids(ch)
        assert (7 if fid=='0' else 8) in index
        base = exported(folder,elev,128,128,size)[0]
        ground = exported(folder,drawn,128,128,size,heightmap.ChunkCache())[0]
        dz = ground-base
        assert -.04<=dz.min() and dz.max()<.1
        # Vertex heights of the draped road and quantised collision file must agree.
        xy = np.column_stack([v.ravel() for v in np.meshgrid(np.arange(8,246,step),np.arange(120,138,step))])
        skin = roadmesh.drawn_ground(MOS,drawn,xy,q=1/64,cell=step)
        assert np.allclose(skin,ground[(xy[:,1]/step).astype(int),(xy[:,0]/step).astype(int)],atol=1e-6)
        line_z = dz[ix(128)]
        crossing = line_z[ix(186):ix(196)]
        assert .015<=crossing.max()<.05
        if step==1:
            assert crossing[3]>crossing[4] and crossing[5]>crossing[4]
        if highway:
            assert 5 in index and 9 not in index and 0 not in index
            strip = dz[ix(120):ix(136),ix(8):ix(114)]
            assert np.count_nonzero(np.diff(strip.min(axis=0)))>=10
            assert not line_z[:ix(180)].any() and not dz[:ix(120)].any()
            print('Shoulder elevation changes',np.count_nonzero(np.diff(strip.min(axis=0))))
        else:
            assert 9 in index and 0 in index
            assert .06<=line_z[ix(72)]<.09 and line_z[ix(76)]==0
            covers = []
            for ch0 in ch:
                if ch0['m']=='bne_rd_details':
                    for i,k in enumerate(ids([ch0])):
                        if k==0:
                            x,y = np.mean(ch0['poly'][4*i:4*i+4],axis=0)[:2]
                            covers.append(dz[ix(y),ix(x)])
            assert covers and min(covers)<0
            print('Grid',step,'m | rail panel',fid,'| hump, lowest cover and rail peak in cm',
                  np.round(np.array([line_z[ix(72)],min(covers),crossing.max()])*100,2))
        with patch.dict(os.environ,BNE_ROAD_RELIEF='off'):
            assert np.array_equal(exported(folder,drawn,128,128,size)[0],base)
        with patch.dict(os.environ,BNE_ROAD_RELIEF='mild'):
            mild = exported(folder,drawn,128,128,size)[0]-base
            assert np.max(abs(mild))<=np.max(abs(dz))
        with patch.object(drivefeat,'CALMING',True),patch.object(railways,'RAIL_COLLIDE',True):
            z = rr._patch(MOS,lambda i:cells[i],0,0,step)
            assert not z[ix(128),ix(68):ix(78)].any() and not z[ix(128),ix(186):ix(196)].any()
        assert rr._patch(JP,lambda i:cells[i],0,0,step) is None
        # Without mapped nodes and track data, the hump and rail heights disappear.
        with patch.object(md.drive_tags,'nodes',return_value=[]):
            z = rr._patch(MOS,lambda i:f,0,0,step)
            assert z is not None and not z[ix(128)].any()


if __name__=='__main__':
    with TemporaryDirectory() as tmp, patch.dict(os.environ,BNE_ROAD_RELIEF='normal'), \
            patch.object(drivefeat,'CALMING',False),patch.object(railways,'RAIL_COLLIDE',False):
        for fid in ('0','4'):
            exercise(Path(tmp),False,fid)
        exercise(Path(tmp),True)
    print('Contact sites, terrain file, mesh agreement, native exclusions and launch modes passed.')
