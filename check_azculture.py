"""Azerbaijani mapped religious buildings, courtyard openings, country scope."""
from check_estates import b,np,verify,flat,patch,geodesy
import azculture as az

def sample(cls,w,d,i=0,y=40.4,x=49.85,**kw):
    r=np.array([[40.,40.],[40+w,40.],[40+w,40+d],[40.,40+d]])
    return b.plan(r,{'class':cls,'num_floors':2,'height':7.,'roof_shape':'flat','seed_id':str(i),**kw},lat=y,lon=x)

def meshes(s):
    items=[(s,0.,.05)]
    near=b.build(items)
    for m in [near,b.build(items,lite=True),b._sky_mesh(b._sky_simplify(items,copy=True))[0]]:
        verify(m)
        assert {m[4][i] for i in m[3]}=={az.MAT}
        assert m[1].min()>=0 and m[1].max()<=1
        assert m[0][:,2].max()<75
    coll=b.collision_mesh(items)
    verify(coll,True)
    return coll

def checks():
    seen=set()
    for cls,w,d in [('mosque',10,7),('mosque',22,18),('mosque',45,34),
                    ('mausoleum',11,10),('minaret',4,4),('caravanserai',36,24)]:
        for i in range(85):
            s=sample(cls,w,d,i)
            assert s.az_culture and not (s.az_zone or s.az_form)
            if s.az_culture in seen:continue
            meshes(s)
            seen.add(s.az_culture)
    assert set(az.MOSQUES+('octagon','pyramid','cupola','inn','minaret'))==seen,seen
    assert len({az.palette(i,'stone')[3] for i in range(300)})==8
    for key,w,d in [('momine',17,16),('sheki',67,51),('abbas',26,25),('teze',28,28),
                    ('shamakhi',47,34),('heydar',72,40),('heydar_dome',25,25)]:
        y,x=next(row[:2] for row in az.sites()[0] if row[2]==key)
        dy=d/222200;dx=w/170000
        tag=az.match(y+np.array([-dy,-dy,dy,dy]),x+np.array([-dx,dx,dx,-dx]))
        assert tag==key,(key,tag)
        s=sample('yes',w,d,y=y,x=x,_az_site=tag)
        assert s.az_culture==key
        meshes(s)
    for cls in ('school','house','hospital','synagogue','church','office','apartments','garage'):
        assert not sample(cls,12,10,_az_site='mosque').az_culture
    for kw in ({'religion':'christian'},{'ruins':'yes'},{'_parts_drawn':True},{'y':40.18,'x':44.51},{'y':41.72,'x':44.79}):
        assert not sample('mosque',16,13,**kw).az_culture
    assert not sample('religious',16,13).az_culture
    assert sample('religious',16,13,religion='muslim').az_culture
    with patch.object(b.ps5,'MODE','off'):
        assert not sample('mosque',12,10).az_culture
    frame=geodesy.EnuFrame(40.4,49.85)
    for axis in (0,1):
        s=sample('caravanserai',36,24)
        line=np.array([[0.,30.],[180.,30.]])
        if axis:line=line[:,::-1].copy()
        b.doors([(s,0.,0.)],[(line,3.,'residential',True)],0,0,[],ps_frame=frame,ps_box=(0,0,256,256))
        assert s.front is not None
        c=meshes(s)
        tri=c[0][c[2]]
        # Approach the centre from the selected street through a four metre corridor.
        mid=(58,52)
        bad=(tri[:,:,2].min(1)<4)&(tri[:,:,axis].min(1)<mid[axis]+2)&(tri[:,:,axis].max(1)>mid[axis]-2)&(tri[:,:,1-axis].min(1)<mid[1-axis])
        assert not bad.any(),(axis,s.front)
    print('Azerbaijani mosque styles, mapped sites, exclusion rules and gate collision passed')
if __name__=='__main__':checks()
