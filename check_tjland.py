"""Exercise real packed river lookups, synthetic terrain, vegetation cells and field meshes."""
import os
from pathlib import Path
from unittest.mock import patch
import check_kgland as kg,check_sughd as sg
from check_kgland import v,np,NS,cover,s,export,geodesy,prepare
import tjland as t
import sughdart

VALLEY=(37.84,68.78)
KHOROG=(37.49,71.55)
EAST=(38.17,73.96)

def terrain():
    assert t.data()['waterways']>2000 and t.banks(*KHOROG)
    for pt,h in [(VALLEY,420),(KHOROG,2100),(EAST,3600),((40.53,72.79),580)]:
        a,b=pt
        frame=geodesy.EnuFrame(a+.12,b-.25,1750)
        y,x=np.mgrid[a-.008:a+.008:150j,b-.01:b+.01:180j]
        z=frame.geodetic_to_enu(y,x,h)[2]
        base=np.full(y.shape,s.DRYGRASS,'B')
        def paint(m,k=slice(None)):
            return t.paint(m[:,k],dict(lat=y[:,k],lon=x[:,k],u=z[:,k]),frame)
        out=paint(base)
        assert np.array_equal(out[:,:67],paint(base,slice(0,67)))
        if pt==KHOROG:assert np.mean(out[t.banks(y,x)]==s.GRASS)>.77
        elif pt==EAST:assert s.GRASS not in out and s.ROCK in out and s.DUSTY in out
        elif pt==VALLEY:assert s.DRYGRASS in out
        else:assert np.array_equal(base,out)
        keep=np.resize(np.array([s.ASPHALT,s.ROCK,s.SNOW,s.LAWN,s.MUD,s.CROP,s.FOREST]),base.shape)
        assert np.array_equal(keep,paint(keep))


def cell(pt,land):
    with patch.object(kg,'SITES',[(*pt,440,0)]):return kg.cell_at(0,land)


def native():
    with patch.object(kg,'SITES',[(*KHOROG,2100,0),(*EAST,3670,0),(*VALLEY,435,0)]):
        a=kg.build(0,'grass')
        assert v.G_POPLAR in a.group
        export(a)
        assert v.G_POPLAR not in kg.build(1,'grass').group
        assert v.G_POPLAR in kg.build(2,'crop').group
        with patch.dict(os.environ,{'BNE_PS_FLATS':'off'}),patch.object(t,'landscape') as hook:
            kg.build(0,'grass')
            hook.assert_not_called()
    cd=cell(VALLEY,'crop')
    chm=cd.layers['canopy']
    road=np.zeros((256,256),bool)
    road[120:137,:]=True
    road[:,94:123]=True
    dry=np.zeros_like(road)
    segments=[(np.array([[5.,128.,251.,128.],[4.,128.,250.,128.]]),np.array([8.,8.]))]
    def grove(lc='crop',h=410.,occupied=road):
        return t.groves(cd.bounds,chm,occupied,cover(lc),(),lambda y,x:np.full(len(y),h),
                        segments,dry)
    p=grove()
    assert len(p)>=5 and np.all(p.group==v.G_POPLAR)
    assert np.array_equal(p.lon,grove().lon) and not t.sample(chm,v._dilate(road,3),p).any()
    assert not len(grove('water')) and not len(grove(h=3580)) and not len(grove(occupied=~dry))
    # Exercise native road extraction with the same segment repeated in all neighbour cells.
    row=cell(VALLEY,'crop')
    row.layers['land_use']=None
    pts=np.column_stack(v._to4326(chm.x0+np.array([5.,251.]),chm.y0-np.full(2,129.)))
    avenue=sg.layer(pts,'secondary','avenue','roads')
    avenue.kind[0]=2
    row.layers['roads']=avenue
    scene=v.Vegetation(NS(cell=lambda *a,**kw:row))
    scene.dem=NS(sample=lambda y,x,zoom:np.full(len(y),425))
    line=scene._build(11240,5280)
    assert 10<len(line)<25 and np.all(line.group==v.G_POPLAR)
    assert np.min(abs(t.pixels(chm,*v._to3857(line.lon,line.lat))[0]-129))>10
    # A water polygon spanning the tree line blocks all candidates.
    west,south,east,north=row.bounds
    row.layers['water']=sg.layer(np.array([[west,south],[east,south],[east,north],[west,north],[west,south]]),
                                 'lake','reservoir','water')
    assert not len(scene._build(11240,5280))
    cd.layers['land_use'].attrs['class']=np.array(['orchard'])
    veg=v.Vegetation(NS(cell=lambda *a,**kw:cd))
    veg.dem=NS(sample=lambda y,x,zoom:np.full(len(y),430))
    p=veg._build(11240,5280)
    assert np.sum((p.group==v.G_DECIDUOUS)&(p.height<5.1))>20
    export(p)


def farm(pt=VALLEY,key='farm',other=None,h=415.):
    frame=geodesy.EnuFrame(*pt)
    y,x,_=frame.enu_to_geodetic(*np.array([[0.,10.],[210.,10.],[210.,80.],[0.,80.],[0.,10.]]).T,0.)
    field=sg.layer(np.column_stack((x,y)),'farmland',key,'land_use')
    layers=[field,field]
    if other=='wheat':field.attrs['crop']=np.array(['wheat'])
    elif other:layers.append(sg.layer(field.lonlat,other,'exclude','land_use'))
    with patch.object(sughdart,'attach',wraps=sughdart.attach) as hook:
        out,_=sg.sg.apply(None,frame,sg.box,list(sg.AVENUE),[sg.WALK],[],[],[],[],[],[],[],None,
                          lambda p:np.full(len(p),h),[],None,layers)
        jobs=hook.call_args.args[1] if hook.called else []
    return out,[j for j in jobs if j.kind=='cotton']


def crops():
    for pt in (VALLEY,sg.FARM):
        out,jobs=farm(pt)
        assert jobs and len({tuple(j.c) for j in jobs})==len(jobs)
        assert all(j.c[1]>=13 for j in jobs)
        m=sughdart.mesh(sg.b,jobs,np.zeros(2))
        far=sughdart.mesh(sg.b,jobs,np.zeros(2),True)
        sg.verify(m);sg.verify(far)
        assert len(far[0])<len(m[0])<56000
        assert sughdart.mesh(sg.b,jobs,np.zeros(2),True,True) is None
        assert not farm(pt,h=1700)[1] and not farm(pt,key='cotton')[1]
        for skip in ('orchard','vineyard','wheat'):assert not farm(pt,other=skip)[1]
    assert not farm(EAST)[1] and not farm((40.53,72.79))[1]

if __name__=='__main__':
    before=Path(v.__file__).read_bytes()
    prepare.build()
    assert Path(v.__file__).read_bytes()==before
    for f in ('earthd','blockworker'):
        assert 'idx=tjland.paint(' in Path('.runtime/server',f+'.py').read_text('utf8')
    terrain()
    native()
    crops()
    print('Tajik terrain, watercourses, country scope, orchard, road clearances, cotton LODs and export passed')
