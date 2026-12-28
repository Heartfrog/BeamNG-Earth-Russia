"""Offline Moldova terrain, vegetation export, boundary, clearance and sunflower mesh checks."""
from check_tmland import build,cell,v,s,geodesy,np,patch,cover,export,prepare,os,Path,roads,verify
import mdland as m,mdsun,amland
PARK=(46.989,28.84)
NORTH=(47.770402,27.882069)
CODRII=(47.081437,28.334655)
CENTRAL=(47.097471,28.75)
NISTRU=(47.343046,29.16)
CLIFF=(47.3423673,29.0641378)
PRUT=(47.231782,27.755)
SUN=(46.009138,28.509138)
GAG=(46.315,28.675862)
SITES=[(PARK,m.PARK),(NORTH,m.FRUIT),(CODRII,m.WOOD),(CENTRAL,m.VINE),(NISTRU,m.NISTRU),
       (CLIFF,m.CLIFF),(PRUT,m.PRUT),(SUN,m.SUN),(GAG,m.GAG)]

def surfaces():
    for (a,b),flag in SITES+[((47.16,27.59),0),((48.46,27.52),0),((46.47,30.0),0)]:
        if flag:assert m.has(m.flags(a,b),flag)
        y,x=np.mgrid[a-.006:a+.006:151j,b-.009:b+.009:171j]
        base=np.full_like(y,s.GRASS,'B')
        def run(t,sl=slice(None)):return m.paint(t[:,sl],dict(lat=y[:,sl],lon=x[:,sl]))
        out=run(base)
        assert np.all(base==s.GRASS)
        assert np.array_equal(out[:,:80],run(base,slice(0,80)))
        assert not (out[~m.inside(y,x)]!=s.GRASS).any()
        fixed=np.resize(np.array([s.ASPHALT,s.COBBLE,s.MUD,s.LAWN,s.FOREST,s.SNOW],dtype='B'),y.shape)
        assert np.array_equal(fixed,run(fixed))
        if flag==m.CLIFF:assert s.ROCK in out
        if flag==m.WOOD:assert s.FOREST in out
        if flag==m.SUN:assert s.CROP in out
        if flag==m.GAG:assert s.DRYGRASS in out
    for pt in (SUN,CODRII,PARK,CLIFF,(47.16,27.59)):
        pic=np.full((240,240,3),[162,161,91],'B')
        pic[:16]=120
        new=m.tint(pic,geodesy.EnuFrame(*pt),-160,-160,320)
        assert np.array_equal(pic[:16],new[:16])
        assert np.any(new!=pic)==(pt!=(47.16,27.59))

def trees():
    for pt,g in [(PARK,v.G_OAK_WEST),(NORTH,v.G_DECIDUOUS),(CODRII,v.G_OAK_WEST),
                 (CENTRAL,v.G_VINE),(NISTRU,v.G_POPLAR),(PRUT,v.G_POPLAR)]:
        out=build(pt,160,'grass')
        assert g in out.group and m.inside(out.lat[out.group==g],out.lon[out.group==g]).all()
        if pt==PRUT:
            # The base engine also scatters shrubs on the Romanian bank.
            with patch.dict(os.environ,{'BNE_PS_FLATS':'off'}):base=build(pt,160,'grass')
            def outside(p):
                i=~m.inside(p.lat,p.lon)
                return list(zip(p.lat[i],p.lon[i],p.group[i],p.height[i]))
            assert outside(out)==outside(base)
        export(out)
        print(pt,len(out),'native items')
    assert (build(CODRII,211,'tree').group==v.G_OAK_WEST).sum()>60
    with patch.dict(os.environ,{'BNE_PS_FLATS':'off'}),patch.object(m,'landscape') as hook:
        build(PARK,140,'grass')
        hook.assert_not_called()
    cd=cell(CODRII,'grass')
    chm=cd.layers['canopy']
    busy=np.zeros_like(chm.data,bool);busy[105:120]=True;busy[52:152,125:147]=True
    def grow(h=lambda y,x:np.full(len(y),172.),existing=()):
        return m.groves(cd.bounds,chm,busy,cover('grass'),existing,h,[])
    out=grow()
    assert 80<len(out)<=260 and not amland.sample(chm,v._dilate(busy,3),out).any()
    assert np.array_equal(out.lon,grow().lon)
    assert not len(grow(None)) and not len(grow(lambda y,x:y*1e6)) and not len(grow(lambda y,x:y*np.nan))
    assert not np.intersect1d(out.lon,grow(existing=(out,)).lon).size
    cd=cell(PARK,'grass')
    chm=cd.layers['canopy']
    busy[:]=False;busy[105:114]=True
    segments=[(np.array([[5.,109.,250.,109.],[4.,108.,250.,108.]]),np.array([5.,5.]))]
    avenue=m.groves(cd.bounds,chm,busy,cover('crop'),(),lambda y,x:y*0+50,segments)
    assert len(avenue)>=4 and not amland.sample(chm,v._dilate(busy,2),avenue).any()

def sunflower():
    field=cell(SUN,'crop').layers['land_use']
    road=('r',roads.Spec(6,'paved',False,'primary',False),np.array([[-144.,0.,0.],[144.,0.,0.]]),6)
    def run(rings=()):
        return mdsun.apply(None,geodesy.EnuFrame(*SUN),(-128,-128,128,128),[road],[],[],[],[],[],rings,
                           [],[],None,lambda p:np.zeros(len(p)),[],None,[field])
    with patch.object(mdsun,'mesh',wraps=mdsun.mesh) as hook:
        scene=run()
        jobs=hook.call_args.args[1]
        assert jobs and all(abs(j.c[1])>5.5 for j in jobs)
        mesh=scene[0][0]
        verify(mesh);verify(mesh[6])
        assert len(mesh[6][0])<len(mesh[0])<56000 and scene[2] is None and not scene[1]
        assert not mdsun.select(geodesy.EnuFrame(47.16,27.59),jobs)
        print(len(jobs),'flower strips',len(mesh[0]),len(mesh[6][0]),'vertices near and far')
    assert not run([np.array([[-160,-160],[160,160]])])
    field.attrs['crop']=np.array(['wheat'])
    assert not run()

if __name__=='__main__':
    before=Path(v.__file__).read_bytes()
    prepare.build()
    assert Path(v.__file__).read_bytes()==before
    assert before.count(b'mdland.landscape(')==1
    surfaces();trees();sunflower()
    print('Moldova vegetation, terrain, placement, exclusions and export passed')
