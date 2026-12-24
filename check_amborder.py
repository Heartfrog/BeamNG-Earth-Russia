"""Armenian checkpoint planner and two-sided sign regression tests."""
from check_estates import b,verify,flat,SimpleNamespace,np,geodesy,patch,roads,signroads,ruborder as rb
from make_am_border import NAME,BOARDS,persian
from PIL import Image
import json
from pathlib import Path

def plan(y,x,cls='trunk',width=8.,slope=False):
    frame=geodesy.EnuFrame(y,x)
    pav=[('main',roads.Spec(width,'paved',False,cls,False),np.array([[-190.,0.,0.],[190.,0.,0.]]),width)]
    with patch.object(signroads,'Context',return_value=SimpleNamespace(pavements=lambda *a,**kw:pav)):
        return rb.plan(object(),frame,(-128,-128,128,128),(lambda a,b:b*40000) if slope else flat,
                       (None,None),([],[],[],[],[]))

def checks():
    sites=rb.SITES[rb.AM_START:rb.AZ_START]
    assert len(sites)==len({s[3] for s in sites})==7
    assert tuple(BOARDS)==rb.AM_ROWS and {s[2] for s in sites}==set(BOARDS)
    assert persian('کنترل مرزی')=='ﯼﺯﺮﻣ ﻝﺮﺘﻨﮐ'
    assert NAME in json.loads(Path('server/ps_assets/materials.json').read_bytes())
    with Image.open('textures/'+NAME+'.color.png') as atlas:
        for i in range(2,10):
            x,y=i%2*1024,i//2*256
            for offset in (25,140):
                assert np.asarray(atlas.crop((x+50,y+offset,x+974,y+offset+85))).std()>45
    for y,x,cc,name in sites:
        assert not plan(y,x,'track') and not plan(y,x,width=4.) and not plan(y,x,slope=True)
        jobs=plan(y,x)
        assert len(jobs)==1 and jobs[0][2]=='AM-'+cc,name
        for lite in (False,True):
            m=rb.mesh(jobs,b.Mesh,b.MATERIALS,lite=lite)
            verify(m)
            assert m[4]==[NAME]
            kit=rb.Kit(lite)
            kit.wall(np.zeros(2),np.array([1.,0.]))
            rb.draw(kit,*jobs[0][2:],lite=lite)
            row=2+2*rb.AM_ROWS.index(cc)
            for tile in (row,row+1):
                assert {np.sign(np.mean(np.array(p)[:,1])) for p,t,_ in kit.faces if t==tile}=={-1,1}
            if not lite:
                assert {t for _,t,_ in kit.faces if t in (26,27)}==({27} if cc in ('TR','AZ') else {26})
        col=rb.mesh(jobs,b.Mesh,b.MATERIALS,collision=True)
        verify(col,True)
        assert np.min(abs(col[0][:,1]-jobs[0][0][1]))>4
    job=plan(*sites[1][:2])[0]
    peer=(job[0]+[0,100],job[1],'GE-AM',*job[3:])
    for lite in (False,True):
        mixed=rb.mesh([peer,job],b.Mesh,b.MATERIALS,lite=lite)
        verify(mixed)
        assert {mixed[4][i] for i in mixed[3]}=={NAME,'bne_ge_border'}
    assert not plan(40.18,44.51)
    print('Seven Armenian sites, both approaches, collision, closed signs and mixed tile passed')

if __name__=='__main__':checks()
