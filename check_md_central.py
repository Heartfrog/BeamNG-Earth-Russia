"""Exercise final mesh export, collision, visibility, hill targeting and cross-tile placement."""
from check_dniester import b,geodesy,flat,verify,np,mapgeom,patch,building,BOUNDS
import mdcentral as md,moldova
HILL=(48.1591,28.2927)
BUTUCENI=(47.3024,28.9656)

def site(key):
    frame=geodesy.EnuFrame(*md.SITES[key][:2])
    return [a for a in b.tile_buildings(frame,*BOUNDS,[],flat) if a[0].md_form==key]

def home(pick,n=1,hill=False):
    for i in range(200):
        s=building('house',n,16 if hill else 13,11 if hill else 8,i,HILL if hill else BUTUCENI)
        if moldova.choose(s,0.,0.)!=('villa' if hill else 'stone'):continue
        if hill and not md.mansion(s,0.,0.,moldova.shared.seed(s)):continue
        s.md_pitch=True;s.front=0
        if not pick:return [(s,0.,0.)]
        pick-=1
    raise ValueError(pick)

def checks():
    assert md.hillside(*HILL) and not md.hillside(48.16133,28.30527)
    for key,(lat,lon,angle,w,d,h) in md.SITES.items():
        its=site(key)
        assert len(its)==1,key
        frame=geodesy.EnuFrame(lat,lon)
        for mesh in [b.build(its),b.build(its,True),*b._sky_mesh(b._sky_simplify(its,copy=True))]:
            verify(mesh)
            assert len(mesh[0])<42000 and moldova.MAT in {mesh[4][i] for i in mesh[3]}
        col=b.collision_mesh(its)
        verify(col,True)
        assert b.collider_boxes(its,0,0)==[]
        if key=='sanctuary':
            # Service way 72300030 in local east/north metres, © OSM contributors.
            offset=np.array([(lon-28.971775)*75500,(lat-47.301058)*111150])
            road=np.array([[-15.88,34.96],[-13.17,30.90],[3.10,6.55],[60.45,-1.46]])
            for vertices in (col[0],b.build(its)[0]):
                for left,right in zip(road,road[1:]):
                    v=right-left
                    q=vertices[:,:2]-100+offset-left
                    foot=np.clip((q@v)/(v@v),0,1)
                    assert np.linalg.norm(q-foot[:,None]*v,axis=1).min()>4.8
        if key=='soroca':
            p,_,tri=col[:3]
            axis=its[0][0].ring[1]-its[0][0].ring[0];axis/=np.linalg.norm(axis)
            local=(p[:,:2]-100)@np.array([axis,[axis[1],-axis[0]]]).T
            t=local[tri]
            assert not np.any((t[:,:,0].min(1)<2.05)&(t[:,:,0].max(1)>-2.05)&
                (t[:,:,1].max(1)>-6)&(p[tri,2].min(1)<5.4))
        r=its[0][0].ring-100
        y,x,_=frame.enu_to_geodetic(*np.vstack((r,r[0])).T,0.)
        pts=np.column_stack((x,y));off=np.arange(2,dtype=np.int64)
        layer=mapgeom.Features('buildings',np.array([key]),np.array([mapgeom.POLYGON],np.uint8),
              off,off,off*len(pts),pts,attrs={'class':np.array(['yes']),'height':np.array([h])})
        layer.localize(frame)
        pieces=[]
        for left in (-100,0):pieces.extend(b.tile_buildings(frame,left,-100,left+100,100,[layer],flat))
        assert sum(i[0].md_form==key for i in pieces)==1 and all(i[0].md_form in md.SITES for i in pieces),key
        with patch.object(b.ps5,'MODE','off'):assert not b.tile_buildings(frame,*BOUNDS,[],flat)
        print(key,len(b.build(its)[0]),flush=True)
    for n in range(1,5):
        for pick in range(5):
            its=home(pick,n,n>1)
            for lite in (True,False):verify(b.build(its,lite))
            verify(b.collision_mesh(its),True)
    for cls in ('apartments','church','warehouse','factory','commercial','school'):
        s=building(cls,3,17,11,4,HILL)
        assert not md.mansion(s,0,0,12)
    for point in (BUTUCENI,(47.023,28.84),(47.76,27.93),(48.16,27.30),(46.83,29.61),(48.19,28.4)):
        assert not building('house',2,17,11,6,point).md_hill
    print('Landmarks, courtyard, terrain regions and housing OK')
if __name__=='__main__':checks()
