"""Offline tile routing, silhouette and collision tests using synthetic outlines."""
from check_estates import b,verify,flat,np,geodesy,patch
import baku,mapgeom

def layers(frame,key):
    _,_,area,h,n=baku.SITES[key]
    w=176 if key=='crescent' else np.sqrt(area*1.5)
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
        assert baku.MAT in {mesh[4][i] for i in mesh[3]}
        uv=mesh[1][mesh[2][mesh[3]==mesh[4].index(baku.MAT)]]
        assert uv.min()>=0 and uv.max()<=1
        if sky:assert abs(mesh[0][:,2].max()-near[0][:,2].max())<.02
    coll=b.collision_mesh(items)
    verify(coll,True)
    return coll

def sample(i,y,x,n,cls,**kw):
    w=31 if n>10 else 15
    ring=np.array([[0.,0.],[w,0.],[w,14.],[0.,14.]])
    return b.plan(ring,{'class':cls,'num_floors':n,'height':3.4*n,'roof_shape':'flat','seed_id':str(i),**kw},lat=y,lon=x)

def checks():
    for key,(y,x,area,h,n) in baku.SITES.items():
        frame=geodesy.EnuFrame(y,x)
        layer=layers(frame,key)
        items=b.tile_buildings(frame,-100,-140,156,116,layer,flat)
        assert len(items)==1 and items[0][0].az_form==key,key
        s=items[0][0]
        coll=check_meshes(items,True)
        if key.startswith('flame'):
            p=coll[0]
            assert np.ptp(p[p[:,2]>h-1,0])<.1*np.ptp(p[:,0])
        if key=='crescent':
            # No wall triangles cutting through the central opening.
            tri=coll[0][coll[2]]
            assert not np.any((tri[:,:,2].min(1)<10)&(tri[:,:,0].min(1)<135)&(tri[:,:,0].max(1)>65))
        with patch.object(b.ps5,'MODE','off'):
            assert not b.tile_buildings(frame,-100,-140,156,116,layer,flat)[0][0].az_form
    for y,n,cls,pool in [(40.3669,2,'house',baku.OLD),(40.374,4,'apartments',baku.CENTRE),(40.38,18,'office',baku.MODERN)]:
        seen=set()
        for i in range(80):
            s=sample(i,y,49.834,n,cls)
            if not s.az_form or s.az_form in seen:continue
            assert s.az_form in pool
            seen.add(s.az_form)
            s.front=0
            check_meshes([(s,0.,0.)],n>10)
            if seen==set(pool):break
        assert seen==set(pool),seen
    for y,x in [(40.68,46.36),(40.18,44.51),(41.72,44.79),(40.59,49.67)]:
        assert not sample(0,y,x,18,'office').az_form
    for extra in ({'_parts_drawn':True},{'_year':2019},{'subtype':'industrial'}):
        assert not sample(0,40.3669,49.834,2,'house',**extra).az_form
    assert not sample(1,40.3669,49.834,2,'mosque').az_form
    print('Baku landmarks, neighborhoods, full and distant meshes and collisions passed')

if __name__=='__main__':checks()
