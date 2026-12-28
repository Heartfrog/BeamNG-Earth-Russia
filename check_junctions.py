"""Regression scenes for signal approaches, through lanes and asphalt in regional tiles."""
from types import SimpleNamespace
from check_roadcontinuity import road, build, layers, JP, MOS, np, roads, roadmesh, elev, urban, railtags
from check_roadpaint import rp, geodesy
import regionaljunctions as rj
import secrossings
import json


def mapped(frame):
    # A pair of signal crossings, a signal, an explicit negative and a bare node.
    ll = np.array([[120.,128.],[136.,128.],[128.,128.],[70.,128.],[38.,128.]])
    lat,lon,_ = frame.enu_to_geodetic(*ll.T,0.)
    signal = {'crossing':'traffic_signals'}
    tags = [signal,signal,{},dict(signal,**{'crossing:markings':'no'}),{}]
    off = np.arange(6)
    class Infra(SimpleNamespace):
        def __len__(self):
            return len(self.ids)
    infra = Infra(ids=np.arange(5),coord_off=off,ring_off=off,part_off=off,lonlat=np.column_stack((lon,lat)),
                  attrs={'class':['crossing','crossing','traffic_signals','crossing','crossing'],
                         'tags':[json.dumps(t) for t in tags]})
    return secrossings.nodes(frame,[infra,infra])


def signals():
    import inspect
    import blockworker
    assert 'regionaljunctions.inputs(' in inspect.getsource(blockworker._tile_parts)
    box = (0.,0.,256.,256.)
    assert rj.inputs(None,JP,[],box,None,mapped(JP)) is None
    for cc in rp.PROFILES:
        _,_,lat,lon,_ = next(row for row in rp.data()[0] if row[0]==cc)
        frame = geodesy.EnuFrame(lat,lon)
        found = mapped(frame)
        drive = rj.inputs(None,frame,[],box,{'nodes':[]},found)
        assert len(drive['marks']['striped'])==2 and not found['striped'] and drive['nodes']==[]
        cells = [road('west',[[8,128],[128,128]],count=6,quality='excellent',frame=frame),
                 road('east',[[128,128],[249,128]],count=6,quality='excellent',frame=frame),
                 road('north',[[128,245],[128,128]],'tertiary',2,frame=frame)]
        for f in cells[:2]:
            f.attrs[railtags.lane_attr('lanes:forward')] = np.array(['3'])
        chunks = roads.build_tile(frame,0,0,cells,elev,urban,walks=[],wear=2,country=cc,drive=drive)
        wide=[c for c in layers(chunks) if c['w']>18]
        if cc in ('UZ','TJ','TM'):
            # The two six-lane approaches receive continuous fresh asphalt.
            assert len(wide)==2 and all(c['m']=='bne_wear_var_rs_new' for c in wide)
            assert sorted(c['fends'] for c in wide)==[[0,1],[1,0]]
        else:assert not wide
        lines = [np.array(c['n']) for c in chunks if c['m']=='line_white']
        through = [p for p in lines if np.ptp(p[:,0])>2. and abs(p[0,1]-128)<10.]
        assert through and all(p[:,0].max()<119 or p[:,0].min()>137 for p in through),cc
        bars = [p.mean(0) for p in lines if np.ptp(p[:,1])>8. and np.ptp(p[:,0])<.2 and 115<p[0,0]<141]
        assert len(bars)==2 and any(x<120 and y<128 for x,y,_ in bars) and any(x>136 and y>128 for x,y,_ in bars),(cc,bars)
        crossings = [c for c in chunks if c['m']=='crossing_white' and np.ptp(np.array(c['n'])[:,1])>18]
        assert len(crossings)==2,(cc,len(crossings))
        p,t,uv,*_ = roadmesh.build(frame,chunks,elev,(0.,0.,0.),clip=box)
        assert len(t) and np.isfinite(p).all() and np.isfinite(uv).all()
    print('Crossings, directional stop bars, clear junctions and road meshes passed in all registered countries')


def continuity():
    # A narrow service drive cuts right across the through way.
    main = road('main',[[8,128],[248,128]],count=6)
    side = road('side',[[81,45],[81,220]],'service',1)
    def dividers(cells):
        return {(round(float(p[0,1]),1),round(float(p[0,0]),1)) for c in build(cells)
                if c['m']=='line_white' for p in [np.array(c['n'])]
                if 77<p[0,0]<85 and abs(p[0,1]-128)>2 and np.ptp(p[:,0])>2.}
    assert len(dividers([main]))==4
    assert dividers([main])==dividers([main,side])
    def paint(mark):
        f = road('u',[[8,128],[248,128]],'unclassified',2,mark)
        return any(c['m']=='line_white' for c in build([f]))
    assert paint('') and not paint('no')
    def band(y):
        return {'a':np.array([0.,y,0.]),'b':np.array([7.,y,0.]),'w':3.}
    assert not rj.distinct([band(17.)],[band(24.)])
    assert len(rj.distinct([band(10.)],[band(24.)]))==1
    print('Driveway lane continuity, connector markings, explicit negatives and duplicate filtering passed')


if __name__=='__main__':
    signals()
    continuity()
