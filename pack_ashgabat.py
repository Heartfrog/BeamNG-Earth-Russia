"""Reduce an Overpass geometry export to city fixtures. Run with the query below."""
import json,collections,sys
from pathlib import Path
import numpy as np

QUERY="""[out:json][timeout:105];(way(id:257735550,257737556,259552289,250283294);nwr(37.87,58.27,37.98,58.45)[amenity=fountain];nwr(37.87,58.27,37.98,58.45)[natural=water][water=fountain];way(37.87,58.27,37.98,58.45)[junction=roundabout];way(37.87,58.27,37.98,58.45)[highway=footway][tunnel];node(37.87,58.27,37.98,58.45)[highway=subway_entrance];);out geom;"""
scale=np.array([111000.,87800.])

def compile_sites(elements):
    counts=collections.Counter()
    tips={}
    fountains=[]
    graph={}
    for e in elements:
        tags=e.get('tags',{})
        p=np.array([[q['lat'],q['lon']] for q in e.get('geometry',[e]) if 'lat' in q])
        if not len(p):continue
        if tags.get('amenity')=='fountain' or tags.get('water')=='fountain':
            c=(p.max(0)+p.min(0))/2
            w=min(16.,max(6.,min(np.ptp(p,axis=0)*scale)*.9))
            fountains.append((round(w,1),*c))
        if tags.get('junction')=='roundabout':
            for i,j,a,b in zip(e['nodes'],e['nodes'][1:],p,p[1:]):
                graph.setdefault(i,[a,set()])[1].add(j)
                graph.setdefault(j,[b,set()])[1].add(i)
        if tags.get('highway')=='footway' and tags.get('tunnel') in ('yes','building_passage'):
            if tags.get('tunnel')!='yes' or tags.get('access')=='private':continue
            counts.update(e['nodes'])
            for i in (0,-1):tips[e['nodes'][i]]=p[i]
    rings=[]
    while graph:
        queue=[next(iter(graph))]
        component=[]
        complete=True
        while queue:
            k=queue.pop()
            if k not in graph:continue
            p,edges=graph.pop(k)
            component.append(p)
            complete &= len(edges)==2
            queue.extend(edges)
        if not complete or len(component)<7:continue
        a=np.array(component)
        c=(a.min(0)+a.max(0))/2
        r=np.linalg.norm((a-c)*scale,axis=1)
        if r.min()>18 and r.max()<1.36*r.min():
            rings.append([*c,round(min(31.,r.min()*.86),1)])
    def far(c,seq,d):
        return all(np.linalg.norm((c-q[:2])*scale)>d for q in seq)
    water=[]
    for w,y,x in sorted(fountains,reverse=True):
        c=np.array([y,x])
        if far(c,water,30) and far(c,rings,32):water.append([y,x,w])
    entries=[]
    for k,c in sorted(tips.items()):
        if counts[k]==1 and far(c,entries,8):entries.append(list(c))
    return dict(source='© OpenStreetMap contributors, ODbL 1.0 https://www.openstreetmap.org/copyright',
                **{k:np.round(v,7).tolist() for k,v in dict(water=water,entries=entries,rings=rings).items()})

if __name__=='__main__':
    data=compile_sites(json.loads(Path(sys.argv[1]).read_bytes())['elements'])
    print({k:len(v) for k,v in data.items()})
    Path('server/data/ashgabat.json').write_bytes((json.dumps(data,ensure_ascii=False)+'\n').encode())
