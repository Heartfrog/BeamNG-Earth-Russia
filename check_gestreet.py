"""Georgian street meshes and placement checks."""
from check_estates import b,np,verify,geodesy,SimpleNamespace,flat
import streetkit as st,gestreet as gs,runetwork as net,rutransit as ru,furniture as f
import gasstations as fuel,ruhomes,yards,roads,geroads

fr=geodesy.EnuFrame(41.71,44.8)
moscow=geodesy.EnuFrame(55.75,37.6)
box=(0,0,256,256)
origin=np.zeros(2)
def ground(p):return np.zeros(len(p))
for kind,w in [('ge_posters',12.5),('ge_mosaic',2.88),('ge_glass',4.3),('ge_bakery',4.),('ge_kiosk',4.),('ge_van',5.06)]:
    job=(kind,np.array([80.,80.]),np.array([1.,0.]),w,0.,4)
    for lite,solid in [(False,False),(True,False),(False,True)]:
        verify(st.mesh([job],b.Mesh,b.MATERIALS,lite=lite,collision=solid),solid)

lines=[(np.array([[0.,25.],[256.,25.]]),3.5,'residential',True)]
props=[['busshelter_it',float(x),31.,.29,90.,1,3,0] for x in range(20,240,8)]
assert {j[0] for j in ru.stops(props,lines,fr,origin)[0]}=={'ge_mosaic','ge_glass'}
assert {j[0] for j in ru.stops(props,lines,moscow,origin)[0]}=={'urban'}
parking=[[float(i),100.,0.,0.,1] for i in range(5,245)]
selected=gs.vans(parking,origin,fr,box,[],ground)
assert 0<len(selected)<=2
park=[parking[i] for i in selected]
assert not gs.vans([[*p[:4],2] for p in park],origin,fr,box,[],ground)
scene=ru.apply(None,[],[],fr,box,flat,[],[],[],context=([],ground,park,None))
assert not park and scene
verify(scene[0][0])
site=[dict(id='x',props=[dict(shape=fuel._ROOF,pos=[80.,80.,5.],scale=[1,1,1],yaw=0.)])]
for lite in (False,True):verify(ruhomes.station_mesh(site,origin,b,lite,True))
assert site[0]['props'][0]['shape']==fuel._ROOF

yard=SimpleNamespace(ru_zone='GE_East',ring=np.array([[-4.,6.],[4.,6.],[4.,12.],[-4.,12.]]),
    ps_yard=(origin,np.array([1.,0.]),10.,0.,90,2,np.zeros(5),[True]))
m=b.Mesh()
gs.pergola(m,yard,0.,False,b.MATERIALS)
p,u,t,mi,col=m.arrays()
verify((p,u,t,mi,b.MATERIALS,col))
assert np.min(abs(p[p[:,2]<3.2,0]))>yards.HALF_SPAN
rows=[[net.STYLE.group,x,30.,0.,90.,1.,8.5,0.] for x in (20,60)]
w=f.with_ends(f.wire_lines([p[1:5] for p in rows],net.STYLE.wire_anchors,.017),*rows)
gs.cables(w,moscow,flat)
assert len(w)==3
gs.cables(w,fr,lambda x,y:flat(x,y)+6.)
assert len(w)==3
gs.cables(w,fr,flat)
assert len(w)==5 and all(f.wire_ends(line) for line in w)
spec=roads.Spec(6.,'paved',True,'residential',False)
path=np.array([[0.,50.,0.],[256.,50.,0.]])
fid=next(str(i) for i in range(99) if gs.roll(str(i),'ge_channel')<47)
def channels(walks):
    return gs.channels(box,[(fid,spec,path,0.)],walks,[],[],[dict(n=[[100,35,0],[100,65,0]],w=4)],[],ground,None)
jobs=channels([])
assert jobs and all(abs(j[1][0]-100)>3 for j in jobs) and not channels([dict(fid=fid)])
assert geroads.attach(None,jobs,box)[2] is None
print('Georgian street furniture passed')
