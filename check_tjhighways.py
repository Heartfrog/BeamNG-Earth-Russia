"""Offline terrain export, route furniture, openings and cross-border tests for Tajikistan."""
from check_kghighways import b,verify,geodesy,np,sp,box,line,flat,roads,patch,slope
import tjhighways as tj, tjpavement as wear, check_roadrelief as rr
from check_pavement import tile,layers,rp
from tempfile import TemporaryDirectory
from pathlib import Path
import os
PASS=geodesy.EnuFrame(38.5610811,73.5977615)
TOLL=geodesy.EnuFrame(38.9207833,68.8092959)
CITY=geodesy.EnuFrame(38.573,68.779)
art=tj.art
def run(f=PASS,ground=flat,lines=None,**opts):
    if lines is None:lines=[('main',sp,line,0.)]
    return tj.plan(f,box,lines,[],opts.pop('chunks',[]),opts.pop('props',[]),[],[],opts.pop('rings',[]),[],ground,**opts)

def openings(jobs,width,alt):
    m=art.mesh(b,jobs,np.zeros(2),solid=True)
    xyz=m[0][m[2]]
    assert np.all((xyz[:,:,1].min(1)>width)|(xyz[:,:,1].max(1)<-width)|(xyz[:,:,2].min(1)>alt))

def structures():
    jobs=run()
    signs=[j for j in jobs if j.kind=='pass']
    assert len(signs)==2 and all(tj.data()['passes'][j.seed][1]==4655 and j.c[1]*j.u[1]>0 for j in signs)
    assert any(j.kind=='snow' for j in jobs)
    assert not run(geodesy.EnuFrame(41.85,75.7))
    assert not run(geodesy.EnuFrame(36.74,67.1))
    booths=[j for j in run(TOLL) if j.kind=='toll']
    assert len(booths)==1
    assert not any(j.kind=='toll' for j in run(TOLL,props=[['tollbooth',0.,0.,3038.]]))
    openings(booths,4.5,3044.)
    assert not any(j.kind=='toll' for j in run(TOLL,rings=[np.array([[-13.,-17.],[12.,17.]])]))
    assert not any(j.kind=='toll' for j in run(PASS))
    deck={'n':np.array([[-15.,0.,3036.],[15.,0.,3038.]]),'w':6.}
    rails=run(lines=[],decks=[deck])
    assert len(rails)==12 and all(j.kind=='span' for j in rails)
    openings(rails,3.,4000.)
    paths=np.array(tj.data()['galleries'][0])
    f=geodesy.EnuFrame(*paths[0])
    p=np.column_stack(f.geodetic_to_enu(*paths.T,0.)[:2])
    sheds=[j for j in run(f,lines=[('cover',sp,np.c_[p,np.zeros(len(p))],0.)]) if j.kind=='gallery']
    assert sheds
    openings([sheds[0]._replace(c=np.zeros(2),u=np.array([1.,0.]))],5,3044.)
    tube=dict(m='asphalt',tunnel=True,deck=True,fixed=True,n=line+[120.,0.,0.],w=8.,portal=[True,False])
    assert run(f,lines=[],chunks=[tube])[0].kind=='shed_portal'
    for y,x,k in tj.data()['tubes']:
        port=run(geodesy.EnuFrame(y,x),lines=[],chunks=[tube])[0]
        assert port.kind=='portal' and port.seed==k
    parts={j.kind:j for j in jobs+booths+rails+sheds+[port]}
    path=np.array([[-86.,0.,0.],[-31.,0.,0.],[-12.,19.,0.],[-6.,43.,0.]])
    for i in range(12):
        parts.update((j.kind,j) for j in run(ground=lambda p:3000+slope(p),lines=[(str(i),sp,line,0.)]))
        parts.update((j.kind,j) for j in run(ground=lambda p:1200.+.065*p[:,0],lines=[(str(i),sp,line,0.)]))
    parts.update((j.kind,j) for j in run(lines=[('turn',sp,path,0.)]))
    for kind in ('herd','lookout','memorial','bay'):
        with patch.object(tj,'sites',return_value=[(kind,np.array([0.,19.]),8)]):
            if kind=='bay':
                assert tj.surfaces(PASS,box,[('main',sp,line,0.)],[],[],[],[],flat,None)
            else:parts.update((j.kind,j) for j in run())
    assert not set(art.SIZE)-set(parts)-{'cafe','fuel'},set(art.SIZE)-set(parts)
    out=tj.attach(None,list(parts.values()),box)
    for m in (out[0][0],out[0][0][6]):
        verify(m)
        assert art.MAT in {m[4][i] for i in m[3]}
    verify(out[2],True)
    print('Tajik structures and collision openings passed',sorted(parts))

