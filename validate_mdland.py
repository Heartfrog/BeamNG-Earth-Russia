"""Optional OSM road and field replay after extract_md_land.py and validate_mdindustry.py."""
from check_tmland import np,v,roads,geodesy,verify,patch
from collections import defaultdict
import mdsun,gzip,json
from types import SimpleNamespace
class Parcels(SimpleNamespace):
    def __len__(self):return len(self.ids)

def replay():
    _,groups=json.load(gzip.open('.runtime/md_replay116.gz'))
    points=[(3,45.549218,28.418401),(18,46.283197,28.193093),(30,48.428315,27.480667),
            (38,46.321565,28.995245),(43,46.809909,28.961125),(51,47.362136,27.877742),
            (53,46.755439,28.930275)]
    fields=defaultdict(list)
    loc=np.array([[x,y] for k,y,x in points])
    for line in gzip.open('.runtime/md_green.json.gz','rt'):
        if not line.startswith(('["farm"','["sun"')):continue
        _,fid,outer,holes=json.loads(line)
        p=np.asarray(outer)
        for i in np.flatnonzero(np.all((loc>p.min(0)-.002)&(loc<p.max(0)+.002),axis=1)):
            fields[i].append((fid,[p,*map(np.asarray,holes)]))
    hits=0
    for i,(key,y,x) in enumerate(points):
        frame=geodesy.EnuFrame(y,x)
        near=[];rings=[]
        for fid,t,pts in groups[key]:
            if len(pts)<2:continue
            p=np.column_stack(frame.geodetic_to_enu(*np.asarray(pts).T,0.))
            if np.any(p.min(0)[:2]>200) or np.any(p.max(0)[:2]<-200):continue
            if 'building' in t:rings.append(p[:,:2])
            if 'highway' not in t and 'railway' not in t:continue
            cls=t.get('highway','rail')
            width={'track':3.,'service':4.,'primary':10.,'trunk':12.}.get(cls,7.)
            near.append((str(fid),roads.Spec(width,'paved',False,cls,False),p,width))
        fields[i].sort(key=lambda r:r[0])
        layer=Parcels(ids=[r[0] for r in fields[i]],kind=np.full(len(fields[i]),3),
                      attrs={'class':np.full(len(fields[i]),'farmland')},parts=lambda k:[fields[i][k][1]])
        box=(-128,-128,128,128)
        assert mdsun.near(frame,box)
        with patch.object(mdsun,'mesh',wraps=mdsun.mesh) as hook:
            scene=mdsun.apply(None,frame,box,near,[],[],[],[],[],rings,[],[],None,
                              lambda p:np.zeros(len(p)),[],None,[layer])
            if scene:
                verify(scene[0][0]);verify(scene[0][0][6])
                rows=hook.call_args.args[1]
                print(y,x,len(rows),'sunflower strips',tuple(round(float(n),6) for n in frame.enu_to_geodetic(*rows[0].c,0.)[:2]))
                hits+=1
            else:print(y,x,'no safe rows')
    assert hits>=3
if __name__=='__main__':replay()
