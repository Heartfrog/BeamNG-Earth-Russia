"""Optional test of OSM stationing and support clearance with the two source extracts."""
from check_geroads import b,np,geodesy,zero,verify,roads
from pack_tmroads import lines,roads as ways,pts,scale
import tmroads,exitsigns
from collections import Counter
stats=Counter()
for kind,y,x,i,t in tmroads.candidates():
    f=geodesy.EnuFrame(y,x)
    group=[]
    for way,line in zip(ways,lines):
        a,c,A,C=line.bounds
        if a-1200>y*scale[0] or A+1200<y*scale[0] or c-1200>x*scale[1] or C+1200<x*scale[1]:continue
        cls=way['tags']['highway']
        sp=roads.Spec(11.25 if cls=='motorway' else 6.,'paved',False,cls.replace('_link',''),True,link=cls.endswith('_link'))
        group.append((str(way['id']),sp,np.column_stack(f.geodetic_to_enu(*pts(way).T,0.)),0.))
    jobs=tmroads.plan(f,(-128,-128,128,128),group,[],[],[],[],None,zero,None,[])
    for j in jobs:
        if j.kind=='toll':
            for s in (-1,1):
                hit=exitsigns._nearest(j.c+s*j.u*j.width/2,group)
                assert hit[0]>hit[2].width/2+1.45
        stats[j.kind]+=1
    if kind=='toll':print(y,x,[round(j.width,1) for j in jobs if j.kind=='toll'])
print(stats)
assert stats['toll']==9 and all(stats[k] for k in ('garden','rest','station'))
