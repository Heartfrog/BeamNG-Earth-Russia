from check_geroads import b,np,verify,geodesy,Job,sp,zero
import karakum as k,karart as art,surface as s
from pathlib import Path
from collections import Counter

def fixture(name,x=0,y=0,z=0,i=4,t=0):
    return Job(name,np.array([x,y],float),np.array([np.cos(t),np.sin(t)]),z,art.SIZE[name][0],seed=i)
def mesh(jobs,**kw):return art.mesh(b,jobs,np.zeros(2),**kw)
def bowl(p):
    return k.relief(k.PIT[0]+p[:,1]/111100,k.PIT[1]+p[:,0]/85100,np.zeros(len(p)))
def tile(y,x,lines=(),ground=zero):
    f=geodesy.EnuFrame(y,x)
    return k.plan(f,(-128,-128,128,128),lines,[],[],[],[],None,ground,None)
def fire():
    from lupa import LuaRuntime
    L=LuaRuntime()
    L.execute("""
    objects={} count=0
    function jsonReadFile() return {} end
    function createObject(t)
      local obj={id=#objects+1,kind=t}
      objects[obj.id]=obj
      function obj:registerObject() count=count+1 end
      function obj:getID() return self.id end
      function obj:setField(k,i,v) self[k]=v end
      function obj:setPosRot(x,y,z) self.x=x self.z=z end
      function obj:postApply() end
      function obj:delete() count=count-1 end
      return obj
    end
    scenetree={findObjectById=function(i) return objects[i] end}
    pos={lat=40.252536,lon=58.439604}
    beamngEarth_api={ready=function() return true end,pose=function() return pos end,
    toGame=function() return 0,0,0 end,groundHeight=function(x,y) return x==39 and 0 or -22 end}
    """)
    m=L.execute(Path('bneWelcome.lua').read_text('utf8'))
    m.onUpdate(1)
    assert L.eval('count')==22
    m.onUpdate(1)
    assert L.eval('#objects')==22
    L.execute('pos.lat=39')
    m.onUpdate(1)
    assert L.eval('count')==0
    L.execute('pos.lat=40.252536')
    m.onUpdate(1);m.onClientEndMission()
    assert L.eval('count')==0

def check():
    for name in art.SIZE:
        items=[fixture(name)]
        for m in (mesh(items),mesh(items,lite=True)):
            verify(m)
            assert art.MAT in {m[4][i] for i in m[3]}
        if name not in art.LIGHT:verify(mesh(items,solid=True))
    assert abs(bowl(np.zeros((1,2)))[0]+23)<.02
    jobs=tile(*k.PIT,ground=bowl)
    count=Counter(j.kind for j in jobs)
    print(count)
    assert count['vent']==19 and count['rim']==82
    assert count['crust']==1 and count['track']
    combined=mesh(jobs)
    assert art.FIRE in {combined[4][i] for i in combined[3]}
    assert len(combined[0])<56000
    f=geodesy.EnuFrame(*k.PIT)
    data=k.apply(None,f,(-128,-128,128,128),[],[],[],[],[],None,bowl,None,[],[])
    assert data and data[0]
    for part in data[0]:verify(part[:6])
    for y,x in [(40.2500567,58.4433035),(40.0122,58.3597),(39.3114,58.5872)]:
        line=np.array([[-250.,0.,0.],[250.,0.,0.]])
        js=tile(y,x,[('r',sp,line,0.)])
        print(y,Counter(j.kind for j in js))
        assert all(abs(j.c[1])>4 for j in js)
        if y==40.2500567:assert any(j.kind=='yurt' for j in js)
        if y==40.0122:assert any(j.kind=='camel' for j in js)
        if y==39.3114:assert any(j.kind=='fuel' for j in js)
    frame=geodesy.EnuFrame(39.2692304,58.5663805)
    road=[('r',sp,line,0.)]
    jobs=tile(39.2692304,58.5663805,road)
    assert any(j.kind=='warning' for j in jobs)
    edge=dict(layer='edge',m='bne_edge_gravel',n=line+[0,5,0])
    k.shoulders(frame,[edge],road)
    assert edge['m']=='bne_uz_sand'
    for la,lo,kind in [(39.4905081,58.4972194,'barrier'),(39.4637001,58.5163191,'stock'),
                       (39.2103178,58.5465728,'wind'),(39.0873587,58.5404295,'marker')]:
        jobs=tile(la,lo,road)
        assert any(j.kind==kind for j in jobs),(kind,jobs)
        assert all(abs(j.c[1])>4 for j in jobs)
    for r in [r for cell in k.index().values() for r in cell if r[0]=='pipe'][:1]:
        assert not any(j.kind=='pipe' for j in tile(*r[1:3]))  # tmindustry now owns all surface pipe spans
    p=k.crater(f,(-128,-128,0,128),bowl)+k.crater(f,(0,-128,128,128),bowl)
    assert Counter(j.kind for j in p)==Counter(rim=82,vent=19,coal=96,crust=1)

    assert not tile(40.22,66.7)
    assert not tile(40.7,52.1)
    Y,X=np.mgrid[39.8:39.809:128j,58.5:58.51:128j]
    class Road:
        def road_band(self,y,x,width):return np.abs(y-39.804)*111100<width
    z=k.relief(Y,X,0.,Road())
    assert np.allclose(z[:64],k.relief(Y[:64],X[:64],0.,Road()))
    assert np.max(z)>1.5 and np.max(z[np.abs(Y-39.804)<.0001])==0
    ground=k.paint(np.full(Y.shape,s.GRASS),dict(lat=Y,lon=X))
    assert s.SAND in ground and s.LOOSE in ground
    assert (k.paint(np.full(Y.shape,s.CROP),dict(lat=Y,lon=X))==s.CROP).all()
    tile_rgb=np.full((64,64,3),[169,142,105],np.uint8)
    tile_rgb[0]=[62,118,55]
    tile_rgb[1]=[81,112,163]
    dest=k.tint(tile_rgb,frame,-128,-128,256)
    assert np.array_equal(dest[:2],tile_rgb[:2]) and dest[2,2,0]>169
    assert np.array_equal(tile_rgb,k.tint(tile_rgb,geodesy.EnuFrame(40.,66.),0,0,128))
    pan=k.tint(tile_rgb,geodesy.EnuFrame(40.2542165,58.4415777),-32,-32,64)
    assert pan[4,4,2]>dest[4,4,2]
    fire()
    print('Karakum geometry, terrain and mocked Lua effect lifecycle passed')
if __name__=='__main__':check()
