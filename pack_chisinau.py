"""Build the Chișinău contact-wire index. Usage: python pack_chisinau.py moldova.osm.pbf
© OpenStreetMap contributors, ODbL. Uses explicit trolley_wire=yes, including
non-revenue connections. A route relation alone can include battery operation.
"""
import sys,json,math
from pathlib import Path
from collections import defaultdict

def pack(ways,filename='chisinau.json',accept=lambda y,x:46.95<y<47.085 and 28.75<x<28.94):
    links=defaultdict(list)
    rows=[]
    def unit(p,q):
        x=(q[1]-p[1])*76000;y=(q[0]-p[0])*111180
        d=math.hypot(x,y)
        return x/d,y/d,d
    for tags,line in ways:
        if tags.get('trolley_wire')!='yes' or tags.get('tunnel')=='yes' or tags.get('bridge')=='yes':continue
        if tags.get('highway') not in ('trunk','primary','secondary','tertiary','residential','unclassified','primary_link','secondary_link','trunk_link'):continue
        single=int(tags.get('oneway') in ('yes','1','-1','true') or tags.get('junction')=='roundabout')
        for p,q in zip(line,line[1:]):
            if p==q or not all(accept(y,x) for y,x in (p,q)):continue
            u,v,d=unit(p,q)
            if d<.16:continue
            links[p].append((u,v));links[q].append((-u,-v))
            rows.append((p,q,u,v,d,single))
    def normal(p,u,v):
        a,b=min(links[p],key=lambda x:x[0]*u+x[1]*v)
        if a*u+b*v<-.55:u,v=(u-a)/2,(v-b)/2
        d=math.hypot(u,v)
        return -v/d,u/d
    out=[]
    for p,q,u,v,d,single in rows:
        a,b=normal(p,u,v);c,e=normal(q,-u,-v)
        n=math.ceil(d/33)
        def node(i):
            t=i/n
            return [round((p[0]+(q[0]-p[0])*t)*1e7),round((p[1]+(q[1]-p[1])*t)*1e7),
                    round((a if i==0 else -c if i==n else -v)*1000),round((b if i==0 else -e if i==n else u)*1000)]
        for i in range(n):out.append([*node(i),*node(i+1),single])
    dest=Path(__file__).parent/'server/data'/filename
    dest.write_text(json.dumps(out,separators=(',',':')),encoding='ascii')
    print(len(out),'contact spans')

if __name__=='__main__':
    import osmium
    ways=osmium.FileProcessor(sys.argv[1]).with_locations().with_filter(osmium.filter.TagFilter(('trolley_wire','yes')))
    pack((dict(w.tags),[(q.lat,q.lon) for q in w.nodes]) for w in ways if w.is_way())
