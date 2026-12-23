"""Run offline using the native 1.11.5 tile and mesh builders."""
from pathlib import Path
import os,sys,tempfile
os.environ['BNE_PS_FLATS']='russia'
import prepare
prepare.build()
sys.path.insert(0,'.runtime/server')
import numpy as np,geodesy,roads,buildings as b,rural,yards,kmplates,highwaydetail as hd,cdae,russian
box=roads.tile_bbox(0,0)
def flat(lat,lon):return np.zeros_like(lat)
def house(lat,lon,i,walk=False,cls='residential',urban=False):
    frame=geodesy.EnuFrame(lat,lon)
    ring=np.array([[60.,58.],[72.,58.],[72.,68.],[60.,68.]])
    s=b.plan(ring,{'class':'house','height':5,'num_floors':1,'roof_shape':'gabled'},lat=lat,lon=lon)
    s.seed=i/1000000007
    items=[(s,0.,.01)]
    lines=[(np.array([[0.,40.],[256.,40.]]),3.,cls,urban)]
    drives=[]
    props=b.doors(items,lines,0,0,drives,ps_frame=frame,ps_box=box)
    walks=[dict(pts=np.array([[0.,44.,0.],[200.,44.,0.]]),w=2.)] if walk else []
    rural.prepare(items,frame,box,walks,drives,props,lines,lambda p:p[:,0]*0)
    yards.elevations(items,frame,0,0,flat)
    return s,drives

if __name__=='__main__':
    b.ps5.ACTIVE.set(True)
    for lat,lon in [(56.4,37.62),(53.61,26.44)]:
        counts=[0]*5
        for i in range(100,160):
            s,drives=house(lat,lon,i)
            if not s.ps_yard or not isinstance(s.rural,dict):continue
            wood=s.rural['wood']
            counts[0]+=1
            counts[1]+=wood
            counts[2]+=bool(s.rural['channel'])
            counts[3]+=any(d['m']=='bne_dirt_gravel' for d in drives)
            counts[4]+=s.rural['mail']
            if not wood:continue
            c,u,w,off,angle=s.ps_yard[:5]
            for dr in drives:
                if dr['m']=='bne_dirt_gravel':
                    assert max(abs((np.array(dr['n'])[:,:2]-c)@u-off))<.12
                    assert dr['w']<yards.CLEAR_WIDTH
            solids=yards.solids(s.ps_yard,0,True).reshape(-1,24,3)[:,:,:2]-c
            spans=solids[(solids@np.array([-u[1],u[0]])).min(1)<2.1]@u-off
            if angle:assert not np.any((spans.min(1)<1.79)&(spans.max(1)>-1.79))
            else:assert np.any((spans.min(1)<0)&(spans.max(1)>0))
            for lite in (False,True):
                mesh=b.build([(s,0.,.01)],lite)
                assert rural.MAT in {mesh[4][j] for j in mesh[3]}
                assert np.isfinite(mesh[0]).all() and np.isfinite(mesh[1]).all()
            s2,dr=house(lat,lon,i,True)
            assert not s2.rural['channel'] and not any(d['m']=='bne_dirt_gravel' for d in dr)
        print('Yards, timber, ditches, gravel, mailboxes:',counts,flush=True)
        assert min(counts)>5
        import roadmesh
        frame=geodesy.EnuFrame(lat,lon)
        sample,access=next((s,d) for s,d in (house(lat,lon,i) for i in range(100,160)) if yards.wooden(s) and d)
        road=roadmesh.build(frame,access,flat,(0.,0.,0.))
        assert 'bne_dirt_gravel' in road[3] and np.isfinite(road[0]).all()
        result,_=b.road_tile(frame,0,0,None,flat,items=[(sample,0,.01)],entries=[],radii=[],scenery=([],access,[],[],[]))
        assert any(rural.MAT in {mesh[4][j] for j in mesh[3]} for mesh in result[0])
        assert result[2] is not None
    for lat,lon,cls in [(52.23,21.01,'residential'),(55.75,37.62,'residential'),(56.4,37.62,'trunk')]:
        for i in range(100,110):assert not isinstance(house(lat,lon,i,cls=cls,urban=True)[0].rural,dict)
    for cc in ('BY','RU'):
        lat,lon,number,node=next(row for rows in kmplates.index().values() for row in rows
              if row[2]>=10 and russian.country(*row[:2])==cc and russian.interior(geodesy.EnuFrame(*row[:2]),(-130,-30,130,30)))
        frame=geodesy.EnuFrame(lat,lon)
        spec=roads.Spec(8.,'paved',False,'trunk',False)
        road=np.array([[-120.,0.,0.],[120.,0.,0.]])
        bounds=(-130,-30,130,30)
        jobs=hd.plan(frame,bounds,[('trunk',spec,road,None)],[],[],[],[],lambda pts:pts[:,0]*0)
        assert any(kind==number for kind,*_ in jobs)
        mesh=hd.append(None,jobs,bounds)[0][0]
        with tempfile.TemporaryDirectory() as tmp:
            out=str(Path(tmp)/'sample.cdae')
            mesh.write(out)
            assert kmplates.MAT in [r['name'] for r in cdae.read(out)['materials']]
        print(cc,node,number)
    print('Village and kilometre tests passed')
