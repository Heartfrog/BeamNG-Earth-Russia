"""Exercise the native masks and field lattice as well as near-road model export."""
from check_amland import np,v,cover,NS,roads,box,ground,flat,ru,verify
from check_estates import b,geodesy
from unittest.mock import patch
import azland as a,azflora,azinfra,geroadart as art,surface
cities=[(40.38,49.85),(40.48,50.1),(40.65,47.15),(41.19,47.17),(41.36,48.51),(38.75,48.85),(39.21,45.41)]
def fixture(region,key=2):
    lat,lon=cities[region-1]
    x,y=v._to3857(lon,lat)
    chm=NS(x0=x-128,y0=y+128,dx=1.,dy=1.,data=np.zeros((256,256),np.uint8),nodata=None)
    def poly(i,j,I,J):
        return np.column_stack(v._to4326(x+np.array([i,I,I,i,i]),y+np.array([j,j,J,J,j])))
    outer,hole=poly(-110,-110,110,110),poly(-26,-33,26,33)
    class Field:
        ids=[next(str(i) for i in range(100000) if v._fid_key(str(i))%3000==key)]
        attrs={'class':np.array(['farmland'])}
        kind=np.array([3]);lonlat=np.vstack([outer,hole])
        coord_off=[0,5,10];ring_off=[0,2];part_off=[0,1]
        def parts(self,i):return [[outer,hole]]
        def __len__(self):return 1
    west,south=v._to4326(x-128,y-128);east,north=v._to4326(x+128,y+128)
    field=Field()
    road=np.zeros((256,256),bool);road[47:59]=True
    blocked=road.copy();blocked[71:103,57:93]=True
    blank=np.zeros_like(road);bounds=(west,south,east,north)
    def run(lu=field,street=road,lc=cover('crop')):
        return a.landscape(bounds,lu,chm,blocked,blank,street,blank,blank,lc,*(v._empty() for i in range(7)))[3]
    return run,field,chm,road,blocked,bounds

def checks():
    assert list(a.profiles(*zip(*cities)))==list(range(1,8))
    assert not a.profiles([40.18,41.71,38.08,42.98],[44.51,44.8,46.29,47.5]).any()
    src=np.array([[surface.GRASS]*8,[surface.SNOW]*8],np.uint8)
    ys,xs=[np.tile(row,(2,1)) for row in zip(*cities,(40.18,44.51))]
    out=a.paint(src,ys,xs)
    assert out[0,0]==surface.LAWN and out[0,1] in (surface.DRYGRASS,surface.SAND)
    assert (out[1]==surface.SNOW).all() and out[0,-1]==surface.GRASS
    assert a.paint(np.full_like(src,surface.CROP),ys,xs).min()==surface.CROP
    for region,key,group in [(3,2,v.G_POPLAR),(7,102,v.G_POPLAR),(5,2,v.G_DECIDUOUS),
                             (6,2,v.G_MEDITERRANEAN),(6,102,v.G_SHRUB)]:
        run,field,chm,road,blocked,bounds=fixture(region,key)
        plants=run()
        assert len(plants)>4 and group in plants.group,(region,key,len(plants))
        assert np.array_equal(plants.lon,run().lon)
        assert not a.sample(chm,v._dilate(blocked,4),plants).any()
        assert not len(run(None)) and not len(run(street=np.zeros_like(road))) and not len(run(lc=cover('water')))
        r,c=a.pixels(chm,*v._to3857(plants.lon,plants.lat))
        assert not ((abs(r-128)<33)&(abs(c-128)<26)).any()
        print(region,key,len(plants))
    cell=NS(layers=dict(canopy=chm,landcover=cover('crop'),land_use=field),bounds=bounds)
    veg=v.Vegetation(NS(cell=lambda *args,**kwargs:cell))
    def mask(f,target,*args,**kwargs):target[:]|=road
    with patch.object(v,'_mask_roads',side_effect=mask),patch.object(a,'landscape',wraps=a.landscape) as hook:
        result=veg._build(10415,6274)
        assert hook.called and v.G_SHRUB in result.group
    forest=plants.take(np.arange(len(plants)))
    forest.kind[:]=v.KIND_TREE;forest.group[:]=v.G_CONIFER
    forest.lat[:]=41.19;forest.lon-=1.68
    assert (a.style(forest,cover('tree')).group==v.G_DECIDUOUS).mean()>.66
    forest.lat[:]=40.48;forest.lon+=2.93
    assert len(a.style(forest,cover('grass')))<len(forest) and len(a.style(forest,cover('tree')))==len(forest)
    spec=roads.Spec(7.,'paved',True,'residential',False)
    line=np.array([[-125.,-58.,0.],[125.,-58.,0.]])
    lines=[('a',spec,line,0.)]
    local=(-125,-125,125,125)
    def kit(region,field,walks=(),rings=()):
        frame=geodesy.EnuFrame(*cities[region-1])
        return azflora.roadside(frame,local,lines,walks,[],[],[],rings,ground,None,[],[field])
    for region,key,kind in [(3,1002,'az_irrigation'),(5,78,'az_apple'),(6,78,'az_citrus'),(6,178,'az_tea_row'),(1,2,'az_topiary')]:
        _,field,*_=fixture(region,key)
        walks=[dict(pts=line+[0,5,0],side=1,w=2.5)]
        jobs=kit(region,field,walks)
        assert jobs and all(j.kind==kind for j in jobs),(kind,len(jobs))
        assert not kit(region,field,walks,[np.array([[-200.,-200.],[200.,200.],[200.,-200.]])])
        for j in jobs:assert abs(j.c[1]+58)>5.5
        parts,_,collision=azinfra.attach(None,jobs,local)
        assert collision is None
        for m in parts:verify(m);verify(m[6])
    for fid,kind in [(482009859,'az_apple'),(1125430923,'az_tea_row')]:
        ring=next(p[2] for p in a.plots() if p[0]==fid)
        x,y=ring.mean(0)
        frame=geodesy.EnuFrame(y,x)
        jobs=azflora.roadside(frame,local,[],[],[],[],[],[],ground,None,[],[])
        assert jobs and all(j.kind==kind for j in jobs)
        parts,_,_=azinfra.attach(None,jobs,local)
        for part in parts:verify(part);verify(part[6])
    props=[['deciduous',30.,90.,0.,1.,1.,8.,0.]]
    frame=geodesy.EnuFrame(*cities[0])
    ru.apply(None,props,[],frame,box,flat,[],[],[],context=([],ground,[],None),az_roads=[])
    assert props[0][0]=='palm'
    print('AZ landscape checks passed')
if __name__=='__main__':checks()
