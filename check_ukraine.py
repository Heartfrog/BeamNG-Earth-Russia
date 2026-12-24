"""Country isolation, localized assets, mapped roundabouts and border fixtures."""
from check_estates import (b,box,geodesy,np,verify,flat,roads,signroads,patch,SimpleNamespace,
                            ruborder,tempfile,Path,context,estate,lines,fixture)
import kmplates
import json,ukraine,russian,ruplates,ruguides,uajunction,rusigns,dirsigns,duckdb,overture
from PIL import Image
mats=json.loads(Path('server/ps_assets/materials.json').read_bytes())
for src,dst in ukraine.ATLAS.items():
    assert mats[dst]['Stages'][0]['baseColorMap'].endswith(dst+'.color.png')
    assert Image.open('textures/'+dst+'.color.png').size==Image.open('textures/'+src+'.color.png').size
assert list(rusigns.UA_FACES)==list(rusigns.FACES)
for lat,lon,style in [(50.451,30.522,7),(49.842,24.031,5),(46.485,30.738,6)]:
    frame=geodesy.EnuFrame(lat,lon)
    assert russian.atlas(frame,box)==ukraine.ATLAS
    s=b.plan(fixture(1).ring,{'class':'apartments','num_floors':4,'height':13,'roof_shape':'flat'},lat=lat,lon=lon)
    assert s.historic==style and b.heritage.choose(s,0,0)
    result,_=b.road_tile(frame,0,0,None,flat,items=[(s,0.,0.)],entries=[],radii=[])
    mesh=result[0][0]
    verify(mesh)
    assert 'bne_heritage' in {mesh[4][i] for i in mesh[3]}
    assert 'bne_ua_street' in mesh[4] and 'bne_street' not in mesh[4]
for lat,lon,zone in [(48.3,24.56,'Carpathians'),(49.6,34.54,'Dnipro'),(46.6,30.65,'BlackSea'),
                     (48.73,34.63,'Petrykivka'),(49.2,28.45,'Podillia'),(51.1,28.4,'Polissia')]:
    s=b.plan(np.array([[40.,40.],[52.,40.],[52.,49.],[40.,49.]]),{'class':'house','num_floors':1,'height':3.5,'roof_shape':'gabled'},lat=lat,lon=lon)
    s.seed=.00000001
    assert s.ru_zone==zone and russian.choose(s,0,0)=='home',(s.ru_zone,s.cls,s.windows,s.plain)
    mesh=b.Mesh()
    assert russian.draw(mesh,s,s.ring,-1.,3.5,False,b.MATERIALS,'home')
    p,u,t,m,c=mesh.arrays()
    verify((p,u,t,m,b.MATERIALS,c))
    assert (ukraine.FOLK in {b.MATERIALS[i] for i in m}) == (zone in ('Petrykivka','Podillia'))
import streetkit
for k in range(4):
    for lite,collision in [(False,False),(True,False),(True,True)]:
        mesh=streetkit.mesh([('mosaic',np.zeros(2),np.array([1.,0.]),2.88,0,k)],b.Mesh,b.MATERIALS,lite,collision)
        verify(mesh)
        assert (ukraine.FOLK in {mesh[4][i] for i in mesh[3]}) != collision
assert sum(russian.country(*row[:2])=='UA' for rows in kmplates.index().values() for row in rows)==862
assert not russian.contains(47.01,28.86)
assert ukraine.street('вулиця Лесі Українки')=='ВУЛ. ЛЕСІ УКРАЇНКИ'
assert ruplates.valid("ВУЛ. ҐРУНТОВА") and ruplates.valid("ПЛ. ЄДНОСТІ")
assert ukraine.town('Киев')=='КИЇВ'
assert not any(ukraine.route(x) for x in ['М-04','M12','E999','Т-24-99'])
assert not ukraine.route('А-108') and not ukraine.route('M10','RU:national')
profile=ruguides.PROFILES["UA"]
assert ruguides.posted({'names':['Львов'],'routes':['M06','P-15','A-10']},profile)==(['ЛЬВІВ'],['М-06','Р-15'])
cols=overture.LAYERS['divisions']['cols'].split('population, ')[1].split(' AS name,')[0]
assert duckdb.sql("SELECT "+cols+""" FROM (SELECT 'UA' AS country, {'primary':'Львов','common':map(['uk'],['Львів'])} AS names)""").fetchone()[0]=='Львів'
frame=geodesy.EnuFrame(50.45,30.52)
spec=signroads.Spec(8.,'primary',False,0)
pav=[]
for j in range(4):
    angles=np.linspace(j*np.pi/2,(j+1)*np.pi/2,9)
    line=np.c_[20*np.cos(angles),20*np.sin(angles),np.zeros(9)]
    pav.append(('ring'+str(j),spec._replace(oneway=True,dir=1),line,8.))
    pav.append(('osm:w42:'+str(j),spec,np.array([line[0],line[0]*8]),8.))
refs={str(j):[('UA:national',r,0,1)] for j,r in enumerate(['М-06','H01','P03','T2501'])}
with patch.object(dirsigns,'_route_rows',return_value=refs):
    boards=list(uajunction.boards(None,frame,0,0,pav,profile))
    assert len(boards)==4,boards
    assert boards[0][3]==[(-1,'Т-25-01',''),(0,'Р-03',''),(1,'Н-01','')],boards[0]
with patch.object(dirsigns,'_route_rows',return_value={}):
    assert not list(uajunction.boards(None,frame,0,0,pav,profile))
with tempfile.TemporaryDirectory() as td:
    for code,shade in [('M06','ua_red'),('H01','ua_red'),('Р03','ua_blue'),('T2501','ua_blue'),('E40','e')]:
        text=ukraine.route(code)
        assert ukraine.shield(text)[1]==shade
        for names in (['КИЇВ','ЧЕРНІГІВ'],[]):
            face=ruguides.panel(0,names,[text],'','road',td,'/test',profile)
            assert (Path(td)/(face[0]+'.dds')).is_file() and face[2]>0
    uajunction.face(boards[0][3],td,'/test',profile)
    assert ukraine.town('Аэропорт')=='АЕРОПОРТ'
    for side in (-1,0,1):ruguides.panel(side,['АЕРОПОРТ'],[],'500 м','road',td,'/test',profile)
    ruguides.icon('airport','100 м',td,'/test')
countries=set()
for lat,lon,cc,node in ruborder.SITES[ruborder.UA_START:ruborder.GE_START]:
    frame=geodesy.EnuFrame(lat,lon)
    pav=[('main',roads.Spec(8.,'paved',False,'primary',False),np.array([[-190.,0.,0.],[190.,0.,0.]]),8.)]
    with patch.object(signroads,'Context',return_value=SimpleNamespace(pavements=lambda *a,**kw:pav)):
        jobs=ruborder.plan(object(),frame,(-128,-128,128,128),flat,(None,None),([],[],[],[],[]))
    if not jobs:continue
    assert jobs[0][2]=='UA-'+cc
    mesh=ruborder.mesh(jobs,b.Mesh,b.MATERIALS)
    assert 'bne_ua_border' in mesh[4]
    verify(mesh)
    col=ruborder.mesh(jobs,b.Mesh,b.MATERIALS,collision=True)
    assert np.min(abs(col[0][:,1]))>4
    countries.add(cc)
assert countries==set(ukraine.NEIGHBOURS),countries
print('Ukraine scenery, localization, signs, roundabouts, borders passed',countries)
