"""Turkmen station language pairs, host borders, road ownership, mesh and collision tests."""
from collections import Counter
from check_kzborder import b,fixture,road,verify,np,geodesy,rb,plan,Image,json,Path
from make_tm_border import NAME,HOME,CONTROL,BOARDS


def checks():
    sites=rb.PAIRED_HOSTS['TM']
    rows=json.loads(Path('server/data/tm_crossings.json').read_bytes())
    assert sites==[r[:4] for r in rows] and len(set(r[4] for r in rows))==len(sites)
    assert Counter(r[2] for r in sites)==dict(KZ=1,UZ=6,AF=2,IR=4)
    assert tuple(BOARDS)==rb.TM_ROWS
    assert HOME=='TÜRKMENISTAN' and CONTROL=='SERHET GÖZEGÇILIGI'
    for cc,label in zip(rb.TM_ROWS,('ҚАЗАҚСТАН','OʻZBEKISTON','افغانستان','ایران')):
        assert label in BOARDS[cc][1]
    material=json.loads(Path('server/ps_assets/materials.json').read_bytes())[NAME]
    assert material['mapTo']==NAME and NAME in material['Stages'][0]['baseColorMap']
    with Image.open('textures/'+NAME+'.color.png') as im:
        assert im.size==(2048,4096)
        for t in range(2,10):
            x,y=t%2*1024,t//2*256
            for offset in (32,145):
                pix=np.asarray(im.crop((x+48,y+offset,x+976,y+offset+80)))
                assert pix.std()>47 and (pix[:,:,0]>210).sum()>2500
    samples={}
    for y,x,cc,name in sites:
        assert rb.streetkit.russian.borders().at(y,x)=='TM'
        jobs=plan(y,x)
        own=[j for j in jobs if j[2].startswith('TM-')]
        assert len(own)==1 and own[0][2]=='TM-'+cc,name
        for other in jobs:
            if other[2].endswith('-TM'):
                assert np.linalg.norm(own[0][0]-other[0])>=40
        samples.setdefault(cc,own[0])
    for cc,job in samples.items():
        for lite in (False,True):
            mesh=rb.mesh([job],b.Mesh,b.MATERIALS,lite=lite)
            verify(mesh)
            assert mesh[4]==[NAME]
            kit=rb.Kit(lite)
            kit.wall(np.zeros(2),np.array([1.,0.]))
            rb.draw(kit,*job[2:],lite=lite)
            tile=2+2*rb.TM_ROWS.index(cc)
            for t in (tile,tile+1,12):
                panels=[np.array(p) for p,i,_ in kit.faces if i==t]
                assert {np.sign(p[0,1]) for p in panels}=={-1,1}
                assert all((p[1,0]-p[0,0])*p[0,1]<0 for p in panels)
            assert {i for p,i,_ in kit.faces}.issubset({0,12,tile,tile+1,26})
        col=rb.mesh([job],b.Mesh,b.MATERIALS,collision=True)
        verify(col,True)
        assert np.min(abs(col[0][:,1]-job[0][1]))>job[3]/2
    def at(name):return next(s[:2] for s in sites if s[3]==name)
    y,x=at('Serhetabat')
    lanes=[road(-9.,True),road(9.,True)]
    jobs=fixture(y,x,lanes)
    assert len(jobs)==2 and all(not j[-1] and j[2]=='TM-AF' for j in jobs)
    assert jobs[0][1]@jobs[1][1]<-.99
    assert sum(len(fixture(y,x,lanes,box=(-128.,a,128.,d))) for a,d in [(-128.,0.),(0.,128.)])==2
    parts,boxes,col=fixture(y,x,lanes,tile=True)
    assert len(boxes)==2 and parts[0][4]==[NAME]
    verify(parts[0]);verify(parts[0][6]);verify(col,True)
    assert not fixture(y,x,lanes,([],[],[],[],[dict(n=[[-80.,0.],[80.,0.]],w=22.)]))
    assert not plan(y,x,'track') and not plan(y,x,width=4.) and not plan(y,x,slope=True)
    assert not plan(37.95,58.38)
    from make_am_border import persian
    assert persian(BOARDS['AF'][1])=='ﻥﺎﺘﺴﻧﺎﻐﻓﺍ   •   ﻥﺎﺘﺴﻨﻤﮐﺮﺗ'
    assert persian(BOARDS['AF'][2])=='ﯼﺪﺣﺮﺳ ﻝﻭﺮﺘﻨﮐ'
    assert persian(BOARDS['IR'][2])=='ﯼﺯﺮﻣ ﻝﺮﺘﻨﮐ'
    for cc in ('KZ','UZ'):
        a,bx=next(r[:2] for r in rb.PAIRED_HOSTS[cc] if r[2]=='TM')
        peer=next(j for j in plan(a,bx) if j[2]==cc+'-TM')
        for lite in (False,True):
            mix=rb.mesh([peer,samples[cc]],b.Mesh,b.MATERIALS,lite=lite)
            verify(mix)
            assert {mix[4][m] for m in mix[3]}=={NAME,'bne_'+cc.lower()+'_border'}
    print('TM 13 sites, four bilingual pairs, adjacent host materials, lane clearances and collision passed')

if __name__=='__main__':checks()
