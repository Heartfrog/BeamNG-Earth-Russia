"""Exercise the prepared renderer with real road, deck, rail and traffic-calming inputs."""
import json
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace
from check_pavement import MOS,JP,street,elev,urban,np,roads,rp,roadmesh,pv,way,tile,geodesy
import roaddetail as rd
import railways


def ids(chunks):
    return [int(u*4)+4*int(4-v*4) for c in chunks if c['m']==rd.ATLAS for u,v in c['uvq'][::4]]


def render(fid='0',frame=MOS,cls='residential',quality='bad',town=True,speed=True,marks=True,hump=True,tier=2):
    f = way(frame,'asphalt',quality,cls,np.array([[0.,130.,0.],[245.,130.,0.]]),fid)
    f.attrs['osm_lanes'] = np.array(['2'])
    if speed:
        f.attrs['osm_maxspeed'] = np.array(['40' if town else '100'])
    if not marks:
        import railtags
        f.attrs[railtags.lane_attr('lane_markings')] = np.array(['no'])
    nodes = [(72.,130.,{'traffic_calming':'hump'},42)] if hump else []
    with patch.object(railways,'walk_cut_lines',return_value=[(np.array([[190.,0.],[190.,256.]]),2.)]):
        ch = roads.build_tile(frame,0,0,[f],elev,urban if town else None,walks=[],wear=tier,drive={'nodes':nodes})
    mesh = roadmesh.build(frame,ch,elev,(0.,0.,0.),clip=(0,0,256,256))
    assert np.isfinite(mesh[0]).all() and np.isfinite(mesh[2]).all()
    if ids(ch):
        assert rd.ATLAS in mesh[3]
    return ids(ch)


def integration():
    for cc in rp.PROFILES:
        _,_,y,x,_ = next(row for row in rp.data()[0] if row[0]==cc)
        frame = geodesy.EnuFrame(y,x)
        marks = render(frame=frame)
        assert 7 in marks and 0 in marks, (cc,marks)
        assert (13 in marks)==(cc in rd.SPEED), (cc,marks)
        assert (9 in marks)==(cc in ('RU','KZ'))
        assert (10 in marks)==(cc=='UA')
        assert set(marks).isdisjoint({11,12,14,15})
    assert not render(frame=JP) and not render(tier=0) and not render(tier=1)
    assert 13 not in render(speed=False) and 9 not in render(hump=False)
    assert not set(render('1',marks=False)) & {3,13}
    assert 5 in render('0',cls='motorway',quality='good',town=False)
    assert 5 not in render('0',cls='secondary',quality='good',town=False)
    assert 8 in render('4')
    assert 'bne_rd_flaked' in {c['m'] for c in tile('asphalt','bad')[0]}
    assert 4 in {k for i in range(10) for k in render(str(i),town=False)}
    assert {1,3,6} <= {k for i in range(12) for k in render(str(i),quality='intermediate')}
    print('Eight-country scope, explicit speed and hump gates, rail, wear and shoulder details passed')


def geometry():
    line = np.array([[0.,130.,0.],[146.,130.,0.]])
    next_line = np.array([[146.,130.,0.],[290.,130.,0.]])
    spec = street._replace(width=7.,cls='unclassified')
    net = [('a',spec,line,0.),('b',spec,next_line,0.)]
    sample = SimpleNamespace(detail=[('a',spec,line,'standard'),('b',spec,next_line,'repaired')])
    plan = rp.Plan(MOS,'RU')
    plan.remember([dict(a=[85,126,0],b=[85,134,0],w=.4)])
    out = []
    rd.add(sample,plan,out,roads._TileRoads(net),[],None,[],(0,0,256,256))
    assert ids(out).count(2)==4  # two tyre strips per approach
    for ch in out:
        for i,k in enumerate(ids([ch])):
            if k==2:
                a,b,c,d = np.array(ch['poly'][4*i:4*i+4])
                assert .25<np.linalg.norm(a-b)<.4 and np.isclose(np.linalg.norm(b-c),8.)
    for ch in out:
        for j,k in enumerate(ids([ch])):
            if k==6:
                q = np.asarray(ch['poly'][4*j:4*j+4])
                assert np.linalg.norm(q[0]-q[1])<spec.width*.5
    decks = roads._deck_chunks([('bridge',street,np.array([[30.,130.,8.],[348.,130.,8.]]),37.)],(0,0,256,256))
    joint = list(rd.joints(decks))
    assert len(joint)==1 and joint[0]['n'][0][0]<34
    mesh = roadmesh.build(MOS,decks+joint,elev,(0.,0.,0.),clip=(0,0,256,256))
    assert 'bne_rd_joint' in mesh[3] and abs(mesh[0][:,2].max()-8.012)<.001
    assert not list(rd.joints([dict(c,rs_hide=True) for c in decks]))
    assert not rd.rail_hits(sample.detail,[(line[:,:2]+[0.,2.],2.)])
    assert rd.rail_hits(sample.detail,[(np.array([[20.,0.],[50.,256.]]),2.)])[0][0][2]>.9
    ch = [dict(m='bne_spot_manhole',quads=1,poly=[[0,0,0],[1,0,0],[1,1,0],[0,1,0]])]
    rd.add(sample,plan,ch,roads._TileRoads(net),[],None,[],(0,0,256,256))
    assert not any(c['m']=='bne_spot_manhole' for c in ch)
    print('Control approaches, course transition, fixed deck height, tile cuts and oblique track passed')


def distribution():
    assert sum(len(pv.survey(cc)) for cc in rp.PROFILES)==13
    assert all(count>=20 and radius<=1100 for cc in rp.PROFILES for y,x,radius,count,bad in pv.survey(cc))
    sample = street._replace(urban=False,cls='residential',surf='asphalt')
    def count(cc,y,x):
        return sum(pv.select(sample,'asphalt','',2,True,pv.adjusted(cc,y,x,i/1000,True),.7)=='poor'
                   for i in range(1000))
    assert count('RU',65,130)>count('RU',53,45)
    assert count('UA',48.45,24.556)>count('UA',50,30)
    assert count('GE',42.7,43)>count('GE',41.7,43)
    assert count('KG',41,77)>count('KG',42.87,74.6)
    assert count('KZ',52,72)>count('KZ',46,65)
    assert count('AM',39.4,46)>count('AM',40,44)
    assert count('AZ',41.4,48)>count('AZ',40.4,49)
    assert count('BY',53.90,27.56)<=count('BY',53,27)
    print('Local surveys and regional fallback distributions passed')


def inputs():
    md = SimpleNamespace(_rd_nodes=SimpleNamespace(nodes=lambda *args:[(123,MOS.lon0,MOS.lat0,{'traffic_calming':'bump'})]))
    box = (0,0,256,256)
    d = rd.hump_inputs(md,MOS,box,None)
    assert len(d['rd_nodes'])==1 and d['rd_nodes'][0][-1]==123
    assert rd.hump_inputs(md,JP,box,None) is None
    assert rd.hump_inputs(SimpleNamespace(drive_tags=True),MOS,box,d) is d
    mats = json.loads(Path('server/ps_assets/materials.json').read_bytes())
    for key in (rd.ATLAS,'bne_rd_joint','bne_rd_flaked'):
        assert mats[key]['translucent'] and Path('textures/'+key+'.color.png').is_file()


if __name__=='__main__':
    distribution()
    inputs()
    geometry()
    integration()
