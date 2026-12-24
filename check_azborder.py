"""Azerbaijani checkpoint planner and two-sided sign regression tests."""
from check_estates import b,verify,np,ruborder as rb
from make_az_border import NAME,BOARDS
from PIL import Image
import json
from pathlib import Path

from check_amborder import plan

def checks():
    sites=rb.SITES[rb.AZ_START:rb.KZ_START]
    assert len(sites)==len({s[3] for s in sites})==13
    assert tuple(BOARDS)==rb.AZ_ROWS and {s[2] for s in sites}==set(BOARDS)
    assert 'Ə' in BOARDS['AM'][0]
    assert NAME in json.loads(Path('server/ps_assets/materials.json').read_bytes())
    with Image.open('textures/'+NAME+'.color.png') as atlas:
        for i in range(2,12):
            x,y=i%2*1024,i//2*256
            for offset in (25,140):
                assert np.asarray(atlas.crop((x+50,y+offset,x+974,y+offset+85))).std()>45
    for y,x,cc,name in sites:
        assert not plan(y,x,'track') and not plan(y,x,width=4.) and not plan(y,x,slope=True)
        jobs=plan(y,x)
        assert len(jobs)==1 and jobs[0][2]=='AZ-'+cc,name
        for lite in (False,True):
            m=rb.mesh(jobs,b.Mesh,b.MATERIALS,lite=lite)
            verify(m)
            assert m[4]==[NAME]
            kit=rb.Kit(lite)
            kit.wall(np.zeros(2),np.array([1.,0.]))
            rb.draw(kit,*jobs[0][2:],lite=lite)
            row=2+2*rb.AZ_ROWS.index(cc)
            for tile in (row,row+1):
                assert {np.sign(np.mean(np.array(p)[:,1])) for p,t,_ in kit.faces if t==tile}=={-1,1}
            if not lite:
                assert {t for _,t,_ in kit.faces if t in (26,27)}==({27} if cc=='AM' else {26})
        col=rb.mesh(jobs,b.Mesh,b.MATERIALS,collision=True)
        verify(col,True)
        assert np.min(abs(col[0][:,1]-jobs[0][0][1]))>4
    job=plan(*sites[1][:2])[0]
    peer=(job[0]+[0,100],job[1],'AZ',*job[3:])
    for lite in (False,True):
        mixed=rb.mesh([peer,job],b.Mesh,b.MATERIALS,lite=lite)
        verify(mixed)
        assert {mixed[4][i] for i in mixed[3]}=={NAME,'bne_border'}
    assert not plan(40.4,49.85)
    print('Thirteen Azerbaijani sites, both approaches, collision, closed signs and mixed tile passed')

if __name__=='__main__':checks()
