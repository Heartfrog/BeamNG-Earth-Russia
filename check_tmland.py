"""Deterministic masks, game vegetation export and TM crop geometry on simulated terrain."""
from check_uzland import build,cell,v,s,geodesy,np,patch,cover,export,prepare,Job,kgland,os,Path
import tmland as t,roads,sughdart
from check_estates import verify

PARK=(37.940622,58.390462)
CANAL=(37.805756,62.856733)
MARY=(37.582607,61.83358)
COTTON=(38.30598,62.0208)
AMU=(39.10129,63.629355)
NORTH=(41.789032,59.900645)
DESERT=(40.35,59.58)
HILLS=(37.82,58.02)
WEST=(39.55,54.53)
COAST=(39.951796,52.85684)

def terrain():
    assert t.data()['counts'][str(t.MAIN)]>=100
    for pt,h in [(PARK,220),(CANAL,200),(MARY,210),(COTTON,210),(NORTH,90),(AMU,180),
                 (DESERT,240),(HILLS,1530),(WEST,1050),(COAST,14),((36.94,59.02),1000),
                 ((39.38,64.24),330),((41.32,69.22),440)]:
        a,b=pt
        frame=geodesy.EnuFrame(a+.12,b-.11,830)
        y,x=np.mgrid[a-.005:a+.005:120j,b-.007:b+.007:150j]
        native=np.full_like(y,s.DRYGRASS,'B')
        f=t.flags(y,x)
        def apply(m,ix=slice(None)):
            return t.paint(m[:,ix],dict(lat=y[:,ix],lon=x[:,ix],u=frame.geodetic_to_enu(y[:,ix],x[:,ix],h)[2]),frame)
        out=apply(native)
        assert (native==s.DRYGRASS).all()
        assert np.array_equal(out[:,:48],apply(native,slice(0,48))),pt
        mask=kgland._country(y,x,'TM')
        assert np.array_equal(mask,t.inside(y,x))
        assert np.all(out[~mask]==s.DRYGRASS)
        keep=np.resize(np.array([s.ASPHALT,s.SNOW,s.CROP,s.FOREST,s.MUD,s.LAWN],dtype='B'),y.shape)
        assert np.array_equal(keep,apply(keep))
        if pt==PARK:assert s.LAWN in out
        if pt==CANAL:
            assert t.has(f,t.MAIN).any()
            assert np.all(out[t.has(f,t.CHANNEL)]==s.DRYGRASS)
            bank=t.has(f,t.MAIN)&~t.has(f,t.CHANNEL)
            assert (out[bank]==s.GRASS).mean()>.68
            assert not (out[~t.has(f,t.WET)]==s.GRASS).any()
        if pt==COTTON:assert s.CROP in out
        if pt==DESERT:assert (out==s.SAND).mean()>.5
        if pt==WEST:assert (out==s.ROCK).mean()>.53
        if pt==HILLS:assert {s.ROCK,s.GRASS,s.DRYGRASS}<=set(out.ravel())
    rgb=np.full((132,241,3),[186,149,108],dtype='B')
    pic=t.tint(rgb,geodesy.EnuFrame(*CANAL),-300,-300,600)
    assert np.any(pic!=rgb) and np.array_equal(pic[65,120],rgb[65,120])
    assert np.array_equal(t.tint(rgb,geodesy.EnuFrame(39.77,64.4),0,0,500),rgb)

def native():
    for pt,h,land,group in [(PARK,245,'grass',v.G_OAK_WEST),(CANAL,210,'bare',v.G_POPLAR),
                            (NORTH,100,'grass',v.G_POPLAR),(AMU,180,'grass',v.G_POPLAR),
                            (MARY,218,'grass',v.G_DECIDUOUS),(DESERT,205,'bare',v.G_DESERT_SHRUB),
                            (HILLS,1600,'tree',v.G_JUNIPER),(COAST,15,'grass',v.G_PALM)]:
        out=build(pt,h,land)
        assert group in out.group,(pt,np.unique(out.group))
        if pt in (CANAL,AMU,NORTH):
            f=t.flags(out.lat[out.group==group],out.lon[out.group==group])
            assert t.has(f,t.WET).all() and not t.has(f,t.CHANNEL).any()
        if pt==MARY:assert 10<len(out)<480
        export(out)
    for pt in (NORTH,AMU):
        # Native farmland hedges must not displace an entire poplar windbreak.
        assert (build(pt,180,'crop').group==v.G_POPLAR).sum()>=6
    with patch.dict(os.environ,{'BNE_PS_FLATS':'off'}),patch.object(t,'landscape') as hook:
        build(CANAL,210,'grass')
        hook.assert_not_called()
    cd=cell(CANAL,'grass');chm=cd.layers['canopy']
    busy=np.zeros_like(chm.data,bool);busy[105:120]=True;busy[52:152,125:147]=True
    def run(z=lambda y,x:np.full(len(y),200.),land='grass',other=()):
        return t.groves(cd.bounds,chm,busy,cover(land),other,z,[])
    p=run()
    assert len(p) and not t.sample(chm,v._dilate(busy,4),p).any()
    assert np.array_equal(p.lat,run().lat)
    assert not len(run(None)) and not len(run(lambda y,x:y*2e5))
    assert not len(run(land='water')) and not len(run(other=[p]))
    assert not len(run(lambda y,x:None))

def farms():
    pt=(37.675,61.78)
    frame=geodesy.EnuFrame(*pt)
    field=cell(pt,'crop').layers['land_use']
    field.attrs['crop']=np.array(['cotton'])
    road=('r',roads.Spec(6,'paved',False,'primary',False),np.array([[-144.,0.,0.],[144.,0.,0.]]),6)
    def run(rings=()):
        return t.apply(None,frame,(-128,-128,128,128),[road],[],[],[],[],[],rings,[],[],None,lambda p:np.zeros(len(p)),[],None,[field])
    with patch.object(sughdart,'attach',wraps=sughdart.attach) as mock:
        scene=run()
        jobs=mock.call_args.args[1]
        assert jobs and all(j.kind=='cotton' and abs(j.c[1])>5 for j in jobs)
        verify(scene[0][0]);verify(scene[0][0][6])
    assert not run([np.array([[-130.,-130.],[130.,130.]])])
    field.attrs['crop']=np.array(['wheat'])
    assert not run()
    j=Job('crop',np.zeros(2),np.array([1.,0.]),210.,6.,seed=99)
    assert t.crops(geodesy.EnuFrame(*COTTON),[j],[])[0].kind=='cotton'
    for site in (MARY,CANAL,(41.32,69.22)):assert not t.crops(geodesy.EnuFrame(*site),[j],[])
    cd=cell(pt,'crop')
    mask=np.zeros_like(cd.layers['canopy'].data,bool)
    p=t.landscape(cd.bounds,cd.layers['land_use'],cd.layers['canopy'],mask,mask,mask,mask,mask,
                  cover('crop'),*(v._empty() for _ in range(7)),lambda y,x:np.full(len(y),220.),[],[])[0]
    assert v.G_POPLAR in p.group

if __name__=='__main__':
    before=Path(v.__file__).read_bytes()
    prepare.build()
    assert Path(v.__file__).read_bytes()==before
    for f in ('earthd','blockworker'):
        assert 'idx=tmland.paint(' in Path('.runtime/server',f+'.py').read_text('utf8')
    terrain();native();farms()
    print('Turkmen canal, orchard, eight landscapes, geometry, native export, borders and exclusions passed')
