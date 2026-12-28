"""Integration checks against a clean 1.11.5 runtime and a disposable client."""
import os,sys,tempfile,subprocess,time,shutil
from pathlib import Path
import prepare,launcher
os.environ.update(BNE_PS_FLATS='russia',BNE_TELEMETRY='off')
prepare.build()
sys.path.insert(0,str(prepare.RUN/'server'))
import buildings as b,geodesy,streetkit,ps_flats as ps,numpy as np,russian,roads
box=roads.tile_bbox(0,0)
ring=np.array([[40.,55.],[86.,55.],[86.,69.],[40.,69.]])
lines=[(np.array([[0.,40.],[256.,40.]]),3.5,'residential',True)]
def ground(lat,lon):return np.zeros_like(lat)
def render(lat,lon,mode):
    ps.MODE=mode
    frame=geodesy.EnuFrame(lat,lon)
    items=[]
    for j,(name,floors) in enumerate([('apartments',9),('house',1),('garage',1),('industrial',2),('retail',2)]):
        s=b.plan(ring+[0,j*31],dict(num_floors=floors,height=floors*3,roof_shape='flat',**{'class':name}),lat=lat,lon=lon)
        items.append((s,0.,.1))
    props=b.doors(items,lines,0,0,ps_frame=frame,ps_box=box)
    result,_=b.road_tile(frame,0,0,None,ground,items=items,entries=[],radii=[],scenery=(lines,[],[],props,[]))
    return (str(props),str(result[1]),[tuple(a.tobytes() for a in mesh[:4]) for mesh in result[0]+[result[2]]])
for name,lat,lon,expected in [
    ('Moscow',55.75,37.62,True),('Vladivostok',43.12,131.89,True),('Kaliningrad',54.71,20.51,True),
    ('Yakutsk',62.03,129.73,True),('Minsk',53.90,27.56,True),('Brest',52.09,23.69,True),('Vilnius',54.69,25.28,False),('Warsaw',52.23,21.01,False),('Kyiv',50.45,30.52,True),
    ('Helsinki',60.17,24.94,False),('Narva',59.38,28.18,False),('Astana',51.16,71.43,True),
    ('Dushanbe',38.56,68.77,True),('Khujand',40.28,69.63,True),('Khorugh',37.49,71.55,True),
    ('Ashgabat',37.96,58.32,True),('Mary',37.6,61.835,True),('Bojnord',37.46,57.33,False),
    ('Kunduz',36.73,68.87,False),('Kashgar',39.47,75.99,False),
    ('Bishkek',42.87,74.57,True),('Osh',40.53,72.80,True),('Tashkent',41.31,69.28,True),('Khiva',41.38,60.36,True),
    ('Tbilisi',41.72,44.79,True),('Kutaisi',42.26,42.7,True),('Batumi',41.64,41.64,True),
    ('Yerevan',40.18,44.51,True),('Gyumri',40.79,43.85,True),('Goris',39.51,46.34,True),('Baku',40.41,49.87,True),('Nakhchivan',39.21,45.41,True),('Tabriz',38.08,46.29,False),('Kars',40.6,43.1,False),
    ('Comrat',46.30,28.65,True),('Cahul',45.905,28.196,True),('Soroca',48.159,28.293,True),('Orhei',47.38,28.82,True),('Balti',47.76,27.93,True),('Edinet',48.16,27.3,True),('Tiraspol',46.845,29.625,True),('Bender',46.825,29.48,True),('Chisinau',47.01,28.86,True),('Iasi',47.16,27.58,False),('Copenhagen',55.68,12.57,False),('Harbin',45.75,126.65,False)]:
    # These countries use dedicated renderers outside the shared street kit.
    streets=expected and name not in ('Yerevan','Gyumri','Goris','Baku','Nakhchivan','Astana','Bishkek','Osh','Dushanbe','Khujand','Khorugh','Tashkent','Khiva','Ashgabat','Mary','Comrat','Cahul','Soroca','Orhei','Balti','Edinet','Tiraspol','Bender','Chisinau')
    assert streetkit.inside(geodesy.EnuFrame(lat,lon),box)==streets,name
    assert (render(lat,lon,'russia')!=render(lat,lon,'off'))==expected,name
    print(name,'OK')
assert not ps.enabled(None,0,0)
assert not russian.contains(None,None)
assert not russian.interior(geodesy.EnuFrame(59.37,28.23),(-6000,-6000,6000,6000))
with tempfile.TemporaryDirectory(dir=prepare.RUN) as td:
    p=Path(td)
    user=p/'mock'
    client=user/'mods/unpacked/beamng_earth'
    shutil.copytree(launcher.SOURCE,client)
    dest=client/launcher.REL
    dest.mkdir(parents=True)
    mat=dest/'buildings.materials.json'
    mat.write_bytes(b'{}')
    launcher.STATE=p/'state'
    launcher.install(user)
    assert b'bne_ps7_yards' in mat.read_bytes()
    for key in ('bne_uz_tashkent','bne_uz_mosaics','bne_uz_silk','bne_uz_rural','bne_uz_aral','bne_uz_addresses','bne_uz_highways','bne_uz_sand','bne_uz_street','bne_n63_uz_tashkent_evening'):
        assert (dest/(key+'.color.png')).is_file()
    for name in ('bne_tm_homes','bne_tm_gols','bne_tm_city','bne_tm_seaside','bne_tm_heritage','bne_tm_desert','bne_tm_ember','bne_tm_track','bne_tm_street','bne_tm_addresses','bne_tm_border','bne_rs_fresh_white','bne_md_homes','bne_md_east','bne_md_north'):
        assert name.encode() in mat.read_bytes() and (dest/(name+'.color.png')).is_file()
    assert (dest/'bne_n63_tm_city_evening.color.png').is_file()
    assert (dest/'bne_tm_city_r.data.png').is_file()
    assert b'bne_uz_homes' in mat.read_bytes() and (dest/'bne_uz_homes.color.png').is_file()
    assert (dest/'bne_n63_uz_homes_evening.color.png').is_file()
    assert b'bne_ps5_flats_lit' in mat.read_bytes()
    assert (dest/'bne_n63_ps5_flats_evening.color.png').is_file()
    assert (dest/'bne_rd_details_o.data.png').is_file()
    launcher.restore()
    assert mat.read_bytes()==b'{}' and list(dest.iterdir())==[mat]
    cmd=launcher.command(user,p/'cache',['--offline','--port','47643','--workers','1'])
    settings=user/'settings'/'beamngEarth.json'
    settings.parent.mkdir(exist_ok=True)
    settings.write_text('{"version":5,"expRoadRevamp":true,"expNewSidewalks":true,"expPriorityStops":true}', 'utf8')
    env=launcher.server_environment(user,os.environ)
    log=p/'out.log'
    with log.open('wb') as out:
        proc=subprocess.Popen(cmd,cwd=prepare.RUN,env=env,stdout=out,stderr=subprocess.STDOUT)
        try:
            for _ in range(100):
                time.sleep(.4)
                if proc.poll()!=None or b'earthd listening' in log.read_bytes():break
            assert b'earthd listening' in log.read_bytes(),log.read_bytes()[-1200:]
            assert all(key in log.read_bytes() for key in (b'BNE_ROADSURF_V3=',b'BNE_SIDEWALK_V2=',b'BNE_PRIORITY_STOPS='))
        finally:
            if proc.poll() is None:proc.terminate()
            proc.wait()
print('Offline startup and restoration passed')
