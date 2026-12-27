"""Rural Uzbek placement and model integration checks."""
from check_sughd import sample,meshes,geodesy,AVENUE,WALK,box,SQUARE_BOX,verify,zero,layer,np,b
from check_uzbekistan import street,links,patch
from check_tjland import cell,NS,v,export
import fergana as fg
from geroadart import Job

VALLEY=(40.391,71.774)
MARKET=(40.479048,71.720305)
FARM=(40.482759,71.583276)
def run(pt,roads=(),walks=(),bounds=SQUARE_BOX,fields=(),rings=(),items=()):
    f=geodesy.EnuFrame(*pt)
    return fg.plan(f,bounds,list(roads),list(walks),[],[],[],[],list(rings),[],[],None,zero,items,None,fields)

def models():
    for cls,w,d,kw,expected in [('mosque',18,13,{},'mosque'),('marketplace',29,15,{},'bazaar'),
                 ('barn',18,9,{},'shed'),('farm_auxiliary',42,27,{},'farm'),
                 ('industrial',46,18,dict(product='silk'),'silk'),('factory',39,23,dict(industrial='textiles'),'textile')]:
        s=sample(cls,w,d,point=VALLEY,**kw)
        assert s.uz_farm==expected,(cls,s.uz_farm)
        it=[(s,0.,0.)]
        meshes(it,fg.art.MAT)
        assert not b.collider_boxes(it,0.,0.)
        assert not fg.active(s,0.,4.)
        for point in ((41.31,69.28),(40.523,72.8),(40.28,69.62),(39.6549,66.9757)):
            assert not sample(cls,w,d,point=point,**kw).uz_farm
    assert not sample('place_of_worship',point=VALLEY,religion='christian').uz_farm
    for cls in ('house','school','apartments','church','hospital'):
        assert not sample(cls,point=MARKET).uz_farm
    with patch.object(b.ps5,'MODE','off'):
        assert not sample('barn',point=VALLEY).uz_farm
    assert fg.hint(40.47593,71.717258,480)=='silk'
    assert fg.hint(40.493529,71.73705,480)=='textile'
    assert fg.hint(40.46594,71.74393,250)=='mosque'
    assert sum(len(links(s)) for s,_,_ in street())==10

def fields():
    f=geodesy.EnuFrame(*VALLEY)
    p=np.array([[0.,10.],[210.,10.],[210.,80.],[0.,80.],[0.,10.]])
    y,x,_=f.enu_to_geodetic(*p.T,0.)
    field=layer(np.column_stack((x,y)),'farmland','farm','land_use')
    def test(tag):
        field.attrs['crop']=np.array([tag])
        return run(VALLEY,AVENUE,[WALK],box,[field,field])
    water,trees,jobs=test('cotton')
    assert trees and all(t[0]=='poplar' and 12<=t[6]<=18 for t in trees)
    assert {'kz_aryk','kz_grate','kz_slab','az_irrigation'}<={j.kind for j in water},set(j.kind for j in water)
    assert jobs and all(j.kind=='cotton' for j in jobs)
    assert len(set(tuple(j.c) for j in jobs))==len(jobs)
    out=fg.art.attach(None,jobs,box)
    assert not out[1] and out[2] is None
    for m in out[0]:verify(m);verify(m[6])
    for other in ('rice','wheat','corn'):assert not test(other)[2]
    for pt in ((40.660238,72.088864),(39.843137,64.467737)):
        frame=geodesy.EnuFrame(*pt)
        job=Job('crop',np.zeros(2),np.array([1.,0.]),400.,6.,seed=99)
        assert fg.crops(frame,[job],[])[0].kind=='cotton'
    print(len(trees),'poplars',len(water),'channels and covers',len(jobs),'cotton rows')
    for pt in [MARKET,FARM,(40.352463,71.461362)]:
        trade=run(pt)[2]
        print(pt,[j.kind for j in trade])
        if pt==MARKET:assert any(j.kind in ('stall','aisle','strip') for j in trade)
        if not trade:continue
        out=fg.art.attach(None,trade,SQUARE_BOX)
        for m in out[0]:verify(m);verify(m[6])
        verify(out[2],True)
        assert not run(pt,rings=[np.array([[-251.,-251.],[251.,251.]])])[2]
    assert any(j.kind=='compound' for pt in [FARM,(40.352463,71.461362)] for j in run(pt)[2])
    road=[('a',AVENUE[0][1]._replace(cls='residential'),AVENUE[0][2],0.)]
    assert run(VALLEY,road,[],box,rings=[np.array([[12.,18.],[34.,24.]])])[0]
    result=[]
    fg.frontage(road,np.array([26.,11.]),32,lambda *a:result.append(a) or True)
    assert len(result)==1 and result[0][1][1]>8.
    gate=street(n=1)[0][0]
    c,u,w,offset=gate.ps_yard[:4]
    target=np.array([75.,8.])
    gate.ps_yard=(target-np.asarray(box[:2])-u*offset,u,w,offset,0,1,None,[])
    water,_,_=run(VALLEY,AVENUE,[dict(WALK,drives=[],ramps=[])],box,items=[(gate,0.,0.)])
    assert any(j.kind=='kz_slab' and abs(j.c[0]-75.)<=j.width/2 for j in water)
    assert run((40.523,72.8),road,[WALK],box)==([],[],[])

def orchards():
    cd=cell(VALLEY,'crop')
    lu=cd.layers['land_use']
    lu.attrs['class']=np.array(['orchard'])
    veg=v.Vegetation(NS(cell=lambda *a,**kw:cd))
    veg.dem=NS(sample=lambda y,x,zoom:np.full(len(y),430))
    for k,h in fg.FRUIT.items():
        lu.attrs['trees']=np.array([k+'_trees'])
        p=veg._build(11240,5280)
        group=v.G_OAK_WEST if k=='mulberry' else v.G_DECIDUOUS
        assert np.sum((p.group==group)&(abs(p.height-h)<.41))>20,k
        export(p)
    lu.attrs['class']=np.array(['vineyard'])
    p=veg._build(11240,5280)
    assert len(p)
    export(p)

if __name__=='__main__':
    models();fields();orchards()
    print('Fergana geometry, collision, crop, orchard, village and scope checks passed')
