"""Optional road replay against the high98 Overpass extract from pack_karakum.py."""
from check_karakum import k,np,Path,sp,geodesy,zero,Counter
from exitsigns import _nearest
import json
geo=json.loads(Path('.runtime/high98.json').read_bytes())['elements']
# Replay north-south tiles around the trunk route. Isolate service and warning placement.
f=geodesy.EnuFrame(39.2692304,58.5663805)
roads=[]
for e in geo:
 p=np.array([[q['lat'],q['lon']] for q in e['geometry']])
 if not (p[:,0].min()<39.36 and p[:,0].max()>39.18 and p[:,1].min()<58.71 and p[:,1].max()>58.42):continue
 roads.append((str(e['id']),sp,np.column_stack(f.geodetic_to_enu(*p.T,0.)),0.))
print(len(roads))
jobs=[]
for n in range(-36,36):
 y=n*256
 nearest=_nearest(np.array([0.,y]),roads)
 if not nearest:continue
 u=nearest[6]
 best=_nearest(np.array([u[0],y]),roads)[6]
 box=(best[0]-384,y,best[0]+384,y+256)
 jobs+=k.plan(f,box,roads,[],[],[],[],None,zero,None)
print(Counter(j.kind for j in jobs))
print('closest centerline distance',min(_nearest(j.c,roads)[0] for j in jobs))
z=sorted(j.c[1] for j in jobs if j.kind not in ('scrub','saxaul'))
print('largest quiet stretch north-south',max(np.diff(z)))
assert len(z)>10 and max(np.diff(z))>2200
assert all(_nearest(j.c,roads)[0]>sp.width/2 for j in jobs)
