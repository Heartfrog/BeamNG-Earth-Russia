"""Offline sign-stream integration on equivalent road geometry in three countries."""
from pathlib import Path
import os,sys,tempfile
from types import SimpleNamespace as NS
from unittest.mock import patch
import numpy as np
from PIL import Image
import prepare
os.environ['BNE_PS_FLATS']='russia'
prepare.build()
sys.path.insert(0,str(prepare.RUN/'server'))
import ruguides as guides,geodesy,signroads

class Layer(NS):
    def __len__(self):return len(self.ids)
spec=signroads.Spec(8.,'primary',False,0)
origin=np.array([128.,128.,0.])
pav=[]
for j in range(4):
    angles=np.linspace(j*np.pi/2,(j+1)*np.pi/2,9)
    curve=np.c_[20*np.cos(angles),20*np.sin(angles),np.zeros(9)]
    pav.append(('ring'+str(j),spec._replace(oneway=True,dir=1),curve+origin,8.))
    pav.append(('osm:w42:'+str(j),spec,np.array([curve[0],curve[0]*8])+origin,8.))
plain=[('road',spec,np.array([[0.,128.,0.],[256.,128.,0.]]),8.)]
point=NS(ids=['terminal'],attrs={'basic_category':['airport_terminal'],'confidence':[.95]},
         xy_in=lambda f:np.array([[200.,100.,0.]]),part_off=[0],ring_off=[0],coord_off=[0])
def ground(lat,lon):return np.zeros_like(lat)
def run(frame,roads,layers,enabled=True):
    ctx=NS(pavements=lambda *a,**kw:roads)
    md=NS(cell=lambda *a,**kw:NS(layers=layers),highway_signs=NS(tags=NS(query=lambda *a:[])))
    with patch.object(guides,'towns',return_value=NS(names=[])):
        mesh,pics=guides.build(md,frame,0,0,ground,ctx,[],td,'/test',enabled,0)
    if pics:assert mesh and len(mesh[0]) and np.isfinite(mesh[0]).all()
    return pics

with tempfile.TemporaryDirectory() as td:
    airports=set();rings=set()
    for cc,lat,lon,label,shield in [
            ('RU',55.75,37.62,'АЭРОПОРТ','ru'),('BY',53.90,27.56,'АЭРАПОРТ','by'),
            ('GE',41.71,44.8,'აეროპორტი','ge'),('UA',50.45,30.52,'АЕРОПОРТ','ua_red')]:
        frame=geodesy.EnuFrame(lat,lon)
        profile=guides.PROFILES[cc]
        routes=Layer(ids=list('0123'),attrs={'routes_txt':[cc+(':national|ს1|0|1' if cc=='GE' else ':national|M06|0|1')]*4})
        layers={'road_routes':routes}
        pics=run(frame,pav,layers)
        assert len(pics)==1 and rings.isdisjoint(pics),pics
        rings.update(pics)
        with Image.open(Path(td)/(next(iter(pics))+'.dds')) as im:
            pixel=np.array(im.convert('RGB').getpixel((385,81)))
            assert max(abs(pixel-profile.style['plates'][shield][1]))<15,pixel
        assert not run(frame,pav,layers,False)
        assert not run(frame,pav,{})
        assert not run(frame,pav,{'road_routes':Layer(ids=list('0123'),attrs={'routes_txt':['PL:national|M06|0|1']*4})})
        import uajunction
        def signs(roads,layers,places=None,records=()):
            md=NS(cell=lambda *a,**kw:NS(layers=layers),highway_signs=NS(tags=NS(query=lambda *a:records)))
            return [arms for q,d,sp,arms in uajunction.boards(md,frame,0,0,roads,profile,places)]
        three=pav[:-1]
        assert run(frame,three,layers)
        assert run(frame,three,{'places':point})
        assert all(len(arms)==2 for arms in signs(three,layers))
        assert any((0,'',label) in arms for arms in signs(three,{'places':point}))
        y,x,_=frame.enu_to_geodetic(4500.,128.,0.)
        name=dict(GE='თბილისი',RU='ТУЛА',BY='МІНСК',UA='КИЇВ')[cc]
        towns=guides.ds.Places(dict(places=[dict(lon=x,lat=y,name=name,cc=cc,**{'class':'town'})]))
        named=signs(three,{},towns)
        assert len(named)==2 and any((0,'',name) in arms for arms in named),named
        mixed=signs(pav,layers,towns)
        assert any(ref and town==name for arms in mixed for side,ref,town in arms)
        assert any((0,'',label) in arms for arms in signs(three,{'places':point},towns))
        latitudes,longitudes,_=frame.enu_to_geodetic(np.array([148.,230.]),np.array([128.,128.]),0.)
        record=dict(exit=dict(ramp_id=42,ramp=list(zip(longitudes,latitudes)),label=dict(names=[name])))
        posted=signs(three,{'places':point},records=[record])
        assert any((0,'',name) in arms for arms in posted),posted
        assert all(dest!=label for arms in posted for _,_,dest in arms)
        incoming=three.copy()
        incoming[1]=(three[1][0],spec._replace(oneway=True,dir=-1),*three[1][2:])
        assert not signs(incoming,{},towns)
        towns.cc[0]='PL'
        assert not signs(three,{},towns)
        assert run(frame,plain,{'places':point})
        for dest in ('Airport','Аэропорт Шереметьево','Аэрапорт Мінск','Аеропорт'):
            assert guides.posted({'names':[dest]},profile)==([label],[])
        for turn in (-1,0,1):
            key=guides.panel(turn,[label],[],'500 м','road',td,'/test',profile)[0]
            assert key not in airports
            airports.add(key)
            assert (Path(td)/(key+'.dds')).is_file()
        print(cc,label,'OK')
    assert not run(geodesy.EnuFrame(52.23,21.01),plain,{'places':point})
    point.attrs['operating_status']=['permanently_closed']
    assert not run(frame,plain,{'places':point})
print('Mapped roundabouts, sign styles, airport boards and country scope passed')
