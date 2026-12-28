"""Check prepared buildings, vineyard clearance, land-cover exclusions and upgrades."""
from check_md_north import b,building,cell,cover,np,v,build,flat,moldova,verify,patch,amland
from check_uzland import s,prepare
import mdsouth as south,mdsteppe as land
import os
COMRAT=(46.30171,28.674973)
CAHUL=(45.91250,28.21304)
FARM=(46.3281589,28.673445)
HOMES=[(46.30,28.65),(45.905,28.196),(46.13,28.80)]
VINES=(46.3197326,28.68356346)
WEST=(45.9302058,28.2113121)

def works(mode,n=1):
    wine=mode in ('cellar','press')
    for i in range(120):
        spec=building('yes',n,32 if wine else 40,14,i,COMRAT if wine else FARM)
        if spec.south_form==mode:
            spec.front=0
            return [(spec,0.,0.)]
    raise AssertionError(mode)

def house(index,pick=0,kind='pastel'):
    for k in range(400):
        spec=building('house',1,14.5,8,k,HOMES[index])
        if moldova.choose(spec,0,0)!=kind or moldova.shared.seed(spec)//111%10==9:continue
        if not pick:
            spec.front=0;spec.md_pitch=True
            return [(spec,0.,0.)]
        pick-=1
    raise AssertionError((index,pick))

def vines(pt=VINES,hazard=False,full=False,heights=flat):
    cd=cell(pt,'grass');chm=cd.layers['canopy']
    busy=np.zeros_like(chm.data,bool)
    if hazard:
        busy[117:135]=True
        busy[36:96,131:178]=True
    arr=land.supplement(cd.bounds,chm,busy,np.full_like(busy,full),*[v._empty() for _ in range(5)],heights)
    return arr[0],chm,busy

def segments(rows,chm):
    x,y=v._to3857(rows.lon,rows.lat)
    for X,Y,yaw,g,lat in zip(x,y,rows.yaw,rows.group,rows.lat):
        t=np.radians(yaw)
        u=np.array([np.cos(t),np.sin(t)])/np.cos(np.radians(lat))
        perp=np.array([-u[1],u[0]])
        group=g==v.G_VINE
        length=v.VINE_ALONG_M if group else v.VINE_SEG_M
        for j in ((-1,0,1) if group else (0,)):
            p=np.array([X,Y])+perp*v.VINE_ROW_M*j
            ends=p+np.array([-.5,.5])[:,None]*length*u
            yield np.column_stack(((ends[:,0]-chm.x0)/chm.dx,(chm.y0-ends[:,1])/chm.dy))

def test():
    assert south.district(*COMRAT)=='Gagauzia' and south.district(*CAHUL)=='Cahul'
    assert south.use(*COMRAT)==south.use(*CAHUL)=='wine' and south.use(*FARM)=='farm'
    for tag in ('house','shop','apartments','school','church','office','garage'):
        for pt in (COMRAT,FARM):
            assert not building(tag,1,30,12,1,pt).south_form
    for role in ('residential','religious','education','retail'):
        assert not south.role('yes',{'subtype':role},400,*COMRAT)
    for pt in [(47.017,28.84),(47.76,27.93),(46.83,29.61),(45.45,28.04),(46.48,30.73)]:
        assert not building('winery',1,30,12,1,pt).south_form
    for items in [works(n) for n in ('cellar','press','grain','barn','shed')]+[house(i) for i in range(3)]:
        for lite in (True,False):
            mesh=b.build(items,lite);verify(mesh)
            assert moldova.MAT in {mesh[4][i] for i in mesh[3]}
        col=b.collision_mesh(items)
        verify(col,True)
        if items[0][0].south_form in ('grain','press'):
            assert not b.collider_boxes(items,0,0)
            assert col[0][:,2].max()>items[0][0].height+2
            for sky in b._sky_mesh(b._sky_simplify(items,copy=True)):verify(sky)
    for pt in [VINES,WEST]:
        rows,chm,mask=vines(pt,True)
        assert len(rows)>0 and not amland.sample(chm,v._dilate(mask,2),rows).any()
        # A gap splits three-row groups into many individual pieces.
        def length(data):return np.where(data.group==v.G_VINE,3*v.VINE_ALONG_M,v.VINE_SEG_M).sum()
        assert length(vines(pt)[0])>length(rows)
        for p,q in segments(rows,chm):
            c,r=np.linspace(p,q,64).astype(int).T
            assert not mask[r,c].any()
        assert not len(vines(pt,full=True)[0])
        assert not len(vines(pt,heights=None)[0])
        result=build(pt,170,'grass')
        assert np.isin(result.group,[v.G_VINE,v.G_VINE_ROW]).any()
        print(pt,'native items',len(result),'with road and building',len(rows))
    assert not len(vines((47.01,28.83))[0])
    with patch.dict(os.environ,{'BNE_PS_FLATS':'off'}),patch.object(b.ps5,'MODE','off'):
        assert not building('industrial',1,35,14,1,CAHUL).south_form
        assert not np.isin(build(VINES,170,'grass').group,[v.G_VINE,v.G_VINE_ROW]).any()
    for (a,c),dry in [((45.813,28.457),True),((46.143,28.55),True),((45.905,28.196),False),
                      ((46.298,28.656),False),((47.38,28.82),False),((45.45,28.04),False),((46.73,29.67),False)]:
        y,x=np.mgrid[a-.004:a+.004:91j,c-.006:c+.006:130j]
        def paint(m,col=slice(None)):return land.paint(m[:,col],dict(lat=y[:,col],lon=x[:,col]))
        src=np.full(y.shape,s.GRASS,'B')
        out=paint(src)
        assert np.all(src==s.GRASS)
        assert np.array_equal(out[:,:50],paint(src,slice(0,50)))
        keep=np.resize([s.ASPHALT,s.LAWN,s.FOREST,s.CROP,s.COBBLE,s.MUD],src.shape)
        assert np.array_equal(keep,paint(keep))
        ratio=(out==s.DRYGRASS).mean()
        if a==46.73:  # Mixed South/Dniester tile, check the individual replacements.
            changed=out==s.DRYGRASS
            assert all(moldova.zone(float(i),float(j))=='South' for i,j in zip(y[changed],x[changed]))
        else:assert (.15<ratio<.98 if dry else ratio==0),(a,c,ratio)
    prepare.build()
    code=(prepare.RUN/'server/vegetation.py').read_text('utf8')
    assert code.count('mdsteppe.supplement(')==code.count('mdorchards.landscape(')==code.count('mdsouth=1')==1
    print('Southern Moldova OK')
if __name__=='__main__':test()