def surfaces(folder):
    def names(f,material,condition,cls):
        return [c['m'].split('_')[-1] for c in layers(tile(material,condition,cls,frame=f)[0])]
    assert names(CITY,'asphalt','','primary')[0]=='new'
    assert names(PASS,'asphalt','bad','trunk')[0].startswith('poor')
    assert names(PASS,'asphalt','excellent','trunk')[0]=='new'
    assert names(PASS,'concrete:plates','bad','residential')[0].startswith('broken')
    assert names(PASS,'gravel','','unclassified')[0]=='gravel'
    assert names(PASS,'dirt','','unclassified')[0]=='earth'
    assert rp.region(PASS,box).cc=='TJ'
    la,lo,_=PASS.enu_to_geodetic(*np.meshgrid(np.arange(512.),np.arange(115.,141.)),0.)
    normal=rr.sampler('gravel','','unclassified',PASS)(la,lo)
    assert normal.min()<-.02 and normal.max()>.01 and not normal[:7].any()
    for strength,factor in [('off',0.),('mild',.55)]:
        with patch.dict(os.environ,BNE_ROAD_RELIEF=strength):
            assert np.allclose(rr.sampler('gravel','','unclassified',PASS)(la,lo),normal*factor)
    for kind in ('bridge','tunnel'):
        with patch.object(roads,'level_ranges',return_value=[(0.,1.,kind)]):
            assert not rr.sampler('gravel','','unclassified',PASS)(la,lo).any()
    for step in (1.,2.):
        with patch.object(rr,'MOS',PASS),patch.object(rr.heightmap,'SQUARE',step):
            size=int(256/step)
            sampler=rr.sampler('gravel','','unclassified',PASS)
            a=rr.exported(folder,sampler,128,128,size)[0]
            big=rr.exported(folder,rr.sampler('gravel','','unclassified',PASS),256,256,2*size)[0]
            assert np.array_equal(a,big[:size,:size])
            assert np.ptp(a)>0.03 and np.ptp(a)<.13
            print('Exported gravel terrain',step,a.min(),a.max())
    way=rr.way
    a=way(PASS,'gravel','','unclassified',np.array([[-40.,128.,0.],[560.,128.,0.]]))
    cross=way(PASS,'asphalt','excellent','secondary',np.array([[104.,0.,0.],[104.,280.,0.]]),'cross')
    with patch('mapcells.cells_for_frame_box',return_value=[0,1]):
        grid=rr.rr._patch(PASS,[a,cross].__getitem__,0,0,1.)
        assert grid is not None and not grid[:,101:107].any()
    s=np.arange(120.)
    def sample(key,v,joins=()):return wear.profile(s,v,3.6,120.,1.,key,.5,joins)
    assert np.ptp(sample('gravel',0.))>.03
    assert sample('gravel',1.).mean()<sample('gravel',1.8).mean()
    assert np.max(abs(sample('gravel',1.,[0])-sample('gravel',1.)))>.017
    assert sample('repaired',2.9).min()<-.025
    # Exercise a complete washout away from either taper.
    assert np.ptp(wear.profile(s,.8,3.6,120.,1.,'repaired',.02,()))>.025
    paved=sp._replace(kind='paved')
    dirt=sp._replace(kind='gravel')
    straight=[('road',paved,line,0.),('track',dirt,line+[240.,0.,0.],0.)]
    assert list(wear.junctions(straight))==[('track',0)]
    assert not list(wear.junctions(straight+[('fork',dirt,line+[240.,0.,0.],0.)]))
    print('Tajik surface treatment, joins, exclusions, terrain seams and strength passed')

if __name__=='__main__':
    structures()
    with TemporaryDirectory() as td:surfaces(Path(td))
