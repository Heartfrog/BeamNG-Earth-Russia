"""Heritage rendering, cross-tile ownership and country boundaries."""
from check_uzbekistan import b,geodesy,flat,verify,np,Path,json
import tmheritage as tmh
from collections import Counter
rows=[r for cells in tmh.grid().values() for r in cells]

def scene(y,x,size=128):
    return b.tile_buildings(geodesy.EnuFrame(y,x),-size,-size,size,size,[],flat)

def site(row):
    return next(it for it in scene(*row[1:3],8) if it[0].tm_culture[:2]==(row[0],row[-1]))

def check():
    stats=Counter(r[0] for r in rows)
    print(stats)
    assert stats['mosque']>150 and stats['rampart']>200
    assert not scene(39.654808,65.8)
    for kind in stats:
        r=next(r for r in rows if r[0]==kind)
        it=site(r)
        items=[it]
        near=b.build(items)
        for m in (near,b.build(items,True),*b._sky_mesh(b._sky_simplify(items,copy=True))):
            verify(m)
            assert tmh.art.MAT in {m[4][j] for j in m[3]},kind
            assert abs(near[0][:,2].max()-m[0][:,2].max())<.03,kind
            assert len(m[0])<56000 and m[1].min()>=0 and m[1].max()<=1
        verify(b.collision_mesh(items),True)
        print(kind,len(near[0]),near[0][:,2].max())
        if kind=='kutlug':assert abs(near[0][:,2].max()-60)<.1
    for cls in ['mosque','minaret','mausoleum','caravanserai','cultural_center','church','house']:
        r=np.array([[0.,0.],[28.,0.],[28.,22.],[0.,22.]])
        def place(y,x,**kw):return b.plan(r,{'class':cls,'seed_id':'classic',**kw},lat=y,lon=x)
        s=place(37.61,61.83)
        assert not place(39.65,66.97).tm_culture
        assert not place(37.61,61.83,religion='christian').tm_culture
        if cls not in ('house','church'):
            assert s.tm_culture,cls
            verify(b.build([(s,0.,0.)]))
        else:assert not s.tm_culture
    row=next(r for r in rows if r[0]=='sanjar')
    frame=geodesy.EnuFrame(*row[1:3])
    s=place(*row[1:3])
    for left in [-128,0]:
        s.ring=r+[-14-left,53]
        group=tmh.sites([(s,0.,0.)],frame,(left,-64,left+128,64),None,flat,b.plan)
        assert len(group)==(left==0) and all(it[0].tm_culture[0]=='sanjar' for it in group)
    assert next(r for r in rows if r[-1]==301782690)[0]=='rooms'
    for row in rows:
        if row[0] not in ('enclosure','rampart'):
            it=site(row)
            verify(b.build([it]))
            verify(b.collision_mesh([it]),True)
    print('Turkmen heritage checks passed')
if __name__=='__main__':check()
