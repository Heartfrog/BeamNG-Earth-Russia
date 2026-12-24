"""Exercise native field clipping, crop masks, street foliage and profile boundaries."""
from check_amstreet import fr,ground,box,flat,verify,np,ru,roads
from types import SimpleNamespace as NS
import amland as a,vegetation as v
import inspect

def cover(name):
    return NS(sample=lambda lon,lat:np.full(len(lon),v.WC[name],np.uint8))

def fixture():
    x,y=v._to3857(44.48,40.)
    chm=NS(x0=x-128,y0=y+128,dx=1.,dy=1.)
    def poly(x0,y0,X,Y):
        return np.column_stack(v._to4326(x+np.array([x0,X,X,x0,x0]),y+np.array([y0,y0,Y,Y,y0])))
    outer,hole=poly(-110,-110,110,110),poly(-26,-33,26,33)
    class Field:
        ids=[next(str(i) for i in range(1000) if v._fid_key(str(i))%100<11 and v._fid_key(str(i))//100%3)]
        attrs={'class':np.array(['farmland'])}
        kind=np.array([3]);lonlat=np.vstack([outer,hole])
        coord_off=[0,5,10];ring_off=[0,2];part_off=[0,1]
        def parts(self,i):return [[outer,hole]]
        def __len__(self):return 1
    west,south=v._to4326(x-128,y-128)
    east,north=v._to4326(x+128,y+128)
    field=Field()
    road=np.zeros((256,256),bool);road[47:59]=True
    blocked=road.copy();blocked[71:103,57:93]=True
    blank=np.zeros_like(road)
    def run(lu=field,street=road,lc=cover('crop')):
        return a.landscape((west,south,east,north),lu,chm,blocked,blank,street,blank,blank,lc,
            *(v._empty() for i in range(7)))[3]
    return run,field,chm,road,blocked,blank

def integration():
    from unittest.mock import patch
    run,field,chm,road,blocked,blank=fixture()
    chm.data=np.zeros_like(road,np.uint8);chm.nodata=None
    west,north=v._to4326(chm.x0,chm.y0);east,south=v._to4326(chm.x0+256,chm.y0-256)
    x,y=10216,6202
    cell=NS(layers=dict(canopy=chm,landcover=cover('crop'),land_use=field),bounds=(west,south,east,north))
    md=NS(cell=lambda *args,**kwargs:cell)
    veg=v.Vegetation(md)
    def mask(f,target,*args,**kwargs):target[:]|=road
    with patch.object(v,'_mask_roads',side_effect=mask),patch.object(a,'landscape',wraps=a.landscape) as hook:
     result=veg._build(x,y)
     assert hook.called and v.G_POPLAR in result.group
     veg._tl.short=True
     assert v.G_POPLAR not in veg._build(x,y).group

def checks():
    integration()
    assert 'amland.landscape(' in inspect.getsource(v.Vegetation._build)
    assert a.profiles([40.18,40,40.75,40.4,39.25,41.71],[44.51,44.48,44.87,45.05,46.25,44.8]).tolist()==[1,2,3,4,5,0]
    run,field,chm,road,blocked,blank=fixture()
    trees=run()
    assert len(trees)>10 and set(trees.group)=={v.G_POPLAR,v.G_DECIDUOUS},(len(trees),set(trees.group))
    assert np.array_equal(trees.lon,run().lon)
    assert not len(run(None)) and not len(run(street=blank)) and not len(run(lc=cover('water')))
    assert not a.sample(chm,v._dilate(blocked,4),trees).any()
    r,c=a.pixels(chm,*v._to3857(trees.lon,trees.lat))
    assert not ((abs(r-128)<33)&(abs(c-128)<26)).any()
    field.attrs['class'][0]='meadow'
    assert not len(run())
    north=trees.take(np.arange(len(trees)));north.lat[:]=40.8;north.lon+=.34
    north.group[:]=v.G_CONIFER
    forest=a.style(north,'trees',cover('tree'))
    assert (forest.group==v.G_DECIDUOUS).mean()>.6
    shore=trees.take(np.arange(len(trees)));shore.lat[:]=40.4;shore.lon+=.57
    assert len(a.style(shore,'trees',cover('grass')))<len(shore)
    assert len(a.style(shore,'trees',cover('tree')))==len(shore)
    south=trees.take(np.arange(len(trees)));south.lat[:]=39.25;south.lon[:]=46.25
    south.kind[::2]=v.KIND_ROCK;south.kind[1::2]=v.KIND_BUSH
    assert set(a.style(south,'ground',cover('grass')).group)=={v.G_DESERT_ROCK,v.G_DESERT_SHRUB}
    props=[['deciduous',30.,90.,0.,1.,1.,8.,0.]]
    line=np.array([[0.,128.,0.],[256.,128.,0.]])
    sp=roads.Spec(7.,'paved',True,'residential',False)
    scene=ru.apply(None,props,[],fr,box,flat,[],[],[],context=([],ground,[],None),am_roads=[('verge',sp,line,0.)])
    assert props[0][0]=='poplar'
    verify(scene[0][0]);verify(scene[0][0][6])
    print('Armenian profiles, street trees, terrain, blocked road, building and field hole passed',len(trees))

if __name__=='__main__':checks()
