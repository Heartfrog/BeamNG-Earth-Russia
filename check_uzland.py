"""Exercise the prepared vegetation pipeline and terrain grids at Uzbek coordinates."""
from check_tjland import kg,np,patch,v,cell,s,geodesy,export,cover,NS,prepare
from pathlib import Path
import kgland
import os
import uzland as t,fergana
from geroadart import Job

PARK=(41.328441,69.242372)
VALLEY=(40.391,71.774)
GRAPES=(40.145053,66.758590)
SAMARKAND=(39.688491,66.947358)
BUKHARA=(39.780377,64.451509)
KHOREZM=(41.427170,60.340943)
DESERT=(42.44,63.98)
DELTA=(42.672453,59.488868)
ARAL=(44.1,59.37)
EAST=(41.544,70.02)
SOUTH=(37.291509,67.358491)

def build(pt,h,land):
    with patch.object(kg,'SITES',[(*pt,h,0)]):return kg.build(0,land)

def terrain():
    assert t.data()['counts']['wet']>3000
    for key in t.data()['layers']:
        spans=t.edges(key)
        assert len(spans)%2==0 and np.all(spans[1:]>=spans[:-1])
    last=t.edges('wet')[-2]
    assert int(last)>2**32
    r,c=divmod(int(last),100000)
    assert t.mapped('wet',np.array([36+r/6400]),np.array([55+c/5000]))[0]
    for pt,h in [(PARK,460),(VALLEY,420),(GRAPES,720),(SAMARKAND,870),(BUKHARA,210),
                 (KHOREZM,110),(DESERT,230),(DELTA,95),(ARAL,51),(EAST,2470),(EAST,3550),(SOUTH,430),
                 ((40.523,72.8),1800),((38.55,68.78),1130),((43.25,76.94),730)]:
        a,b=pt
        y,x=np.mgrid[a-.008:a+.008:120j,b-.010:b+.010:145j]
        frame=geodesy.EnuFrame(a+.3,b-.12,1520)
        u=frame.geodetic_to_enu(y,x,h)[2]
        src=np.full(y.shape,s.DRYGRASS,'B')
        def paint(m,sl=slice(None)):
            return t.paint(m[:,sl],dict(lat=y[:,sl],lon=x[:,sl],u=u[:,sl]),frame)
        out=paint(src)
        assert np.all(src==s.DRYGRASS)
        assert np.array_equal(out[:,:54],paint(src,slice(0,54)))
        keep=np.resize([s.ROCK,s.MUD,s.ASPHALT,s.LAWN,s.CROP,s.SNOW,s.FOREST,s.COBBLE],src.shape)
        assert np.array_equal(paint(keep),keep)
        if pt==PARK:assert s.LAWN in out
        if pt in (SAMARKAND,KHOREZM,DELTA,SOUTH,BUKHARA):
            assert (out[t.mapped('wet',y,x)]==s.GRASS).mean()>.72,pt
        if pt==DESERT:assert s.SAND in out and s.ROCK in out
        if pt==BUKHARA:assert s.SAND in out and s.GRASS in out
        if pt==ARAL:assert set(np.unique(out))=={s.SAND,s.DUSTY}
        if pt==EAST:assert (out==s.ROCK).mean()>.88 if h>3100 else (out==s.GRASS).mean()>.6
        if not t.inside(y,x).any():assert np.array_equal(src,out)
    # Check mixed-country tiles against the native country index.
    for a,b in ((40.53,72.78),(41.46,69.12),(39.43,67.36)):
        y,x=np.mgrid[a-.095:a+.095:116j,b-.12:b+.12:132j]
        mask=kgland._country(y,x,'UZ')
        assert np.array_equal(mask,t.inside(y,x))
        frame=geodesy.EnuFrame(a,b)
        out=t.paint(np.full(y.shape,s.DRYGRASS,'B'),dict(lat=y,lon=x,u=frame.geodetic_to_enu(y,x,2400.)[2]),frame)
        assert np.all(out[~mask]==s.DRYGRASS)

def native():
    for pt,h,land,key in [(PARK,460,'grass',v.G_OAK_WEST),(VALLEY,430,'crop',v.G_POPLAR),
                          (GRAPES,830,'crop',v.G_VINE_ROW),(EAST,2300,'tree',v.G_JUNIPER),
                          (DELTA,100,'grass',v.G_POPLAR),(KHOREZM,125,'grass',v.G_POPLAR),
                          (SOUTH,410,'grass',v.G_POPLAR),(BUKHARA,240,'grass',v.G_POPLAR)]:
        out=build(pt,h,land)
        assert key in out.group,(pt,key,np.unique(out.group))
        export(out)
    a=build(DESERT,210,'bare');b=build(ARAL,50,'bare')
    assert len(a)>len(b) and v.G_DESERT_SHRUB in a.group
    assert v.G_JUNIPER not in build(EAST,3500,'grass').group
    with patch.dict(os.environ,{'BNE_PS_FLATS':'off'}),patch.object(t,'landscape') as hook:
        build(VALLEY,430,'grass')
        hook.assert_not_called()
    field=cell(GRAPES,'crop')
    chm=field.layers['canopy'];blank=np.zeros_like(chm.data,bool)
    assert not len(t.add_vines(field.bounds,chm,blank,blank,~blank,None,v._empty()))
    assert not len(t.add_vines(field.bounds,chm,~blank,blank,blank,None,v._empty()))

def clearances():
    cd=cell(VALLEY,'crop')
    chm=cd.layers['canopy']
    road=np.zeros_like(chm.data,bool);road[120:138]=True
    busy=road.copy();busy[:,92:122]=True;busy[85:174,164:198]=True
    segments=[(np.array([[1.,129.,251.,129.],[2.,129.,251.,129.]]),np.array([9.,9.]))]
    def run(z,land='crop',mask=busy,existing=()):
        return t.groves(cd.bounds,chm,mask,cover(land),existing,z,segments,road)
    level=lambda y,x:np.full(len(y),440.)
    p=run(level)
    assert len(p) and v.G_POPLAR in p.group
    assert not t.sample(chm,v._dilate(busy,4),p).any()
    assert np.array_equal(p.lon,run(level).lon)
    assert not len(run(level,existing=[p]))
    assert not len(run(level,land='water')) and not len(run(level,mask=~road|road))
    assert not len(run(None)) and not len(run(lambda y,x:y*200000))
    assert not len(run(lambda y,x:None))
    with patch.object(t,'mapped',side_effect=lambda key,y,x:np.full(len(y),key=='works')):
        assert not len(run(level))
    for pt,expected in [((40.660238,72.088864),'cotton'),(GRAPES,None),((39.745383,64.362567),None)]:
        j=Job('crop',np.zeros(2),np.array([1.,0.]),410.,6.,seed=99)
        result=fergana.crops(geodesy.EnuFrame(*pt),[j],[])
        assert (result[0].kind if result else None)==expected,pt

if __name__=='__main__':
    before=Path(v.__file__).read_bytes()
    prepare.build()
    assert Path(v.__file__).read_bytes()==before
    for f in ('earthd','blockworker'):
        assert 'idx=uzland.paint(' in Path('.runtime/server',f+'.py').read_text('utf8')
    terrain();native();clearances()
    print('Uzbek terrain, native vegetation, regional planting, crop priority, exclusions and export passed')
