"""Country bounds, Georgian modules, bilingual DDS and localized asset tests."""
from check_estates import b,box,verify,np,flat,geodesy,tempfile,Path,patch,SimpleNamespace
from PIL import Image
import json,duckdb,overture,townentry,georgia as ge,gehomes,russian,ruplates,ruguides as guides,dirsigns as ds,uajunction

cols=overture.LAYERS['divisions']['cols'].split('population, ')[1].split(' AS name,')[0]
value=duckdb.sql("SELECT "+cols+" FROM (SELECT 'GE' AS country, {'primary':'Tbilisi','common':map(['ka'],['თბილისი'])} AS names)").fetchone()[0]
assert value=='თბილისი'
assert ge.entry_lines('გორი','')==['გორი','Gori']
for group in (townentry.G_ENTRY,townentry.G_EXIT):
    with patch.object(ge,'entry_lines',wraps=ge.entry_lines) as paired:
        townentry.face_image('გორი',group,country='GE')
        paired.assert_called_once()
mats=json.loads(Path('server/ps_assets/materials.json').read_bytes())
for name in (*ge.ATLAS.values(),gehomes.MAT,b.geheritage.MAT,b.gecoast.MAT):
    assert mats[name]['mapTo']==name
    assert Path('textures',name+'.color.png').is_file()
assert len({bytes(ge.font(64).getmask(c)) for c in ge.KA})==33
assert ge.latin('თბილისი')=='Tbilisi' and ge.latin('ბორჯომი')=='Borjomi'
assert ge.town('ТБИЛИСИ')=='' and ge.town('Kutaisi')=='ქუთაისი'
assert ge.route('S-1')=='ს1' and ge.route('შ 42')=='შ42'
assert ge.route('Sh-7')=='შ7' and ge.route('E 60')=='E60'
assert not any((ge.route('S1','RU:national'),ge.route('М-4'),ge.route('S15')))
for y,x in [(40.18,44.51),(41.28,36.33),(40.41,49.87),(47.01,28.86)]:
    assert not russian.contains(y,x)
variants=set()
for y,x,zone in [(41.71,44.8,'Tbilisi'),(41.65,41.64,'Adjara'),(42.25,42.7,'West'),
                 (41.94,45.49,'East'),(42.69,44.59,'Highland')]:
    f=geodesy.EnuFrame(y,x)
    assert russian.interior(f,box) and russian.atlas(f,box)==ge.ATLAS
    for n,L,k in [(1,10,47),(2,14,104),(2,12,324),(4,20,230),(8,26,1534)]:
        r=np.array([[30.,30.],[30+L,30.],[30+L,39.],[30.,39.]])
        s=b.plan(r,{'class':'house' if n<=2 else 'apartments','num_floors':n,
                    'height':3.15*n+.9,'roof_shape':'gabled' if n<=2 else 'flat'},lat=y,lon=x)
        s.seed=k/1000000007;s.front=0
        assert s.ru_zone=='GE_'+zone,s.ru_zone
        chosen=russian.choose(s,0,0)
        assert chosen in ('home','gallery','extensions'),(n,zone,chosen,s.height)
        variants.add(gehomes.STYLES[s.ru_zone][k//103%5] if chosen=='home' else chosen)
        tile=[(s,0.,0.)]
        result,_=b.road_tile(f,0,0,None,flat,items=tile,entries=[],radii=[])
        mesh=result[0][0]
        for model in (mesh,mesh[6]):
            verify(model)
            mat=b.gecoast.MAT if s.ge_form in b.gecoast.KINDS else b.geheritage.MAT if s.ge_form else gehomes.MAT
            assert mat in {model[4][i] for i in model[3]}
            ids=model[2][model[3]==model[4].index(mat)]
            assert np.min(model[1][ids])>=0 and np.max(model[1][ids])<=1
            assert 'bne_ge_street' in model[4] and 'bne_street' not in model[4]
        verify(b.collision_mesh(tile,stepped=True),True)
assert variants=={'garden','oda','gallery','mountain','extensions'},variants
for i in range(4):
    p,uv=ruplates.plaque(np.zeros(3),np.array([1.,0.]),ge.street('რუსთაველის გამზირი'),'12',i)
    assert np.min(uv)>0 and np.max(uv)<1 and np.ptp(uv[:,1])>.5
# An Overture road with an English primary label and Georgian alternative.
f=geodesy.EnuFrame(41.71,44.8)
line=np.array([[0.,24.],[124.,24.]])
road=SimpleNamespace(attrs={'name':['Rustaveli Avenue'],'name_ka':['რუსთაველის გამზირი'],'class':['primary']},
    xy_in=lambda frame:line,coord_off=[0,2],ring_off=[0,1],part_off=[0,1],parts=lambda j,xy:[[xy]])
md=SimpleNamespace(cache_dir='.',cell=lambda *a,**k:SimpleNamespace(layers={'roads':road}))
with patch.object(ruplates.data,'keys',return_value=[None]),patch.object(ruplates.data,'path',return_value=Path('unused-addr')):
    batch=ruplates.Batch(md,f,box)
    assert list(batch.names)==['რუსთაველის გამზ.']
profile=guides.PROFILES['GE']
with tempfile.TemporaryDirectory() as td:
    places=ds.Places(dict(places=[dict(lon=44.8,lat=41.71,name='თბილისი',cc='GE')]))
    table=ds.RouteTable()
    row=[1,0,table.id('GE:national','ს1'),-1,-1,0,13000,-1,0]
    turn,marks,dests=ds._row_content(profile.style,row,table,places,1,[(100,1)],False)
    assert marks==[(0,'ge','ს1')]
    with patch.object(ge,'text',wraps=ge.text) as render:
        panels=[ds._face(td,'/test',profile.style,['ge'],'road',[(turn,[('ge','ს1')],dests)],{}),
                guides.panel(0,['ბათუმი'],['ს2','E70'],'','freeway',td,'/test',profile),
                guides.panel(-1,[profile.airport],[],'500 м','road',td,'/test',profile),
                uajunction.face([(-1,'','გორი'),(0,'ს1','თბილისი'),(1,'','სადგური')],td,'/test',profile)]
        strings={call.args[2] for call in render.call_args_list}
        assert {'ს1','თბილისი','Tbilisi','ბათუმი','Batumi','გორი','Gori','სადგური','Railway station','აეროპორტი','Airport'}<=strings,strings
        for key,*_ in panels:
            with Image.open(Path(td,key+'.dds')) as image:
                assert image.width==1024 and np.asarray(image).std()>30
print('Georgian houses, detailed and distant meshes, collision, labels and plaques passed',variants)
