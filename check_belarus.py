"""Country switching, material binding and directional sign smoke tests."""
import os,sys,json,tempfile
from pathlib import Path
import prepare
os.environ['BNE_PS_FLATS']='russia'
prepare.build()
sys.path.insert(0,'.runtime/server')
import buildings as b, numpy as np, geodesy,roads,belarus as by, russian as ru
import ruborder,ruplates,ruguides,rusigns,cdae,streetkit,rutransit,gasstations
from PIL import Image
box=roads.tile_bbox(0,0)
def ground(lat,lon):return np.zeros_like(lat)
def sample(lat,lon,cls,f,width=34,year=None):
    r=np.array([[25.,25.],[25+width,25.],[25+width,39.],[25.,39.]])
    s=b.plan(r,{'class':cls,'num_floors':f,'height':3.25*f,'roof_shape':'flat','_year':year},lat=lat,lon=lon)
    s.front=0
    return s
def used(mesh):
    return {mesh[4][i] for i in mesh[3]}
def tile(lat,lon,items):
    frame=geodesy.EnuFrame(lat,lon)
    result,_=b.road_tile(frame,0,0,None,ground,items=[(s,0.,0.) for s in items],entries=[],radii=[])
    return result
def verify(mesh):
    p,u,t,m,n,c=mesh[:6]
    assert len(t)>0 and t.max()<len(p) and np.isfinite(p).all()
    with tempfile.TemporaryDirectory() as td:
        path=str(Path(td)/'sample.cdae')
        b.write(path,mesh[:6])
        assert used(mesh)<={a['name'] for a in cdae.read(path)['materials']}
mats=json.loads(Path('server/ps_assets/materials.json').read_bytes())
for source,name in by.ATLAS.items():
    stage=mats[name]['Stages'][0]
    assert stage['baseColorMap'].endswith('/'+name+'.color.png')
    assert Image.open('textures/'+name+'.color.png').size==Image.open('textures/'+source+'.color.png').size
for lat,lon in [(53.904,27.557),(53.679,23.83),(52.093,23.69),(55.194,30.205),(52.425,31.01),(53.894,30.332)]:
    assert ru.is_by(geodesy.EnuFrame(lat,lon),box)
    for f in (3,5,7):
        s=sample(lat,lon,'apartments',f)
        assert s.historic==(3 if f==3 else 4)
        assert b.heritage.choose(s,0,0)
        mesh=tile(lat,lon,[s])[0][0]
        assert b.heritage.MAT in used(mesh)
        verify(mesh)
    assert not sample(lat,lon,'apartments',5,year=2008).historic
for lat,lon,mat in [(53.904,27.557,'bne_by_lettering'),(55.75,37.62,'bne_ru_lettering')]:
    mesh=tile(lat,lon,[sample(lat,lon,'school',3)])[0][0]
    assert mat in used(mesh),used(mesh)
    verify(mesh)
    if len(mesh)>6:assert mat in used(mesh[6])
for cls,f in [('industrial',1),('retail',2),('commercial',4),('house',1),('apartments',9),('apartments',22),('garage',1),('church',2)]:
    s=sample(53.84,27.53,cls,f,12 if cls in ('house','garage') else 34)
    for seed in (.00001,.11,.336,.745):
        s.seed=seed
        for part in tile(53.84,27.53,[s])[0]:
            assert not used(part).intersection(by.ATLAS)
            verify(part)
assert by.street('проспект Независимости')=='ПР-Т НЕЗАЛЕЖНАСЦІ'
assert by.town('Могилёв')=='МАГІЛЁЎ'
for name in ['ВУЛ. ЗЯЛЁНАЯ','ПР-Т ПЕРАМОЖЦАЎ',"ВУЛ. ЗАХАР'ЕЎСКАЯ"]:
    assert ruplates.valid(name)
    for i in range(4):
        p,u=ruplates.plaque(np.zeros(3),np.array([0.,1.]),name,'18А',i)
        assert np.isfinite(p).all() and min(map(min,u))>=0 and max(map(max,u))<=1
for lat,lon,code,name in ruborder.SITES[ruborder.RU_COUNT:ruborder.UA_START]:
    assert ru.country(lat,lon)=='BY'
    mesh=ruborder.mesh([(np.zeros(2),np.array([1.,0.]),'BY-'+code,12.,0.,7.,True)],b.Mesh,b.MATERIALS)
    assert 'bne_by_border' in used(mesh)
    verify(mesh)
with tempfile.TemporaryDirectory() as td:
    for ref in ['М-1','Р-23','E30']:
        face=ruguides.panel(0,['МІНСК','МАГІЛЁЎ'],[ref],'38','road',td,'/test',ruguides.PROFILES['BY'])
        assert (Path(td)/(face[0]+'.dds')).is_file()
    ruguides.icon('hospital','100 м',td,'/test')
print('Belarus exports, language, signage and country switching passed')
import duckdb,overture
# Overture's primary and names.common columns, including an older primary-only value.
cols=overture.LAYERS['divisions']['cols'].split('population, ')[1].split(' AS name,')[0]
for cc,local,want in [('BY','Гродна','Гродна'),('BY','','Гродно'),('RU','Гродна','Гродно')]:
    result=duckdb.sql("SELECT "+cols+""" FROM (SELECT ? AS country, {'primary':'Гродно','common':map(['be'],[?])} AS names)""",params=[cc,local]).fetchone()[0]
    assert result==want
no_mix=geodesy.EnuFrame(54.66,30.98)
assert not ru.interior(no_mix,(-65000,-65000,65000,65000))
assert set(rusigns.BY_FACES)==set(rusigns.FACES)
for lat,lon,expected in [(41.71,44.8,'bne_ge_lettering'),(53.91,27.55,'bne_by_lettering'),(55.75,37.62,'bne_ru_lettering')]:
    frame=geodesy.EnuFrame(lat,lon)
    fuel=[dict(id='A',props=[dict(shape=gasstations.ITA_AWNING,pos=[20,20,1],scale=[1,1,1],yaw=32)])]
    result=rutransit.apply(tile(lat,lon,[sample(lat,lon,'school',3)]),[],[],frame,box,None,[],[],[],fuel)
    for part in result[0]:
        verify(part)
        assert len(part[4])==len(set(part[4]))
        assert expected in used(part)
print('Mixed data caches and localized fuel integration passed')
