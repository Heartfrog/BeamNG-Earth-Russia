"""Offline Uzbek road, collision, shoreline and placement checks."""
from check_kghighways import b,geodesy,np,sp,box,line,flat,roads,patch,slope
from check_pavement import tile,layers,rp,urban,way
import uzhighways as h,uzpavement as pv,check_roadrelief as rr
import os,powerlines
from geroadart import Job

def check():
    frame=geodesy.EnuFrame
    city=frame(41.311,69.276)
    old=frame(39.77495,64.416)
    village=frame(40.592,71.46)
    desert=frame(43.55,58.)
    peak=frame(41.1024592,70.5141824)
    other=frame(43.23,76.88)
    def surface(f,material='',condition='',cls='residential',town=False):
        ch,rows=tile(material,condition,cls,frame=f,town=town)
        return [c['m'].split('_')[-1] for c in layers(ch)],rows[0][1]
    assert rp.region(city,box).cc=='UZ' and not h.interior(other,box)
    assert surface(city,'asphalt','','primary')[0][0]=='new'
    assert surface(city,'asphalt','bad','primary')[0][0].startswith('poor')
    assert surface(city,'concrete','good','trunk')[0][0]=='concrete'
    assert surface(peak,'asphalt','','trunk')[0][0] in ('weathered','repaired')
    # Unlabelled source way splits should not create short changes of surface.
    assert len({pv.select(peak,line,sp,'test'+str(i),'standard','',i/20,'asphalt') for i in range(20)})==1
    assert surface(old,town=True)[0][0] in ('pavers','setts')
    assert surface(old,town=True)[1].width==4.8
    assert surface(village,'asphalt',town=True)[1].width==5.6
    assert surface(village,'dirt')[0][0]=='earth'
    assert surface(village,'gravel')[0][0]=='gravel'
    assert surface(village,'concrete:plates','bad')[0][0].startswith('broken')
    assert surface(other,town=True)[1].width>6
    f=way(village,'asphalt','','residential',line)
    f.attrs['osm_width']=np.array([8.])
    assert roads.road_specs(f,urban)[0].width>=8
    row=surface(village,'asphalt',town=True)[1]
    test=[({'kind':'centre'},.12,line)]
    assert not pv.paint(test,row,{}) and pv.paint(test,row,{'lane_markings':'yes'})==test
    walks=[dict(pts=line),dict(pts=line,surface='asphalt')]
    pv.walks(old,walks)
    assert walks[0]['brick'] and 'brick' not in walks[1]
    ch,rows=tile('asphalt','','trunk',frame=desert)
    h.surfaces(desert,(0,0,256,256),rows,ch,[],[],[],flat,None)
    assert sum(c['m']=='bne_uz_sand' for c in ch)==2
    assert any(c['m']=='bne_rs_worn' for c in ch)
    assert pv.select(desert,line,sp,'22924387','standard','',.2,'')=='concrete'
    y,x,_=village.enu_to_geodetic(*np.meshgrid(np.arange(512.),np.arange(115.,141.)),0.)
    normal=rr.sampler('gravel','','unclassified',village)(y,x)
    assert normal.min()<-.02 and normal.max()>.01
    with patch.dict(os.environ,BNE_ROAD_RELIEF='off'):
        assert not rr.sampler('gravel','','unclassified',village)(y,x).any()
    main=[('main',sp,line,0.)]
    def plan(f,env=flat,rows=main,chunks=(),pads=(),fuel=()):
        return h.plan(f,box,rows,[],chunks,[],[],list(pads),[],[],env,fuel=fuel)
    jobs=plan(peak)
    assert {'pass','snow'}<={j.kind for j in jobs}
    assert not plan(other)
    assert not plan(desert)
    tube=dict(m='asphalt',tunnel=True,deck=True,fixed=True,n=line,w=8.,portal=[True,False])
    assert any(j.kind=='portal' for j in plan(peak,chunks=[tube]))
    parts={j.kind:j for j in jobs}
    for i in range(10):
        parts.update((j.kind,j) for j in plan(peak,lambda p:2100+slope(p),[(str(i),sp,line,0.)]))
    assert {'net','wall'}<=parts.keys(),parts.keys()
    with patch.object(h,'galleries',return_value=[line[:,:2]]):
        roof=[j for j in plan(peak) if j.kind=='gallery']
        assert roof
        solid=h.art.mesh(b,roof,np.zeros(2),solid=True)
        xyz=solid[0][solid[2]]
        assert np.all((xyz[:,:,1].min(1)>5)|(xyz[:,:,1].max(1)<-5)|(xyz[:,:,2].min(1)>3044))
        assert h.attach(None,roof,box)[2] is not None
    for k in ('bay','fuel','cafe'):
        with patch.object(h.kg,'sites',return_value=[(k,np.array([0.,-21.]),9)]),patch.object(pv,'alignment',return_value='22924387'):
            def pads(rings):return h.surfaces(desert,box,main,[],rings,[],[],flat,None)
            assert not pads([np.array([[-50.,-22.],[50.,-3.]])])
            pad=pads([])
            assert pad
            group=plan(desert,pads=pad)
            assert ('lorry' if k=='bay' else k) in [j.kind for j in group]
            if k=='fuel':assert not plan(desert,pads=pad,fuel=[dict(props=[dict(pos=[0.,-20.,1.])])])
            for j in group:assert abs(j.c[1])>sp.width/2+h.art.SIZE[j.kind][1]
            assert h.attach(None,group,box)[2] is not None
    wires=[(np.array([[-150.,0.,45.],[-35.,0.,38.],[35.,0.,38.],[150.,0.,45.]]),powerlines.WIRE_R)]
    props=[(powerlines.G_PYLON,0.,0.,0.,0.,0.,42.)]
    out=h.transmission(None,desert,box,props,wires)
    assert out and not props and len(wires)==2 and np.allclose(wires[0][0][[0,-1]],wires[1][0][[0,-1]])
    print('Uzbek highway, marking, settlement width, historic walk, relief, clearance and transmission checks passed')
if __name__=='__main__':check()
