"""Moldova checkpoint language, road access, clearance and location regressions."""
from collections import Counter
from check_kzborder import b,fixture,road,verify,np,rb,plan,Image,json,Path
from make_md_border import NAME,BOARDS,PAIRS,CONTROL

def checks():
    rows=json.loads(Path('server/data/md_crossings.json').read_bytes())
    sites=rb.PAIRED_HOSTS['MD']
    assert sites==[r[:4] for r in rows] and len(set(r[4] for r in rows))==len(sites)
    assert Counter(r[2] for r in sites)==dict(RO=7,UA=17)
    assert tuple(BOARDS)==rb.MD_ROWS and PAIRS['Leușeni']=='Albița'
    assert CONTROL=='CONTROL DE FRONTIERĂ'
    assert BOARDS['UA']==('UCRAINA','МОЛДОВА   •   УКРАЇНА','ПРИКОРДОННИЙ КОНТРОЛЬ')
    material=json.loads(Path('server/ps_assets/materials.json').read_bytes())[NAME]
    assert material['mapTo']==NAME and NAME in material['Stages'][0]['baseColorMap']
    with Image.open('textures/'+NAME+'.color.png') as atlas:
        assert atlas.size==(2048,4096)
        for t in [*range(2,18),19]:
            x,y=t%2*1024,t//2*256
            for offset in (32,145):
                pixels=np.asarray(atlas.crop((x+48,y+offset,x+976,y+offset+80)))
                assert pixels.std()>46 and (pixels[:,:,0]>210).sum()>2300
    samples={}
    for lat,lon,cc,name in sites:
        assert rb.streetkit.russian.borders().at(lat,lon)=='MD'
        jobs=plan(lat,lon)
        own=[j for j in jobs if j[2].startswith('MD-')]
        assert len(own)==1 and own[0][2]==('MD-RO:'+name if cc=='RO' else 'MD-UA'),name
        for other in jobs:
            if other[2]=='UA-MD':assert np.linalg.norm(own[0][0]-other[0])>=40
        samples.setdefault(name if cc=='RO' else 'UA',own[0])
    for key,job in samples.items():
        tile=2+2*rb.MD_ROWS.index(key)
        for lite in (True,False):
            mesh=rb.mesh([job],b.Mesh,b.MATERIALS,lite=lite)
            verify(mesh)
            assert mesh[4]==[NAME]
            kit=rb.Kit(lite)
            kit.wall(np.zeros(2),np.array([1.,0.]))
            rb.draw(kit,*job[2:],lite=lite)
            for t in (tile,tile+1,18,19 if key=='UA' else tile+1):
                panels=[np.array(p) for p,i,_ in kit.faces if i==t]
                assert {np.sign(p[0,1]) for p in panels}=={-1,1}
                assert all((p[1,0]-p[0,0])*p[0,1]<0 for p in panels)
            assert {i for p,i,_ in kit.faces}<={0,tile,tile+1,18,19,26}
        col=rb.mesh([job],b.Mesh,b.MATERIALS,collision=True)
        verify(col,True)
        assert np.min(abs(col[0][:,1]-job[0][1]))>job[3]/2
    y,x=next(r[:2] for r in sites if r[3]=='Palanca')
    lanes=[road(-9.,True),road(9.,True)]
    jobs=fixture(y,x,lanes)
    assert len(jobs)==2 and all(not j[-1] and j[2]=='MD-UA' for j in jobs)
    assert jobs[0][1]@jobs[1][1]<-.99
    assert sum(len(fixture(y,x,lanes,box=(-128.,a,128.,d))) for a,d in [(-128.,0.),(0.,128.)])==2
    parts,boxes,col=fixture(y,x,lanes,tile=True)
    assert len(boxes)==2 and parts[0][4]==[NAME]
    verify(parts[0]);verify(parts[0][6]);verify(col,True)
    assert not fixture(y,x,lanes,([],[],[],[],[dict(n=[[-80.,0.],[80.,0.]],w=22.)]))
    assert not plan(y,x,'track') and not plan(y,x,width=4.) and not plan(y,x,slope=True)
    assert not plan(47.02,28.82) and not plan(46.85753,29.44)
    a=np.array([1.,0.])
    first=(np.zeros(2),a,6.,False,True)
    assert not rb.roof_clear(first,np.array([0.,6.2]),-a,6.)
    assert rb.roof_clear(first,np.array([12.,6.2]),-a,6.)
    lat,lon=next(s[:2] for s in rb.PAIRED_HOSTS['UA'] if s[3]==9743746518)
    peer=next(j for j in plan(lat,lon) if j[2]=='UA-MD')
    for lite in (True,False):
        mixed=rb.mesh([peer,samples['UA']],b.Mesh,b.MATERIALS,lite=lite)
        verify(mixed)
        assert {mixed[4][m] for m in mixed[3]}=={NAME,'bne_ua_border'}
    print('MD 24 crossing sites, Romanian names, Ukrainian text, approach directions, collision and mixed tiles passed')
if __name__=='__main__':checks()
