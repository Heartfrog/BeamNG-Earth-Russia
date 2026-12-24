"""Run the Georgian sign pipeline on deterministic roads and Overture/OSM fixtures."""
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
import tempfile
from PIL import Image
from check_estates import np,geodesy
import georgia as ge,gesigns as site,rusigns as rs,ruguides as guides,rugantry,ruplates,signroads,russian,belarus

profile=guides.PROFILES['GE']
frame=geodesy.EnuFrame(41.71,44.8)
box=(0,0,256,256)
sp=signroads.Spec(8.,'primary',False,0)
line=np.array([[0.,128.,0.],[256.,128.,0.]])
pav=[('main',sp,line,8.)]
def ground(a,b):return a*0
def scene(frame,layers,td,elev=ground,enabled=True,roads=pav):
    ctx=NS(pavements=lambda *a,**kw:roads)
    md=NS(cell=lambda *a,**kw:NS(layers=layers),highway_signs=NS(tags=NS(query=lambda *a:[])))
    with patch.object(guides,'towns',return_value=NS(names=[])):
        return guides.build(md,frame,0,0,elev,ctx,[],td,'/test',enabled,0)

def checks(td):
    for ref in ['E60','E70','E97','E117','E001','E691','E692','ს1','ს13','შ42']:
        assert ge.route(ref)==ref
    assert ge.routes('შ42; S-3 / E 117')==['ს3','შ42','E117']
    assert ge.route('1','GE:ს')=='ს1' and ge.route('45','GE:შ')=='შ45'
    assert ge.route('001','e-road')=='E001' and not ge.route('E49')
    assert not ge.route('S1','TR:road') and not ge.route('42')
    assert guides.posted(dict(routes=['S7; E001'],names=['Marneuli']),profile)==(['მარნეული'],['ს7','E001'])
    table=guides.ds.RouteTable()
    pl=guides.ds.Places(dict(places=[dict(lon=44.8,lat=41.71,name='თბილისი',cc='GE')]))
    row=[0,0,table.id('GE:national','ს1;E60'),-1,-1,0,10000,-1,0]
    t,marks,dest=guides.ds._row_content(profile.style,row,table,pl,1,[(100,1)],False)
    assert marks==[(0,'ge','ს1'),(2,'e','E60')]
    big=[('m',signroads.Spec(14.,'motorway',True,1),line,14.)]
    gantry=rugantry.Gantries(frame,box,ground,big,[])
    with patch.object(ge,'text',wraps=ge.text) as text:
        assert gantry.junction(np.array([0.,0.,1.,0.,128.,128.]),[(t,[(m,r) for _,m,r in marks],dest)],profile.style,'freeway',td,'/test',{})
        assert gantry.mesh and {'ს1','E60','თბილისი','Tbilisi'}<={c.args[2] for c in text.call_args_list}
    assert len(rs.GE_FACES)==16 and len(rs.FACES)==14
    rows=np.array([[i*12+10,10,1,0,rs.RULES.index(rule),0,i*12+10,8,1,i,0] for i,rule in enumerate(rs.GE_FACES) if rule!='info.crossing_left'],float)
    # A paired crossing emits the left-facing reverse on the same pole.
    other=rows[12].copy()
    other[1]+=6;other[2]=-1;other[9]=17
    rows=np.vstack([rows,other])
    selected,_=rs.select(rows,box,[],[],[],rs.GE_SYSTEM)
    assert len(selected)==16
    z=np.zeros(16)
    mesh=belarus.local_mesh(rs.mesh(rows,z,z,box,rs.GE_FACES),russian.atlas(frame,box))
    assert mesh[4][0]=='bne_ge_traffic' and np.isfinite(mesh[0]).all()
    assert len(rs.select(rows,box,[],[],[])[0])==14
    point=NS(ids=['sight'],attrs={'name':['Gelati Monastery'],'basic_category':['monastery'],'confidence':[.97]},
        xy_in=lambda f:np.array([[200.,98.,0.]]),part_off=[0],ring_off=[0],coord_off=[0])
    layers={'places':point}
    mesh,pics=scene(frame,layers,td)
    assert mesh and len(pics)==1 and next(iter(pics)).startswith('bne_dir_ge_site_'),pics
    assert not scene(frame,layers,td,enabled=False)[1]
    assert not scene(geodesy.EnuFrame(50.45,30.52),layers,td)[1]
    point.attrs['operating_status']=['permanently_closed']
    assert not scene(frame,layers,td)[1]
    for lat,lon,h,ka,en in site.PASSES:
        f=geodesy.EnuFrame(lat-128/111100,lon-128/82500)
        assert len(scene(f,{},td,lambda a,b:a*0+h)[1])==1,en
        assert not scene(f,{},td)[1]
    for path in Path(td).glob('*.dds'):
        with Image.open(path) as im:assert im.width==1024 and np.asarray(im).std()>35
    road=NS(attrs={'name':['Rustaveli Avenue'],'name_ka':['რუსთაველის გამზირი'],'class':['primary']},
        xy_in=lambda f:line[:,:2],coord_off=[0,2],ring_off=[0,1],part_off=[0,1],parts=lambda j,xy:[[xy]])
    md=NS(cache_dir='.',cell=lambda *a,**k:NS(layers={'roads':road}))
    lat,lon,_=frame.enu_to_geodetic(80.,90.,0.)
    addresses=[(lon,lat,street,num) for street,num in [('Rustaveli Avenue','12ა'),('Unrelated Street','43'),('Rustaveli Avenue','9A')]]
    with patch.object(ruplates.data,'keys',return_value=[None]),patch.object(ruplates.data,'path',return_value=Path(td)),patch.object(ruplates.data,'load',return_value=addresses):
        batch=ruplates.Batch(md,frame,box)
        assert batch.addresses==[('რუსთაველის გამზ.','12ა'),('','43'),('რუსთაველის გამზ.','9A')],batch.addresses
        for name,num in batch.addresses[::2]:ruplates.plaque(np.zeros(3),np.array([1.,0.]),name,num,1)
    print('Georgian routes, gantry, 16 traffic faces, attraction, pass and plaque checks passed')
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as td:checks(td)
