"""Check facade assignments, exported CDAE bindings and the actual 1.11.5 Lua light cycle."""
from pathlib import Path
import io, json, os, sys, tempfile, zipfile
from PIL import Image
from lupa.luajit21 import LuaRuntime
import numpy as np
import launcher, prepare

os.environ['BNE_PS_FLATS']='russia'
prepare.build()
sys.path.insert(0,str(prepare.RUN/'server'))
import nightwindows as nw, buildings as b, cdae, geodesy


def example(lat,lon):
    ring=np.array([[25.,25.],[59.,25.],[59.,39.],[25.,39.]])
    spec=b.plan(ring,dict(num_floors=5,height=16.25,roof_shape='flat',**{'class':'apartments'}),lat=lat,lon=lon)
    spec.front=0
    geo=geodesy.EnuFrame(lat,lon)
    tile,_=b.road_tile(geo,0,0,None,lambda la,lo:np.zeros_like(la),items=[(spec,0.,0.)],entries=[],radii=[])
    return tile[0][0]


def geometry():
    for lat,lon in [(55.75,37.62),(53.90,27.56),(50.45,30.52),(41.70,44.80),
                    (40.18,44.51),(40.39,49.85),(43.23,76.94),(42.88,74.59),(41.32,69.22),(37.96,58.32),(47.01,28.86)]:
        mesh=example(lat,lon)
        lit=nw.select(mesh)
        assert all(np.array_equal(mesh[i],lit[i]) for i in (0,1,2,5))
        assert np.array_equal(lit[3],nw.select(mesh)[3])
        ix=np.flatnonzero(lit[3]!=mesh[3])
        if lat==47.01:assert "bne_md_homes_lit" in {lit[4][i] for i in lit[3]}
        if lat==37.96:assert "bne_tm_homes_lit" in {lit[4][i] for i in lit[3]}
        assert len(ix)>0 and len(ix)%2==0 and np.all(ix[::2]+1==ix[1::2])
        assert all(lit[4][lit[3][i]]==mesh[4][mesh[3][i]]+'_lit' for i in ix)
        with tempfile.TemporaryDirectory() as td:
            path=str(Path(td)/'sample.cdae')
            b.write(path,mesh)
            exported={a['name'] for a in cdae.read(path)['materials']}
            assert {lit[4][i] for i in lit[3]}<=exported
            b.write(path,mesh[:6],collision_only=True)
            assert not {a['name'] for a in cdae.read(path)['materials']}.intersection(
                key+'_lit' for key in nw.profiles())
        if lat==55.75:
            def rooms(m):
                p,_,t,ids,names,_=m[:6]
                return {tuple(np.round((p[a]+p[c])*.5,2)):names[ids[i]] for i,(a,_,c) in enumerate(t)
                        if names[ids[i]].startswith('bne_ps5_flats') and c==a+2}
            near,far=rooms(lit),rooms(lit[6])
            common=near.keys()&far.keys()
            assert len(common)>30 and all(near[k]==far[k] for k in common)
            print(len(common),'identical facade positions checked across LODs')
    print('Regional building exports and unchanged collision materials passed')


def maps():
    added=json.loads((launcher.ASSETS/'materials.json').read_bytes())
    files=launcher.night_materials(added)
    for name,cfg in nw.profiles().items():
        stage=added[name+'_lit']['Stages'][0]
        assert stage['emissiveFactor']==[0,0,0] and stage['emissiveMap'].endswith(cfg['maps'][0])
        assert stage['baseColorMap']==added[name]['Stages'][0]['baseColorMap']
        previous=None
        for file in cfg['maps']:
            with Image.open(launcher.ROOT/'textures'/file) as im:
                assert im.width==im.height and im.width in (512,1024)
                pixels=np.asarray(im)
                assert pixels.any()
                if previous is not None:assert (pixels<=previous).all()
                previous=pixels
                g=cfg['grid']
                occupied=pixels.reshape(g,im.height//g,g,im.width//g,3).any(axis=(1,3,4))
                assert set(np.flatnonzero(occupied))<=set(cfg['cells'])
    print(len(files),'masks verified for',len(nw.profiles()),'facade materials')


def cycle():
    lua=LuaRuntime()
    g=lua.globals()
    z=zipfile.ZipFile(io.BytesIO(launcher.welcome_zip()))
    g.jsonReadFile=lambda path:lua.table_from(json.loads(z.read(path.lstrip('/'))),recursive=True)
    mod=lua.execute(z.read('lua/ge/extensions/bneWelcome.lua'))
    mod.onUpdate(1)
    night=lua.execute((launcher.SOURCE/'lua/ge/extensions/beamngEarth/nightlights.lua').read_bytes())
    g.package.loaded['beamngEarth/nightlights']=night
    lua.execute("""
        clock=0
        os.clockhp=function() clock=clock+2 return clock end
        core_environment={getLightState=function() return {isNight=dark} end,
                          getTimeOfDay=function() return {time=(hour-12)/24} end}
        mats={}
        scenetree={findObject=function(name)
            if not mats[name] then
                mats[name]={count=0,setField=function(self,k,i,v) self[k]=v end,
                    flush=function() end,reload=function(self) self.count=self.count+1 end}
            end
            return mats[name]
        end}
    """)
    mod.onUpdate(1)
    assert night.MATERIALS['bne_bld_facade'][2]==200
    night.LIGHTS_S=1e20
    for hour,dark,step in [(12,False,0),(21,True,1),(0,True,2),(4,True,3),(7,True,1),(9,False,0)]:
        g.dark,g.hour=dark,hour
        night.update()
        for key,cfg in nw.profiles().items():
            mat=g.mats[key+'_lit']
            assert mat and (mat.emissiveFactor=='1 1 1')==dark
            if dark:
                assert float(mat.emissiveIntensityNits)==cfg['nits']
                assert (mat.emissiveMap or night.MAPS[key+'_lit'][1]).endswith(cfg['maps'][step-1])
        count=mat.count
        night.update()
        assert mat.count==count
    assert night.errors==0
    print('Stock Lua day, dusk, late night, pre-dawn, morning and reload checks passed')


if __name__=='__main__':
    maps()
    geometry()
    cycle()
