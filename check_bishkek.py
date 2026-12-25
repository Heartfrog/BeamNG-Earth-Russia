"""Bishkek and Chüy checks on real mapped anchors and synthetic road/building geometry."""
from check_geroads import b,verify,geodesy,np,box,sp,line,zero,art
from check_kyrgyzstan import house,seed
from pathlib import Path
from PIL import Image
import json
import bishkek as city,kgcityart as ca,kzstreetart,kyrgyzstan as kg
from geroadart import Job

AVENUE=[('a',sp._replace(cls='primary',urban=True),line,0.)]
WALK=dict(fid='a',pts=line+[0,5.25,0],side=1,w=2.5,drives=[(30,34)],ramps=[(100,102)])
CITY=(42.872,74.579)
MARKET=(42.937,74.618)
SQUARE=(42.876,74.6036)
F=geodesy.EnuFrame(*CITY)
SQUARE_BOX=(-128,-128,128,128)

def run(f=F,ways=None,walks=None,items=None,rings=None,bounds=box,ground=zero,props=None):
    return city.plan(f,bounds,ways or [],walks or [],props or [],[],[],[],rings or [],[],[],None,ground,items or [])

def building(cls,n,w,d,key=1,point=CITY,**kw):
    ring=np.array([[0.,0.],[w,0.],[w,d],[0.,d]])
    attrs={'class':cls,'seed_id':str(key),'roof_shape':'flat',**kw}
    if n:attrs.update(num_floors=n,height=3.18*n)
    s=b.plan(ring,attrs,lat=point[0],lon=point[1])
    s.front=0
    return s

def meshes(items):
    for lite in (False,True):
        mesh=b.build(items,lite=lite)
        verify(mesh)
        assert ca.MAT in {mesh[4][i] for i in mesh[3]}
        uv=mesh[1][mesh[2][mesh[3]==mesh[4].index(ca.MAT)]]
        assert uv.min()>=0 and uv.max()<=1
    verify(b.collision_mesh(items),True)

def check():
    data=city.data()
    assert len(data['civic'])>=40 and len(data['entries'])>=100 and len(data['kiosks'])>150
    assert city.site('markets',*MARKET)==city.DORDOI and city.site('squares',*SQUARE)==181568920
    materials=json.loads(Path('server/ps_assets/materials.json').read_bytes())
    assert materials[ca.MAT]['Stages'][0]['baseColorMap'].endswith('/'+ca.MAT+'.color.png')
    assert Image.open('textures/'+ca.MAT+'.color.png').size==(2048,2048)
    forms=set()
    for cls,n,w,d,pt in [('government',5,40,17,CITY),('marketplace',2,44,16,CITY),('yes',None,36,8,MARKET),
                         ('retail',1,14,8,(42.83,75.29))]:
        for key in range(48):
            s=building(cls,n,w,d,key,pt)
            if s.kg_local in forms:continue
            assert city.active(s,0.,0.),(cls,s.kg_local)
            assert not kg.choose(s,0,0)
            forms.add(s.kg_local)
            meshes([(s,0.,0.)])
    assert forms==set(ca.PUBLIC+ca.SHOPS+ca.MARKETS),forms
    assert building('yes',None,38,10,point=MARKET).floors==2
    assert building('yes',1,38,10,point=MARKET).floors==1
    assert building('office',5,40,20,point=(42.874,74.6035)).kg_local in ca.PUBLIC
    for cls in ('mosque','house','school','apartments','church'):
        assert not building(cls,2,20,12,point=MARKET).kg_local
    for point in ((40.52,72.80),(43.25,76.94),(42.49,78.4),(41.31,69.28)):
        assert not building('government',4,36,12,point=point).kg_local
        assert run(geodesy.EnuFrame(*point),AVENUE,[WALK])==([],[],[],[])
    assert {building('apartments',None,36,12,i).floors for i in range(50)}=={4,5}
    assert building('apartments',9,36,12).floors==9
    s=building('apartments',5,33,13)
    s.ring+=np.array([67.,18.])-box[:2]
    items=[(s,0.,0.)]
    jobs,trees,street,_=run(F,AVENUE,[WALK],items)
    assert len(trees)>18 and min(t[6] for t in trees)>9
    assert any(j.kind=='lamp' for j in street)
    assert any(j.kind=='kz_slab' and abs(j.c[0]-32)<j.width*.5+.03 for j in jobs)
    assert any(j.kind=='kz_grate' and abs(j.c[0]-101)<j.width*.5+.03 for j in jobs)
    for x,y,r in city.approaches(items,np.array(box[:2])):
        assert any(j.kind=='kz_grate' and abs(j.c[0]-x)<j.width*.5+.03 for j in jobs)
        assert all(abs(t[1]-x)>2 for t in trees)
    s=house('Chuy',149)
    s.ps_yard=(np.array([70.,17.])-box[:2],np.array([1.,0.]),16.,3.,90,149,None,[])
    jobs,trees,_,_=run(F,AVENUE,[WALK],[(s,0.,0.)])
    assert any(j.kind=='kz_slab' and abs(j.c[0]-73)<j.width*.5+.05 for j in jobs)
    assert all(abs(t[1]-73)>3.9 for t in trees)
    for lite in (False,True):verify(art.mesh(b,jobs,np.zeros(2),lite=lite))
    assert not run(F,AVENUE,[WALK],ground=lambda p:p[:,0]*.4)[1]
    assert not run(F,AVENUE,[WALK],rings=[np.array([[-2,-2],[260,22]])])[1]
    for pt,expected in ((MARKET,{'row'}),(SQUARE,{'plaza','lamp','seat'})):
        frame=geodesy.EnuFrame(*pt)
        features=run(frame,bounds=SQUARE_BOX)[2]
        assert expected.issubset(set(j.kind for j in features))
        built,_=city.apply(None,frame,SQUARE_BOX,[],[],[],[],[],[],[],[],[],None,zero,[])
        for part in built[0]:verify(part);verify(part[6])
        verify(built[2],True)
    # Mapped tunnel mouths, directed towards the road.
    fid,x,y,X,Y,_=data['entries'][0]
    f=geodesy.EnuFrame(y,x)
    v=np.array(f.geodetic_to_enu(Y,X,0.)[:2])
    u=v/np.linalg.norm(v)
    a=np.array([-u[1],u[0]])
    road=[('a',AVENUE[0][1],np.column_stack(([u*16-a*60,u*16+a*60],[0.,0.])),0.)]
    assert any(j.kind=='portal' for j in run(f,road,bounds=(-20,-20,20,20))[2])
    _,x,y=data['kiosks'][0]
    f=geodesy.EnuFrame(y,x)
    street=[('a',AVENUE[0][1],np.array([[-50.,10.,0.],[50.,10.,0.]]),0.)]
    assert any(j.kind=='kiosk' for j in run(f,street,bounds=(-24,-24,24,24))[2])
    # Ring-shaped apartment blocks leave a usable centre. Other buildings can occupy it.
    s=building('apartments',4,50,35)
    s.ring+=np.array([40.,24.])
    s.holes=[np.array([[51.,32.],[51.,51.],[79.,51.],[79.,32.]])]
    rings=[s.ring+box[:2]]
    jobs=run(items=[(s,0.,0.)],rings=rings)[3]
    assert len(jobs)==1
    for lite in (False,True):verify(kzstreetart.mesh(b,jobs,np.zeros(2),lite=lite))
    assert not run(items=[(s,0.,0.)],rings=rings+[s.holes[0]+box[:2]])[3]
    print('Bishkek and Chüy | civic, market, housing, street meshes, crossings, clearance and country scope passed')

if __name__=='__main__':check()
