"""Offline model and country coverage tests with the packaged map records."""
from check_fergana import fg,AVENUE,b,Job,layer,geodesy,meshes,sample,zero,SQUARE_BOX,verify,np,patch,export,v
from check_silkroad import scene,flat
from check_uzbekistan import building,model,uz
import aral,surface
from collections import Counter

NORTH=(43.79010,59.03430)
SOUTH=(43.78680,59.03490)
OUTLIER=(43.78281,59.02526)
AYAZ=(42.00592,61.0293)
TOPRAK=(41.92897,60.8210)
CAMP=(43.2243,60.3964)
CANAL=(43.6145782,59.0705252)
DESERT=(42.44,63.98)

def plan(pt,box=SQUARE_BOX,roads=(),rings=(),ground=zero,sea=None,items=(),prior=()):
    return aral.plan(geodesy.EnuFrame(*pt),box,list(roads),[],[],[],list(rings),None,ground,sea,items,prior,[])

def displays(pt):
    return scene(*pt)

def houses(kind,n,w):
    for i in range(1000):
        s=building('Karakalpakstan',n,w,4812+i*127)
        if uz.choose(s,0.,0.)==kind:return model(s,n==1)[0]
    raise AssertionError(kind)

def mapped():
    assert len(aral.data()['walls'])==8
    for pt,count in [(NORTH,9),(SOUTH,3),(OUTLIER,1)]:
        frame=geodesy.EnuFrame(*pt)
        items=displays(pt)
        assert len(items)==count and all(s.uz_farm=='wreck' for s,_,_ in items)
        meshes(items,aral.art.MAT)
        for m in b._sky_mesh(b._sky_simplify(items,copy=True)):verify(m)
        tiles=[b.tile_buildings(frame,l,-128,l+128,128,[],flat) for l in (-128,0)]
        assert sum(map(len,tiles))==count
        layers=[]
        for key,p in aral.data()['ships']:
            f=layer(p[:,::-1].copy(),'industrial',str(key))
            f.localize(frame);layers.append(f)
        rows=b.tile_buildings(frame,-128,-128,128,128,layers,flat)
        assert len(rows)==count and all(s.uz_farm=='wreck' for s,_,_ in rows)
        with patch.object(b.ps5,'MODE','off'):assert not displays(pt)
    for pt,key in [(NORTH,'quay'),(AYAZ,'wall'),(TOPRAK,'wall'),(CAMP,'camp'),(CANAL,'canal'),(DESERT,'saxaul')]:
        jobs=plan(pt,items=displays(pt))
        print(pt,Counter(j.kind for j in jobs))
        assert any(j.kind==key for j in jobs)
        assert not plan(pt,rings=[np.array([[-256.,-256.],[256.,256.]])])
        assert not plan(pt,ground=lambda p:np.full(len(p),np.nan))
        out=aral.attach(None,jobs,SQUARE_BOX)
        for m in out[0]:verify(m);verify(m[6])
        if key not in aral.art.LIGHT:verify(out[2],True)
    assert not plan((43.8,55.1)) and not plan((45.3,60.6)) and not plan((40.391,71.774))
    s=sample('industrial',35,17,point=DESERT,abandoned='yes')
    assert s.uz_farm=='derelict'
    meshes([(s,0.,0.)],aral.art.MAT)
    assert not sample('factory',point=(40.391,71.774),abandoned='yes').uz_farm
    for typ,n,w in [('mud',1,15),('panel',5,35)]:verify(houses(typ,n,w))
    compound=Job('compound',np.zeros(2),np.array([1.,0.]),0.,32.,seed=5)
    assert 'pen' in [j.kind for j in plan(DESERT,prior=[compound])]
    for pt in [NORTH,CANAL,CAMP,DESERT]:
        frame=geodesy.EnuFrame(*pt)
        out,trees=fg.apply(None,frame,SQUARE_BOX,list(AVENUE),[],[],[],[],[],[],[],[],None,zero,displays(pt),None,[])
        assert out and not trees
        for m in out[0]:verify(m);verify(m[6])

def land():
    for pt in [DESERT,NORTH,(42.46,59.62),(40.391,71.774),(45.3,60.6)]:
        a,b=pt
        y,x=np.mgrid[a-.006:a+.006:108j,b-.008:b+.008:134j]
        base=np.full(y.shape,surface.GRASS,'B')
        def paint(src,sl=slice(None)):return aral.paint(src[:,sl],dict(lat=y[:,sl],lon=x[:,sl]))
        out=paint(base)
        assert np.array_equal(out[:,:60],paint(base,slice(0,60)))
        if pt in (NORTH,DESERT):assert surface.SAND in out and surface.DUSTY in out
        else:assert np.array_equal(base,out)
        keep=np.resize([surface.ASPHALT,surface.CROP,surface.LAWN,surface.FOREST,surface.ROCK,surface.SNOW],y.shape)
        assert np.array_equal(keep,paint(keep))
        def z():return np.ones(y.size,'f')
        part=v.Items(x.ravel(),y.ravel(),z()*9,z()*3,np.full(y.size,v.KIND_TREE,'B'),
                  np.full(y.size,v.G_DECIDUOUS,'B'),z()*.5,z(),z())
        part=aral.thin(part,861)
        if pt in (DESERT,NORTH):
            assert 0<len(part)<y.size*.3 and np.all(part.group==v.G_DESERT_SHRUB)
            export(part)
        else:assert len(part)==y.size
if __name__=='__main__':
    mapped();land()
    print('Aral mapped vessels, ownership, collision, architecture, waterworks and vegetation passed')
