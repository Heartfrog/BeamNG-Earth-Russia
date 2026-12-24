"""Kazakh land cover, native vegetation build, field clearance and JSON export."""
from check_amland import v,np,NS,cover
from unittest.mock import patch
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import kzland as k,surface as s

SITES=[(49.274574,77.033697),(54.3,69.2),(44.9,63.2),(43.04,76.98),(43.24,76.90)]
def trees(region,n=900):
    y,x=SITES[region-1]
    rng=np.random.default_rng(30)
    a=np.ones(n,'f')
    return v.Items(x+rng.uniform(-.005,.005,n),y+rng.uniform(-.005,.005,n),a*8,a*2,
                   np.full(n,v.KIND_TREE,np.uint8),np.full(n,v.G_DECIDUOUS,np.uint8),a*.6,a*32,a)

def canopy(region,lc='tree',height=1875.,wet=False,code=None):
    t=trees(region)
    return k.canopy(t,cover(lc).sample(t.lon,t.lat),code,np.full(len(t),wet,bool),
                    lambda y,x:np.full(len(y),height))[0]

def cell_at(region,land):
    lat,lon=SITES[region-1]
    x,y=v._to3857(lon,lat)
    chm=NS(x0=x-128,y0=y+128,dx=1.,dy=1.,data=np.zeros((256,256),np.uint8),nodata=None)
    def poly(i,j,I,J):
        return np.column_stack(v._to4326(x+np.array([i,I,I,i,i]),y+np.array([j,j,J,J,j])))
    outer=poly(-114,-95,114,95)
    hole=poly(-58,-91,-27,-48)
    class Parcel:
        ids=[next(str(i) for i in range(100) if v._fid_key(str(i))%100<42)]
        attrs={'class':np.array(['farmland'])}
        kind=np.array([3]);lonlat=np.vstack([outer,hole])
        coord_off=[0,5,10];ring_off=[0,2];part_off=[0,1]
        def parts(self,i):return [[outer,hole]]
        def __len__(self):return 1
    west,south=v._to4326(x-128,y-128);east,north=v._to4326(x+128,y+128)
    return NS(layers=dict(canopy=chm,landcover=cover(land),land_use=Parcel() if land=='crop' else None),
              bounds=(west,south,east,north))

def check_fields():
    cell=cell_at(k.NORTH,'crop')
    chm=cell.layers['canopy']
    road=np.zeros(chm.data.shape,bool);road[:,118:134]=True
    blocked=road.copy();blocked[183:230,150:172]=True
    blank=np.zeros_like(road)
    def belts(lc='crop',omit=blank,occupied=()):
        return k.shelterbelts(cell.layers['land_use'],chm,cell.bounds,blocked,omit,blank,cover(lc),occupied)
    p=belts()
    assert len(p)>=4 and v.G_BIRCH in p.group
    assert np.array_equal(p.lon,belts().lon)
    assert not k.sample(chm,v._dilate(blocked,5),p).any()
    r,c=k.pixels(chm,*v._to3857(p.lon,p.lat))
    assert not ((c>=70)&(c<101)&(r>176)).any()
    assert not len(belts('water')) and not len(belts(omit=~blank)) and not len(belts(occupied=[p]))
    veg=v.Vegetation(NS(cell=lambda *a,**kw:cell))
    def mask(f,target,*args,**kwargs):target[:]|=road
    with patch.object(v,'_mask_roads',side_effect=mask),patch.object(k,'landscape',wraps=k.landscape) as hook:
        result=veg._build(11240,5280)
        assert hook.called and v.G_BIRCH in result.group

def check_harvest():
    import maprasters,mapcells
    bounds=mapcells.cell_of(53.339,63.87).bounds()
    x,y=v._to3857(bounds[0],bounds[3])
    chm=NS(x0=x,y0=y,dx=2445.985/1024,dy=2445.985/1024)
    road=np.zeros((1024,1024),bool);road[:,470:505]=True
    blank=np.zeros_like(road)
    lc=maprasters.Raster(np.full((256,256),v.WC['crop'],'B'),'EPSG:4326',
                        bounds[0],bounds[3],(bounds[2]-bounds[0])/256,(bounds[3]-bounds[1])/256,0)
    def run(avoid):
        return k.landscape(bounds,[],chm,avoid,blank,road,blank,blank,lc,*(v._empty() for i in range(7)))[6]
    extra=run(blank)
    assert 3<=len(extra)<=90 and np.all(extra.group==v.G_STRAW_N)
    assert not k.sample(chm,v._dilate(road,4),extra).any()
    assert not len(run(~blank))
    lc.data[:]=v.WC['grass']
    assert not len(run(blank))

