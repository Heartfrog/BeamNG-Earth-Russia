"""Offline tile routing, silhouette and collision tests using synthetic outlines."""
from check_estates import b,verify,flat,np,geodesy,patch
import astana,mapgeom

def layers(frame,key):
    _,_,area,h,n=astana.SITES[key]
    w=np.sqrt(area*1.5)
    d=area/w
    r=np.array([[-w,-d],[w,-d],[w,d],[-w,d],[-w,-d]])*.5
    y,x,_=frame.enu_to_geodetic(*r.T,0.)
    a=np.column_stack((x,y))
    off=np.arange(2,dtype=np.int64)
    layer=mapgeom.Features('buildings',np.array([key]),np.array([mapgeom.POLYGON],np.uint8),
          off,off,off*len(a),a,attrs={'class':np.array(['commercial' if key=='flame_north' else 'yes']),
                                    'num_floors':np.array([n]),'height':np.array([h])})
    layer.localize(frame)
    return [layer]

def check_meshes(items,sky):
    near=b.build(items)
    meshes=[near,b.build(items,lite=True)]
    if sky:meshes.extend(b._sky_mesh(b._sky_simplify(items,copy=True)))
    for mesh in meshes:
        verify(mesh)
        assert astana.MAT in {mesh[4][i] for i in mesh[3]}
        uv=mesh[1][mesh[2][mesh[3]==mesh[4].index(astana.MAT)]]
        assert uv.min()>=0 and uv.max()<=1
        if sky:assert abs(mesh[0][:,2].max()-near[0][:,2].max())<.02
    coll=b.collision_mesh(items)
    verify(coll,True)
    return coll

def checks():
    for key,(y,x,area,h,n) in astana.SITES.items():
        frame=geodesy.EnuFrame(y,x)
        layer=layers(frame,key)
        items=b.tile_buildings(frame,-100,-140,156,116,layer,flat)
        assert len(items)==1 and items[0][0].kz_form==key,key
        s=items[0][0]
        coll=check_meshes(items,True)
        assert abs(s.height-h)<.01
        assert not b.tile_buildings(frame,156,-140,412,116,layer,flat)
        with patch.object(b.ps5,'MODE','off'):
            assert not any(s.kz_form for s,_,_ in b.tile_buildings(frame,-100,-140,156,116,layer,flat))
    for cls,n,w,d,forms in [('office',26,39,26,astana.TOWERS),('government',6,80,30,astana.CIVIC),('mall',4,99,55,astana.MALL)]:
        seen=set()
        ring=np.array([[0.,0.],[w,0.],[w,d],[0.,d]])
        for k in range(150):
            at={'class':cls,'num_floors':n,'height':3.8*n,'roof_shape':'flat','seed_id':str(k)}
            s=b.plan(ring,at,lat=51.13,lon=71.43)
            assert s.kz_form in forms,(cls,s.kz_form)
            if s.kz_form not in seen:
                check_meshes([(s,0.,0.)],cls=='office')
                seen.add(s.kz_form)
            if seen==set(forms):break
        assert seen==set(forms)
        assert not b.plan(ring,at,lat=43.24,lon=76.92).kz_form
        assert not b.plan(ring,dict(at,**{'class':'school'}),lat=51.13,lon=71.43).kz_form
    from check_geroads import box,sp,line,zero,art
    urban=sp._replace(urban=True,oneway=True,dir=1)
    lines=[('a',urban,line,0.),('b',urban._replace(dir=-1),line+[0,24,0],0.)]
    def median(y=51.13,roads=lines,rings=(),ground=zero):
        return astana.boulevards(geodesy.EnuFrame(y,71.43),box,roads,rings,[],[],[],[],None,ground)
    jobs=median()
    assert jobs and all(j.kind=='kz_median' and 3.25<j.height<=6 for j in jobs)
    assert not median(50.) and not median(roads=lines[:1])
    assert not median(ground=lambda p:p[:,0])
    assert not median(rings=[np.array([[-25,-30],[270,-30],[270,30],[-25,30]])])
    for lite in (True,False):
        m=art.mesh(b,jobs,np.zeros(2),lite=lite)
        verify(m)
        assert m[0][:,2].max()>9 and m[0][:,2].min()<0
    print('Three mapped landmarks, six towers, four public and retail styles, median clearances and LODs passed')

if __name__=='__main__':checks()
