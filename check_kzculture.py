"""Test cultural placement, host boundaries, both LODs, collisions and clearance."""
from check_estates import b,verify,np,geodesy,flat,patch,roads
import mapgeom,kzculture as kz

def check(items):
    for m in (b.build(items),b.build(items,lite=True),*b._sky_mesh(b._sky_simplify(items,copy=True))):
        verify(m)
        assert kz.MAT in {m[4][j] for j in m[3]}
    verify(b.collision_mesh(items),True)

def plan(cls='yes',w=20,d=14,y=49.8,x=73.1,**kw):
    ring=np.array([[0.,0.],[w,0.],[w,d],[0.,d]])
    return b.plan(ring,dict({'class':cls},**kw),lat=y,lon=x)

def checks():
    for key,(y,x,area,height) in kz.LANDMARKS.items():
        f=geodesy.EnuFrame(y,x)
        w=np.sqrt(area*1.4)*.5;d=area/(4*w)
        r=np.array([[-w,-d],[w,-d],[w,d],[-w,d],[-w,-d]])
        lat,lon,_=f.enu_to_geodetic(*r.T,0.)
        assert kz.match(lat,lon)==key
        off=np.arange(2,dtype=np.int64)
        layer=mapgeom.Features('buildings',np.array([key]),np.array([mapgeom.POLYGON],np.uint8),
              off,off,off*5,np.column_stack((lon,lat)),attrs={'class':np.array(['yes']),
              'num_floors':np.array([2]),'height':np.array([8.])})
        layer.localize(f)
        items=b.tile_buildings(f,-100,-140,156,116,[layer,layer],flat)
        assert len(items)==1 and items[0][0].kz_culture==key,key
        check(items)
        assert not b.tile_buildings(f,156,-140,412,116,[layer],flat)
    for cls,w,d,form,attrs in [
        ('mosque',12,9,'village',{}),('mosque',50,42,'metro',{}),
        ('church',14,10,'chapel',dict(denomination='orthodox')),
        ('cathedral',28,18,'orthodox',dict(denomination='russian_orthodox')),
        ('yes',22,15,'club',dict(_kz_site='hall')),
        ('community_centre',40,19,'palace',dict(name='Мәдениет үйі')),
        ('museum',35,22,'silk',dict(y=43.299,x=68.274)),
        ('mausoleum',14,11,'portal',dict(y=43.297,x=68.27))]:
        s=plan(cls,w,d,**attrs)
        assert s.kz_culture==form,(form,s.kz_culture)
        check([(s,0.,0.)])
    for cls,attrs in [('church',{}),('church',dict(denomination='catholic',_kz_site='orthodox')),
                      ('house',dict(_kz_site='mosque')),('mosque',dict(religion='christian')),
                      ('mosque',dict(y=42.87,x=74.57)),('church',dict(denomination='baptist'))]:
        assert not plan(cls,**attrs).kz_culture
    with patch.object(b.ps5,'MODE','off'):assert not plan('mosque').kz_culture
    box=(-60,-60,60,60)
    for kind in ('war','stele','plot'):
        _,y,x,k=next(r for key in kz.data()['cells'] for r in kz.cell(*map(int,key.split(':'))) if r[0]==kind)
        f=geodesy.EnuFrame(y,x)
        def test(offset):
            lines=[('road',roads.Spec(7.,'paved',False,'primary',False),np.array([[-110.,offset,0.],[110.,offset,0.]]),7.)]
            return kz.plan(f,box,lines,[],[],[],[],lambda p:np.zeros(len(p)),None)
        jobs=test(15)
        assert any(j[1]==kind for j in jobs)
        assert not any(abs(j[0][1])<4 for j in test(0))
        near,guards,collision=kz.attach(None,jobs,box)
        verify(near[0]);verify(near[0][6]);verify(collision,True)
        assert len(guards)==len(jobs)
    print('Kazakh landmarks, halls, mosque and church restrictions, burial plots and memorials passed')
if __name__=='__main__':checks()