def export(t):
    a=np.arange(len(t),dtype=float)
    with TemporaryDirectory() as path:
        for packed in (True,False):
            rows=v._tile_rows(t,a,a,a,None,packed,54.3,69.2)
            name,n=v.write_tile(path,path,'fixture',1,1,rows,flat=packed)
            obj=json.loads(Path(name).read_bytes())
            assert n==len(t)
            assert all(obj['groups'][g]==v.GROUPS[g] for g in t.group)
            assert 'nzp' not in obj

def checks():
    assert list(k.profiles(*zip(*SITES)))==[1,2,3,4,5]
    assert not k.profiles([51.2,42.87,41.31,50.4],[58.5,74.57,69.28,84.7]).any()
    for region,(lat,lon) in enumerate(SITES,1):
        y,x=np.mgrid[lat-.008:lat+.008:128j,lon-.013:lon+.013:128j]
        base=np.full(y.shape,s.GRASS,np.uint8)
        painted=k.paint(base,y,x)
        assert np.all(base==s.GRASS)
        assert np.array_equal(painted[:,:64],k.paint(base[:,:64],y[:,:64],x[:,:64]))
        if region==k.STEPPE:assert np.mean(painted==s.DRYGRASS)>.68 and len(np.unique(painted))==3
        if region==k.DESERT:assert s.SAND in k.paint(np.full_like(base,s.LOOSE),y,x)
        for keep in (s.SNOW,s.FOREST,s.MUD,s.CROP,s.LAWN,s.ASPHALT,s.ROCK):
            assert np.all(k.paint(np.full_like(base,keep),y,x)==keep)
        cell=cell_at(region,'tree')
        cell.layers['canopy'].data[10:242:18,10:242:18]=13
        cell.layers['canopy'].data[11:243:18,10:242:18]=16
        veg=v.Vegetation(NS(cell=lambda *a,**kw:cell))
        scene=veg._build(11240,5280)
        if region==k.NORTH:assert v.G_BIRCH in scene.group
        if region==k.MOUNTAIN:assert v.G_FIR in scene.group
    birch=canopy(k.NORTH)
    assert (birch.group==v.G_BIRCH).mean()>.5
    assert (canopy(k.NORTH,code=np.ones(len(birch),'B')).group==v.G_DECIDUOUS).all()
    high=canopy(k.MOUNTAIN,height=2300)
    low=canopy(k.MOUNTAIN,height=950)
    assert (high.group==v.G_FIR).mean()>.78 and (low.group==v.G_FIR).mean()<.32
    assert len(canopy(k.DESERT,'bare'))<len(canopy(k.STEPPE,'grass'))<400
    assert len(canopy(k.STEPPE,'grass',wet=True))==len(birch)
    assert len(canopy(k.DESERT,'crop'))==len(birch)
    assert len(canopy(k.DESERT,'tree'))==len(birch)
    export(v._concat(birch,high))
    check_fields()
    check_harvest()
    # Large mixed tile, with the actual Kazakhstan–Kyrgyzstan boundary crossing the sample.
    lat=np.linspace(42.77,43.18,1400)
    lon=np.full_like(lat,74.60)
    import russian
    exact=np.array(russian.borders().codes_at(np.column_stack((lat,lon))))=='KZ'
    assert exact.any() and not exact.all()
    assert np.array_equal(k.profiles(lat,lon)>0,exact)
    raw=np.full(len(lat),s.LOOSE,np.uint8)
    assert np.array_equal(k.paint(raw,lat,lon)[~exact],raw[~exact])
    print('KZ landscape profiles, terrain seams, canopy, fields, clearance and species export passed')
if __name__=='__main__':checks()
