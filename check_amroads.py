"""Exercise Armenian guides and terrain with the add-on's prepared runtime."""
from check_gesigns import (geodesy,np,tempfile,patch,guides,rugantry,signroads,line,
                            box,ground,scene,ge,Path,Image)
import check_geroads as road
import amguides as am,uajunction

def checks(td):
    p=guides.PROFILES['AM']
    f=geodesy.EnuFrame(40.18,44.51)
    assert am.interior(f,box) and not am.interior(road.GE,box)
    assert am.routes('M2; Հ-49 / E 001;AH82')==['Մ-2','Հ-49','E001','AH82']
    assert am.route('2','AM:interstate')=='Մ-2'
    assert not any([am.route('M1','RU:road'),am.route('M99'),am.route('123'),am.route('E60')])
    assert guides.posted(dict(routes=['M2;E117'],names=['Yerevan']),p)==(['Երևան'],['Մ-2','E117'])
    table=guides.ds.RouteTable()
    pl=guides.ds.Places(dict(places=[dict(lon=44.51,lat=40.18,name='Երևան',cc='AM')]))
    row=[0,0,table.id('AM:national','Մ-2;E117'),-1,-1,0,10000,-1,0]
    t,marks,dest=guides.ds._row_content(p.style,row,table,pl,1,[(100,1)],False)
    assert marks==[(0,'am_m','Մ-2'),(2,'e','E117')]
    big=[('m',signroads.Spec(14.,'motorway',True,1),line,14.)]
    gantry=rugantry.Gantries(f,box,ground,big,[])
    with patch.object(ge,'text',wraps=ge.text) as text:
        assert gantry.junction(np.array([0.,0.,1.,0.,128.,128.]),[(t,[(m,r) for _,m,r in marks],dest)],p.style,'freeway',td,'/test',{})
        uajunction.face([(0,'Մ-1','Գյումրի'),(-1,'Հ-1','Երևան')],td,'/test',p)
        names={c.args[2] for c in text.call_args_list}
        assert {'Մ-2','E117','Երևան','Yerevan','Գյումրի','Gyumri'}<=names,names
    def centered(y,x):return geodesy.EnuFrame(y-128/111100,x-128/85500)
    tatev=centered(39.3794315,46.2501314)
    assert scene(tatev,{},td)[1] and not scene(tatev,{},td,enabled=False)[1]
    assert not scene(f,{},td)[1]
    summit=centered(39.9537688,45.2342865)
    assert scene(summit,{},td,lambda a,b:a*0+2410)[1] and not scene(summit,{},td)[1]
    for path in Path(td).glob('*.dds'):
        with Image.open(path) as im:assert im.width==1024 and np.asarray(im).std()>35
    def hillside(frame):
        return road.g.plan(frame,road.box,[('trunk',road.sp,road.line,0.)],[],[],[],[],[],[],[],road.slope,am=True)
    assert not hillside(road.GE)
    jobs=hillside(summit)
    kinds={j.kind for j in jobs}
    assert kinds&{'net','wall'} and kinds&{'block','barrier','am_barrier'}
    assert not kinds&{'portal','shrine','honey','water','fruit','cross'}
    jobs.extend([road.fixture('am_portal',w=10,h=6),road.fixture('am_barrier')])
    parts,_,collision=road.g.attach(None,jobs,road.box)
    road.verify(parts[0]);road.verify(parts[0][6]);road.verify(collision,True)
    print('Armenian route, gantry, roundabout, monastery, pass, terrain and collision checks passed')

if __name__=='__main__':
    with tempfile.TemporaryDirectory() as td:checks(td)
