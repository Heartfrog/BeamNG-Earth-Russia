from collections import Counter
import sys
import numpy as np
sys.path.insert(0,'.runtime/server')
import buildings,streetkit as st,geodesy
buildings.ps5.MODE='russia'
def sample(module,urban,layout,check=True):
    lines=[(np.array([[0.,y],[256.,y]]),3.6,cl,urban) for y,cl in layout]
    counts=Counter()
    for i in range(100):
        frame=geodesy.EnuFrame(55.75+i*.0002,37.6)
        jobs=module.plan(frame,(0,0,256,256),[],lambda lat,lon:np.zeros_like(lat),lines)
        counts.update(job[0] for job in jobs)
        if not check:continue
        assert sum(job[0]=='billboard' for job in jobs)<=1
        for kind,c,u,w,*_ in jobs:
            if kind in st.FENCES or kind=='planter':
                assert urban or kind!='planter'
                for line in lines:
                    if st.major_road(line):
                        assert abs(c[1]-line[0][0,1])-abs(u[1])*w/2>=15.6
    return counts
mixed=[(40,'primary'),(96,'residential'),(150,'secondary'),(210,'service')]
if __name__=='__main__':
    city,rural=[sample(st,u,mixed) for u in (True,False)]
    assert city['planter'] and city['billboard']
    assert sum(rural[k] for k in st.FENCES)<sum(city[k] for k in st.FENCES)*.2
    sample(st,True,[(80,'motorway'),(94,'service'),(140,'trunk_link'),(156,'residential'),(210,'tertiary')])
    print(city,rural)
