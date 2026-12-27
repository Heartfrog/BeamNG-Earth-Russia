"""Kyrgyz terrain, native vegetation generation, border scope, clipping and tile export."""
from unittest.mock import patch
from pathlib import Path
import os
import check_kzland as fixture
from check_kzland import np,v,NS,cover,s,export
import geodesy,kgland as kg,russian,prepare

# Representative elevations in metres. Synthetic cover for deterministic offline tests.
SITES=[(41.32332,72.90125,1856,kg.WALNUT),(42.32644,78.46494,2596,kg.UPLAND),
       (42.79867,74.10487,789,kg.VALLEY),(42.38539,76.09523,1646,kg.DRY),
       (41.91613,75.06640,3021,kg.ALPINE),(42.30476,78.48085,3910,kg.HIGH)]


def cell_at(site,land):
    with patch.object(fixture,'SITES',[SITES[site][:2]]):
        return fixture.cell_at(1,land)


def build(site,land,alt=None):
    cell=cell_at(site,land)
    if land=='tree':
        data=cell.layers['canopy'].data
        data[10:242:18,10:242:18]=13
        data[11:243:18,10:242:18]=16
    veg=v.Vegetation(NS(cell=lambda *a,**kw:cell))
    height=SITES[site][2] if alt is None else alt
    veg.dem=NS(sample=lambda y,x,zoom:np.full(len(y),height))
    return veg._build(11240,5280)


def terrain():
    for a,b,h,zone in SITES:
        assert kg.profiles(a,b,h)==zone
        y,x=np.mgrid[a-.008:a+.008:100j,b-.009:b+.009:100j]
        frame=geodesy.EnuFrame(a+.1,b-.2,540.)
        u=frame.geodetic_to_enu(y,x,h)[2]
        base=np.full_like(y,s.GRASS,np.uint8)
        def paint(m,slice_=slice(None)):
            return kg.paint(m[:,slice_],dict(lat=y[:,slice_],lon=x[:,slice_],u=u[:,slice_]),frame)
        out=paint(base)
        assert np.all(base==s.GRASS)
        assert np.array_equal(out[:,:47],paint(base,slice(0,47)))
        if zone==kg.DRY:assert (out==s.DRYGRASS).mean()>.52 and s.DUSTY in out
        if zone==kg.ALPINE:assert (out==s.GRASS).mean()>.6 and s.DRYGRASS in out
        if zone==kg.HIGH:assert s.ROCK in paint(np.full_like(base,s.LOOSE))
        protected=np.resize(np.array([s.ASPHALT,s.ROCK,s.SNOW,s.LAWN,s.MUD,s.CROP,s.FOREST]),base.shape)
        assert np.array_equal(protected,paint(protected))
    # A full local block near a boundary must agree with per-point polygon lookup.
    for a,b in ((43.102,74.60),(40.15,71.10)):
        y,x=np.mgrid[a-.022:a+.022:75j,b-.025:b+.025:87j]
        exact=kg._country(y,x)
        assert exact.any() and not exact.all() and np.array_equal(kg.inside(y,x),exact)
    # Native country index, across both the north and the Fergana patchwork.
    for y,x in (np.mgrid[42.76:43.23:80j,74.4:74.6:21j],np.mgrid[39.8:40.7:99j,70.8:72.8:55j]):
        mask=(np.array(russian.borders().codes_at(np.c_[y.ravel(),x.ravel()]))=='KG').reshape(y.shape)
        assert mask.any() and not mask.all()
        assert np.array_equal(kg.profiles(y,x,3500)!=0,mask)
        fr=geodesy.EnuFrame(41.,72.)
        raw=np.full(y.shape,s.DRYGRASS,np.uint8)
        painted=kg.paint(raw,dict(lat=y,lon=x,u=fr.geodetic_to_enu(y,x,3100.)[2]),fr)
        assert np.array_equal(painted[~mask],raw[~mask])


def crowns():
    nuts=build(0,'tree')
    fir=build(1,'tree')
    assert v.G_OAK_WEST in nuts.group and v.G_OAK_WEST_CLUMP in nuts.group
    assert v.G_FIR in fir.group and v.G_CONIFER_CLUMP in fir.group
    assert v.G_FIR not in build(1,'tree',900).group
    assert v.G_FIR not in build(1,'tree',3800).group
    assert v.G_OAK_WEST not in build(0,'tree',3000).group
    assert v.G_DESERT_SHRUB in build(3,'shrub').group
    assert v.KIND_TREE not in build(4,'grass').kind
    export(v._concat(nuts,fir))
    with patch.object(fixture,'SITES',[SITES[0][:2]]):
        t=fixture.trees(1)
    code=np.zeros(len(t),'B')
    code[:300]=1
    kg.canopy(t,cover('tree').sample(t.lon,t.lat),code,np.zeros(len(t),bool),None)
    assert np.all(t.group[:300]==v.G_DECIDUOUS)
    assert np.mean(t.group[300:]==v.G_OAK_WEST)>.4
    with patch.dict(os.environ,{'BNE_PS_FLATS':'off'}),patch.object(kg,'canopy') as hook:
        build(1,'tree')
        hook.assert_not_called()


def fields():
    cell=cell_at(2,'crop')
    chm=cell.layers['canopy']
    blank=np.zeros_like(chm.data,bool)
    road=blank.copy()
    road[:,118:134]=True
    blocked=blank.copy()
    blocked[183:230,150:172]=True
    def belts(lc='crop',occupied=blank,h=780.,existing=None):
        return kg.landscape(cell.bounds,cell.layers['land_use'],chm,blocked,blank,road,occupied,blank,cover(lc),
                            v._empty() if existing is None else existing,*(v._empty() for _ in range(6)),
                            lambda y,x:np.full(len(y),h),blank)[0]
    p=belts()
    assert len(p)>=4 and np.all(p.group==v.G_POPLAR)
    assert np.array_equal(p.lon,belts().lon)
    assert not kg.sample(chm,v._dilate(road|blocked,5),p).any()
    assert not len(belts('grass')) and not len(belts('water')) and not len(belts(h=3100))
    assert not len(belts(occupied=~blank)) and not len(belts(existing=p))
    assert v.G_POPLAR in build(2,'crop').group


if __name__=='__main__':
    before=Path(v.__file__).read_bytes()
    prepare.build()
    assert Path(v.__file__).read_bytes()==before
    assert all('idx=kgland.paint(' in Path('.runtime/server',f+'.py').read_text('utf8')
               for f in ('earthd','blockworker'))
    terrain()
    crowns()
    fields()
    print('KG elevation bands, masks, terrain seams, distant crowns, export and farmland passed')
