"""Georgian cultural building selection, geometry and hillside placement."""
from check_geheritage import sample,model,GE,TB,SV,gh,np,b,verify
import check_geroads as road

AJ=(41.70,41.78)
SE=(41.48,44.80)
cases=[(GE,'cathedral',39,25,'cathedral'),(GE,'monastery',44,35,'monastery'),
       (AJ,'mosque',14,10,'timber_mosque'),(SE,'mosque',18,14,'stone_mosque')]
if __name__=='__main__':
    for city,cls,L,D,kind in cases:
        s=sample(city,cls,L,D)
        assert s.ge_form==kind
        mesh=model(city,s)
        assert len(mesh[6][2])<len(mesh[2])
        if kind=='monastery':
            col=b.collision_mesh([(s,0.,0.)],stepped=True)
            verify(col,True)
            tris=col[0][col[2]]
            gate=tris[(tris[:,:,0].min(1)<42)&(tris[:,:,2].min(1)<4.4)]
            assert len(gate) and np.all((gate[:,:,1].min(1)>40+D/2+2)|(gate[:,:,1].max(1)<40+D/2-2))
    for city in (AJ,SE,TB):
        for cls in ('building','religious','place_of_worship','house','hotel'):
            assert sample(city,cls,18,12).ge_form not in ('stone_mosque','timber_mosque','monastery')
        for cls,extra in [('place_of_worship',dict(name='მეჩეთი')),('religious',dict(religion='muslim')),
                          ('building',dict(subtype='religious',name='Algeti Mosque'))]:
            assert sample(city,cls,18,12,**extra).ge_form.endswith('mosque')
        assert not sample(city,'religious',18,12,name='Mosque Museum').ge_form
        assert not sample(city,'building',18,12,name='Mosque Street').ge_form
        assert not sample(city,'mosque',18,12,religion='christian').ge_form
    for city in [(41.28,36.33),(40.41,49.87),(55.75,37.62)]:
        assert not sample(city,'mosque',18,12).ge_form
        assert not sample(city,'monastery',44,32).ge_form
    assert sample(GE,'religious',42,31,name='გელათის მონასტერი').ge_form=='monastery'
    assert sample(TB,'church',40,27,name='სამების საკათედრო ტაძარი').ge_form=='cathedral'
    assert sample(GE,'chapel',10,6).ge_form=='chapel'
    assert sample(SV,'tower',5,5).ge_form=='tower'
    assert not sample(GE,'monastery',40,27,_parts_drawn=True).ge_form
    assert not sample(GE,'mosque',8,8,building_height=12).ge_form
    assert not any(t.kind=='hill_cross' for t in road.plan(road.zero))
    for i in range(32):
        jobs=road.plan(lambda p:np.clip((p[:,1]-7)*.63,0,10.),key=str(i))
        hits=[j for j in jobs if j.kind=='hill_cross']
        if hits:break
    assert len(hits)==1 and hits[0].c[1]>25 and hits[0].z==10
    result=road.g.attach(None,hits,road.box)
    verify(result[0][0]);verify(result[2],True)
    print('Georgian cultural sites, country limits, gate and hillside cross passed')
