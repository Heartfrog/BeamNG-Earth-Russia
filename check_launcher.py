"""Launcher integration checks using only disposable user settings."""
import io, json, os, sys, subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import launcher as app
import prepare

prepare.build()
sys.path.insert(0,str(app.RUNTIME/'server'))
import experimental as ex
import srvrestart as sr


def check_settings(user,settings):
    base={'BNE_PS_FLATS':'russia','BNE_ROAD_RELIEF':'mild'}
    for data in (None,'{',json.dumps({'version':5,**dict.fromkeys(ex.IDS,True)}),
                 json.dumps({'version':5,**dict.fromkeys(ex.IDS,False)})):
        if data is not None:
            settings.write_text(data,'utf8')
        env=app.server_environment(user,base)
        assert not settings.exists() if data is None else settings.read_text('utf8')==data
        view,fixed=sr.start_view(user,env)
        assert sr.restartable(env) and not fixed
        d=ex.read_settings(user)
        for sid,entry,_ in ex.FEATURES:
            assert view[sid]==ex.effective(d,sid)==ex.env_effective(env,sid),sid
            assert all((k in env)==view[sid] for k in entry),sid
        assert env['BNE_ROAD_RELIEF']=='mild' and len(base)==2
    settings.write_text(json.dumps(dict(version=5,roadSigns=False,expNlRoadSigns=True,
        expWinter=False,expLocalSnow=True,groundGrid='2',groundSource='photos',expRoadBumps=True)),'utf8')
    env=app.server_environment(user,dict(base,BNE_BUMPS='0'))
    view,fixed=sr.start_view(user,env)
    assert not view['expLocalSnow'] and not view['expNlRoadSigns']
    assert 'expRoadBumps' in fixed and not view['expRoadBumps']
    assert env[sr.GROUND_ENV]=='2' and env[sr.GEN_GROUND_ENV]=='off'
    print(len(ex.IDS),'switches, defaults, dependencies, ground and overrides passed')


def check_restarts(user,settings):
    settings.write_text('{"version":5,"expSurfaceOverlay":true}', 'utf8')
    seen=[]
    def child(*args,env,**kwargs):
        seen.append(env)
        # The real child reads its environment before importing any road modules.
        if len(seen)==1:
            settings.write_text('{"version":5,"expSurfaceOverlay":false}', 'utf8')
        proc=stub.return_value.__enter__.return_value
        proc.stdout=[b'child running\n']
        proc.wait.return_value=sr.EXIT_CODE if len(seen)==1 else 17
        return stub.return_value
    with patch.dict(os.environ,{'BNE_ROAD_RELIEF':'off'},clear=True), \
            patch.object(app.subprocess,'Popen') as stub, patch('builtins.print'):
        stub.side_effect=child
        log=io.BytesIO()
        assert app.supervise(user,user/'cache',log)==17
        assert len(seen)==2 and seen[0]['BNE_SURFACE_V2']=='on' and 'BNE_SURFACE_V2' not in seen[1]
        assert seen[1]['BNE_ROAD_RELIEF']=='off' and len(sr.Limiter.from_env(seen[1]).times)==1
        assert log.getvalue().count(b'child running')==2
        stub.side_effect=None
        stub.return_value.__enter__.return_value.wait.return_value=sr.EXIT_CODE
        stub.reset_mock()
        assert app.supervise(user,user/'cache',log)==sr.EXIT_CODE
        assert stub.call_count==sr.MAX_RESTARTS+1
    print('Settings reloaded, restart budget enforced, normal failures returned')


def check_roads(user,settings):
    settings.write_text(json.dumps(dict(version=5,expSurfaceOverlay=True,expWearStrips=True,
        expRoadBumps=True,expRoadRevamp=True,expNewSidewalks=True,expRailCollide=True)), 'utf8')
    base={k:v for k,v in os.environ.items() if not k.startswith(('BNE_','BNGE_'))}
    base['BNE_PS_FLATS']='russia'
    env=app.server_environment(user,base)
    subprocess.run([sys.executable,'-c',"""
from check_pavement import *
import bumps,railways,sidewalks,roadrelief as rr,roadsurf3
assert roadwear.STRIPS_ON and roadwear.SURFACE_V2 and bumps.SCALE==1
assert railways.RAIL_COLLIDE and sidewalks.V2 and roadsurf3.ON
native={look['m'] for look in roadwear.LOOKS_V2.values()}
standard,_=tile('asphalt','good')
assert native.intersection(c['m'] for c in standard)
for surface in ['asphalt','concrete:plates']:
    ch,_=tile(surface,'bad')
    assert layers(ch)
    assert not (native|{'bne_spot_manhole'}).intersection(c['m'] for c in ch)
    assert any(c['m']=='line_white' for c in ch)
    p,tri,*_=roadmesh.build(MOS,ch,elev,(0.,0.,0.),clip=(0.,0.,256.,256.))
    assert len(tri) and np.isfinite(p).all()
outside,_=tile('asphalt','bad',frame=JP)
assert not layers(outside) and native.intersection(c['m'] for c in outside)
depth=np.array([-.06,-.06,.03,.03])
with patch.object(bumps,'offsets',return_value=(np.array([-.04,.01,.04,-.02]),None)):
    assert np.allclose(rr._remaining_damage(MOS,street,np.zeros((4,2)),depth),[-.02,-.06,0,.03])
from check_roadrelief import sampler
a,b,_=MOS.enu_to_geodetic(np.arange(0,255),np.full(255,129.),0.)
dz=sampler('asphalt')(a,b)
assert np.isfinite(dz).all() and -.08<=dz.min()<0
print('Native road settings, regional overlay exclusions and bump blending passed')
"""],cwd=app.ROOT,env=env,check=True)


if __name__=='__main__':
    with TemporaryDirectory() as root:
        user=Path(root)
        settings=user.joinpath(*ex.SETTINGS_FILE)
        settings.parent.mkdir()
        check_settings(user,settings)
        check_restarts(user,settings)
        check_roads(user,settings)
