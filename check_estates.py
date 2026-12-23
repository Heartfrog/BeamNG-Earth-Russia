"""Regression fixtures for apartment amenities, country scope and drivable crossings."""
import os,sys,tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
os.environ['BNE_PS_FLATS']='russia'
import prepare
prepare.build()
sys.path.insert(0,'.runtime/server')
import numpy as np,estate,geodesy,rutransit,buildings as b,roads,signroads,ruborder,cdae

def verify(mesh,collision=False):
    p,u,t,m,n,c=mesh[:6]
    assert len(t) and t.min()>=0 and t.max()<len(p) and np.isfinite(p).all()
    assert np.isfinite(u).all() and len(m)==len(t) and max(m)<len(n)
    with tempfile.TemporaryDirectory() as td:
        path=str(Path(td)/'scene.cdae')
        b.write(path,mesh[:6],collision_only=collision)
        assert cdae.read(path)
def flat(x,y):return np.zeros_like(x)
def ground(points):return points[:,0]*.001
box=(0.,0.,256.,256.)
line=np.array([[0.,40.,0.],[256.,40.,0.]])
lines=[(line[:,:2],3.,'residential',True)]
walks=[dict(pts=line+[0,4.25,0],side=1,w=2.5)]
context=(walks,ground,[],None)
def fixture(i):
    ring=np.array([[60.,65.],[102.,65.],[102.,78.],[60.,78.]])
    return SimpleNamespace(ru_site=True,cls='apartments',floors=8,ring=ring,seed=i/1000000007)

if __name__=='__main__':
    for lat,lon,mat in ((53.904,27.557,'bne_by_estate'),(55.75,37.62,'bne_estate')):
        frame=geodesy.EnuFrame(lat,lon)
        s=b.plan(fixture(0).ring,{'class':'apartments','num_floors':9,'height':27,'roof_shape':'flat'},lat=lat,lon=lon)
        s.seed=12345600/1000000007
        items=[(s,0.,0.)];drives=[]
        props=b.doors(items,lines,0.,0.,drives,ps_frame=frame,ps_box=box)
        base,_=b.road_tile(frame,0,0,None,flat,items=items,entries=[],radii=[],scenery=(lines,drives,[s.ring],props,[]))
        result=rutransit.apply(base,props,lines,frame,box,flat,items,[s.ring],drives,context=context)
        assert any(mat==m[4][j] for m in result[0] for j in set(m[3]))
        verify(result[0][0]);verify(result[2],True)
        seen=set();count=0
        for i in range(100,180):
            s=fixture(i)
            items=[(s,0,0)]
            args=frame,box,items,lines,[s.ring],[],[]
            jobs,paths,guards=estate.plan(*args,[],[],context)
            seen.update(j[0] for j in jobs)
            count+=len(paths)
            for pts in paths:
                assert np.allclose(pts[-1,:,1].mean(),45.5)
                assert np.min(pts[:,:,1])>43 and np.allclose(pts[:,:,2],pts[:,:,0]*.001+.031)
            assert not estate.plan(*args,[[0,0,0,256,256,8]],[],context)[0]
            assert not estate.plan(*args,[],[],(walks,lambda xy:xy[:,0]*2,[],None))[0]
            if jobs and paths and count<=6:
                result=rutransit.apply(None,[],lines,frame,box,flat,items,[s.ring],[],context=context)
                mesh=result[0][0]
                verify(mesh);verify(mesh[6]);verify(result[2],True)
                assert mat in {mesh[4][j] for j in mesh[3]}
        print(mat,seen,count)
        assert seen==set(estate.SIZES) and count>12
    assert not estate.plan(geodesy.EnuFrame(52.23,21.01),box,items,lines,[],[],[],[],[],context)[0]
    for kind in estate.SIZES:
        for lite,col in ((False,False),(True,False),(False,True)):
            mesh=estate.mesh([(kind,np.zeros(2),np.array([1.,0.]),0,1)],[],b.Mesh,b.MATERIALS,lite,col)
            verify(mesh,col)
            if kind=='pitch' and col:
                p=mesh[0][mesh[2]]
                assert not np.any((abs(p[:,:,0]).min(1)<.9)&(p[:,:,1].max(1)<-5)&(p[:,:,2].max(1)>.1))
    countries=set()
    for lat,lon,cc,name in ruborder.SITES[ruborder.RU_COUNT:ruborder.UA_START]:
        frame=geodesy.EnuFrame(lat,lon)
        pav=[('main',roads.Spec(8.,'paved',False,'primary',False),np.array([[-190.,0.,0.],[190.,0.,0.]]),8.)]
        with patch.object(signroads,'Context',return_value=SimpleNamespace(pavements=lambda *a,**kw:pav)):
            jobs=ruborder.plan(object(),frame,(-128,-128,128,128),flat,(None,None),([],[],[],[],[]))
        assert jobs,(name,cc)
        countries.add(cc)
        mesh=ruborder.mesh(jobs,b.Mesh,b.MATERIALS)
        assert 'bne_by_border' in mesh[4]
        verify(mesh)
        collision=ruborder.mesh(jobs,b.Mesh,b.MATERIALS,collision=True)
        assert np.min(abs(collision[0][:,1]))>4
    assert countries=={'LT','LV','PL','UA','RU'}
    print('Belarus sites',ruborder.UA_START-ruborder.RU_COUNT,countries)
