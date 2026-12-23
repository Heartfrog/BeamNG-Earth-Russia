import os,sys,tempfile
from pathlib import Path
import prepare
prepare.build()
sys.path.insert(0,'.runtime/server')
import numpy as np
import sidewalks as sw,ruverge as rv,cdae
def street(fid,side=1,w=2.5):
    x=np.arange(0.,81.,2.)
    return dict(fid=fid,side=side,w=w,pts=np.column_stack((x,x*0,x*.02)),
                caps=(True,True),ramps=[(36,40)],ru_kerb=True)
sample=[rv.choice(street(i),2.5) for i in range(10000)]
print('coverage',sum(x is not None for x in sample),'rails',sum(x is True for x in sample))
assert 8800<sum(x is not None for x in sample)<9200
assert 4200<sum(x is True for x in sample)<4800
fid=sample.index(True)
assert rv.choice(street(fid),1.8) is None
for option in ('mapped','median','detached'):
    assert rv.choice(dict(street(fid),**{option:True}),2.5) is None
for version in (False,True):
    sw.V2=version
    for flag in [True,False,None]:
        walk=street(sample.index(flag))
        rv.prepare([walk],[dict(w=4,n=[[20,-6,0],[20,6,0]])],[['busshelter_it',60,1,0]])
        print('V2',version,flag,len(walk.get('ru_cuts',[])))
        b=sw.Builder((0,0,0),collision=True)
        b.add_walk(walk,2.5)
        p,t,u,m=b.arrays()
        cp,ct,_,_=b.col.arrays()
        assert np.isfinite(p).all() and t.max()<len(p) and ct.max()<len(cp)
        print('materials',np.unique(m),'height',max(cp[:,2]-cp[:,0]*.02))
        assert (rv.LAWN in m)==(flag is not None)
        assert (rv.METAL in b.materials)==(flag is True)
        if flag is not None:
            grass=p[t[m==rv.LAWN]]
            assert np.allclose(grass[:,:,1].min(),-1.1) and np.allclose(grass[:,:,1].max(),-.5)
            assert (grass[:,:,2]-grass[:,:,0]*.02).min()>.13
        if flag:
            for points,tri in ((p,t),(cp,ct)):
                q=points[tri]
                raised=q[(q[:,:,2]-q[:,:,0]*.02).max(1)>.55]
                assert len(raised)
                for a,c in [(18,22),(36,40),(56,64)]:
                    assert not np.any((raised[:,:,0].min(1)<c)&(raised[:,:,0].max(1)>a))
        with tempfile.TemporaryDirectory() as d:
            path=str(Path(d)/'walk.cdae')
            b.write(path)
            assert cdae.read(path)
            b.write_collision(path)
            assert cdae.read(path)
    for side in (-1,1):
        curved=street(next(i for i in range(100) if rv.choice(street(i,side),2.5)),side)
        curved['pts'][:,1]=np.sin(curved['pts'][:,0]/14)*4
        curved['pts'][:,:2]+=[1500,-400]
        for active in (False,True):
            b=sw.Builder((1500,-400,0),collision=True)
            b.add_walk(dict(curved,ru_kerb=active),2.5)
            p,t,u,m=b.arrays()
            assert (rv.LAWN in m)==active and (rv.METAL in b.materials)==active
            assert np.isfinite(p).all() and np.isfinite(u).all()
    long=street(fid)
    long['pts']=long['pts'][[0,-1]]
    long['ramps']=[]
    rv.prepare([long],[dict(w=4,n=[[35,-5],[35,5]])],[])
    b=sw.Builder((0,0,0),collision=True)
    b.add_walk(long,2.5)
    p,t,u,m=b.arrays()
    lawn=p[t[m==rv.LAWN],0]
    assert len(lawn) and not np.any((lawn.min(1)<37)&(lawn.max(1)>33))
print('Verge tests passed')
import geodesy,json
mats=json.loads(Path('server/ps_assets/materials.json').read_bytes())
for name in (*rv.SURFACES,rv.METAL):
    assert mats[name]['mapTo']==name
    assert (Path('textures')/Path(mats[name]['Stages'][0]['baseColorMap']).name).is_file()
for center in (True,False):
    frame=geodesy.EnuFrame(55.75 if center else 56.4,37.62)
    choices=[rv.style(street(i),frame) for i in range(1000)]
    counts=[sum(s[1]==i for s in choices) for i in (0,3,4)]
    print('Central',center,'original/gravel/fractured',counts)
    assert counts[0]>880 if center else 490<counts[0]<680
    assert {s[2] for s in choices}=={0,1,2}
for version in (False,True):
    sw.V2=version
    for variant in (0,1,2):
        w=street(fid)
        w['ru_style']=(1+variant%2,3+variant%2,variant)
        b=sw.Builder((0,0,0),collision=True)
        b.add_walk(w,2.5)
        p,t,u,m=b.arrays()
        used={b.materials[i] for i in np.unique(m)}
        assert {rv.METAL,rv.SURFACES[variant%2],rv.SURFACES[2+variant%2]}<=used
        assert np.isfinite(u).all()
        with tempfile.TemporaryDirectory() as td:
            out=str(Path(td)/'walk.cdae')
            b.write(out)
            assert used<={item['name'] for item in cdae.read(out)['materials']}
print('Street material exports passed')

def avenue(fid,side=1,rings=()):
    w=street(fid,side)
    w['pts']=w['pts'][[0,-1]]
    props=[]
    rv.prepare([w],[],props,frame)
    road=(np.array([[0.,-5*side],[80.,-5*side]]),3.,'residential',True)
    rv.boulevard([w],props,frame,(-100,-100,100,100),lambda a,b:a*0,rings,[road])
    return w,props

for side in (1,-1):
    for i in range(200):
        w,props=avenue(i,side)
        if any(p[2]*side>4 for p in props) and any(p[2]*side<1 for p in props):break
    else:raise AssertionError('Missing second tree line')
    assert all(abs(p[1]-38)>6 for p in props)
    wall=[np.array([[0,1],[80,1],[80,10],[0,10]])*[1,side]]
    assert 'ru_extra' not in avenue(i,side,wall)[0]
    for version in (True,False):
        sw.V2=version
        b=sw.Builder((0,0,0),collision=True)
        b.add_walk(w,2.5)
        p,t,u,m=b.arrays()
        cp,ct,_,_=b.col.arrays()
        assert np.isclose(max(cp[:,1]*side),max(p[:,1]*side))
        assert max(cp[:,1]*side)>3.3
        assert max(p[abs(p[:,0]-38)<2.1,1]*side)<2
        assert np.isfinite(cp).all() and ct.max()<len(cp)
print('Boulevard tests passed')
