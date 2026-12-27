"""Check Kazakhstan checkpoint sites, atlas UVs, direction, lane clearance and tile ownership."""
from pathlib import Path
import json
from PIL import Image
from check_estates import b,verify,flat,SimpleNamespace,np,geodesy,patch,roads,signroads,ruborder as rb
from check_amborder import plan
from make_kz_border import NAME,BOARDS

def fixture(y,x,pav,scenery=None,box=(-128.,-128.,128.,128.),tile=False):
    frame=geodesy.EnuFrame(y,x)
    context=SimpleNamespace(pavements=lambda *a,**kw:pav)
    with patch.object(signroads,'Context',return_value=context):
        args=dict(scenery=scenery or ([],[],[],[],[]),sign_inputs=(None,None))
        if tile:
            with patch.object(roads,'tile_bbox',return_value=box):
                return b.road_tile(frame,0,0,object(),flat,None,None,[],entries=[],radii=[],**args)[0]
        return rb.plan(object(),frame,box,flat,**args)

def road(y,oneway=False):
    width=6. if oneway else 8.
    line=np.array([[-195.,y,0.],[195.,y,0.]])
    if y>0:line=line[::-1].copy()
    return str(y),roads.Spec(width,'paved',False,'trunk',oneway,dir=int(oneway)),line,width

def checks():
    rows=json.loads(Path('server/data/kz_crossings.json').read_bytes())
    sites=rb.SITES[rb.KZ_START:rb.KG_START]
    assert sites==[s[:4] for s in rows] and len(sites)==len(set(s[4] for s in rows))==58
    assert tuple(BOARDS)==rb.KZ_ROWS and set(BOARDS)=={s[2] for s in sites}
    assert len(set(s[3] for s in sites))==len(sites)
    assert NAME in json.loads(Path('server/ps_assets/materials.json').read_bytes())
    assert '哈萨克斯坦' in BOARDS['CN'][1] and 'Ө' in BOARDS['KG'][2]
    with Image.open('textures/'+NAME+'.color.png') as im:
        assert im.size==(2048,4096)
        for i in range(2,12):
            x,y=i%2*1024,i//2*256
            for offset in (32,145):
                pix=np.asarray(im.crop((x+48,y+offset,x+976,y+offset+80)))
                assert pix.std()>47 and (pix[:,:,0]>210).sum()>2500
    samples={}
    for lat,lon,cc,name in sites:
        assert rb.streetkit.russian.borders().at(lat,lon)=='KZ'
        # A nearby Kyrgyz post may share the tile with the Kazakh station.
        jobs=[j for j in plan(lat,lon) if j[2].startswith('KZ-')]
        assert len(jobs)==1 and jobs[0][2]=='KZ-'+cc,name
        samples.setdefault(cc,jobs[0])
    for cc,job in samples.items():
        for lite in (False,True):
            mesh=rb.mesh([job],b.Mesh,b.MATERIALS,lite=lite)
            assert mesh[4]==[NAME]
            verify(mesh)
            kit=rb.Kit(lite)
            kit.wall(np.zeros(2),np.array([1.,0.]))
            rb.draw(kit,*job[2:],lite=lite)
            tile=2+2*rb.KZ_ROWS.index(cc)
            for t in (tile,tile+1):
                panels=[np.asarray(p) for p,i,_ in kit.faces if i==t]
                assert {np.sign(p[0,1]) for p in panels}=={-1,1}
                assert all((p[1,0]-p[0,0])*p[0,1]<0 for p in panels)
            assert {i for p,i,_ in kit.faces}.issubset({0,12,tile,tile+1,26})
        col=rb.mesh([job],b.Mesh,b.MATERIALS,collision=True)
        verify(col,True)
        assert np.min(abs(col[0][:,1]-job[0][1]))>job[3]/2
    y,x=next(r[:2] for r in sites if r[3]=='Нұр Жолы')
    lanes=[road(-9.,True),road(9.,True)]
    jobs=fixture(y,x,lanes)
    assert len(jobs)==2 and all(not j[-1] and j[2]=='KZ-CN' for j in jobs)
    assert jobs[0][1]@jobs[1][1]<-.99
    guards=list(rb.guards(jobs,np.array([-128.,-128.])))
    assert len(guards)==2 and all(g[4]<-12 or g[1]>12 for g in guards)
    assert sum(len(fixture(y,x,lanes,box=(-128.,a,128.,d))) for a,d in [(-128.,0.),(0.,128.)])==2
    parts,boxes,col=fixture(y,x,lanes,tile=True)
    assert len(boxes)==2 and parts[0][4]==[NAME]
    verify(parts[0]);verify(parts[0][6]);verify(col,True)
    assert not fixture(y,x,lanes,([],[],[],[],[dict(n=[[-80.,0.],[80.,0.]],w=22.)]))
    assert not plan(y,x,'track') and not plan(y,x,width=4.) and not plan(y,x,slope=True)
    assert not plan(51.128,71.43)
    # A Russian-side post for Kazakhstan uses the previous Russian atlas.
    peer=(jobs[0][0]+[0.,110.],jobs[0][1],'KZ',*jobs[0][3:])
    mixed=rb.mesh([jobs[0],peer],b.Mesh,b.MATERIALS)
    assert {mixed[4][m] for m in mixed[3]}=={NAME,'bne_border'}
    verify(mixed)
    print('KZ 58 mapped anchors, five language pairs, mesh exports and separated approaches passed')

if __name__=='__main__':checks()
