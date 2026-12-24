"""Exercise the real country mask and road planner at all Georgian checkpoint anchors."""
from check_estates import b,verify,flat,SimpleNamespace,np,geodesy,patch,roads,signroads,ruborder
from make_ge_border import BOARDS,NAME

assert tuple(BOARDS)==ruborder.GE_ROWS
sites=ruborder.SITES[ruborder.GE_START:ruborder.AM_START]
assert len(set(row[3] for row in sites))==len(sites)==10
assert {r[2] for r in sites}==set(BOARDS)
for lat,lon,cc,node in sites:
    frame=geodesy.EnuFrame(lat,lon)
    def plan(cls):
        pav=[('main',roads.Spec(8.,'paved',False,cls,False),np.array([[-190.,0.,0.],[190.,0.,0.]]),8.)]
        with patch.object(signroads,'Context',return_value=SimpleNamespace(pavements=lambda *a,**kw:pav)):
            return ruborder.plan(object(),frame,(-128,-128,128,128),flat,(None,None),([],[],[],[],[]))
    assert not plan('track')
    jobs=plan('trunk')
    assert len(jobs)==1 and jobs[0][2]=='GE-'+cc,node
    for lite in (False,True):
        m=ruborder.mesh(jobs,b.Mesh,b.MATERIALS,lite=lite)
        assert NAME in m[4]
        verify(m)
        kit=ruborder.Kit(lite)
        kit.wall(np.zeros(2),np.array([1.,0.]))
        ruborder.draw(kit,*jobs[0][2:],lite=lite)
        row=2+2*ruborder.GE_ROWS.index(cc)
        for tile in (row,row+1):
            assert {int(np.sign(np.mean(np.array(p)[:,1]))) for p,t,_ in kit.faces if t==tile}=={-1,1}
    col=ruborder.mesh(jobs,b.Mesh,b.MATERIALS,collision=True)
    verify(col,True)
    assert np.min(abs(col[0][:,1]-jobs[0][0][1]))>4.
print('Georgian border placement, bilingual faces and lane clearance passed')
