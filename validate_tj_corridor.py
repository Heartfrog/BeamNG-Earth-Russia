"""Replay mapped centre lines on flat ground. Optional input from pack_tj_highways.QUERIES."""
from check_tjhighways import tj,run,geodesy,np,sp,box
from pathlib import Path
import json

def project(f,points):
    x,y,_=f.geodetic_to_enu(*np.array(points).T,0.)
    return np.column_stack((x,y,np.full(len(x),2400.)))

def replay():
    data=tj.data()
    ways=[r for r in json.loads(Path('.runtime/tjmain.json').read_bytes())['elements']
          if r['tags'].get('toll')=='yes' and r['tags']['highway'] in ('trunk','primary','secondary','motorway')]
    fitted=0
    for group in data['cells'].values():
        for kind,y,x,key in group:
            if kind!='toll':continue
            f=geodesy.EnuFrame(y,x)
            lines=[]
            for r in ways:
                p=[(pt['lat'],pt['lon']) for pt in r['geometry']]
                if not any(abs(a-y)<.004 and abs(b-x)<.004 for a,b in p):continue
                lines.append((str(r['id']),sp,project(f,p),x))
            n=sum(j.kind=='toll' for j in run(f,lines=lines))
            assert n<=1
            fitted+=n
            print('Toll',y,x,n)
    gallery=0
    for points in data['galleries']:
        f=geodesy.EnuFrame(*points[0])
        jobs=run(f,lines=[('protection',sp,project(f,points),0.)])
        gallery+=any(j.kind=='gallery' for j in jobs)
    print('On flat ground with 8 m road widths',fitted,'tolls and',gallery,'covered alignments')
    assert gallery and fitted

if __name__=='__main__':replay()
