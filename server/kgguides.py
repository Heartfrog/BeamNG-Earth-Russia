"""Kyrgyz signs. The geographic index ships with the add-on, including route distances."""
from pathlib import Path
from functools import lru_cache
import gzip,json,re
import georgia,kyrgyzstan,kzguides
from kgrefs import upper,route,routes,shield

# Kyrgyz and Russian use a subset of this atlas in exactly the same UV slots.
CHARS=kzguides.CHARS
def street(s):
    text=' '.join(upper(s).replace('–','-').split())
    return text if re.fullmatch('[А-ЯЁҢӨҮ0-9 ./-]+',text) and re.search('[А-ЯЁҢӨҮ]',text) else ''

def number(s):
    n=kzguides.number(s)
    return n if re.fullmatch('[А-ЯЁҢӨҮ0-9/-]+',n) else ''

def interior(frame,box):
    if frame is None:return False
    x,y,X,Y=box
    lat,lon,_=frame.enu_to_geodetic((x+X)*.5,(y+Y)*.5,0.)
    if not kyrgyzstan.zone(float(lat),float(lon)):return False
    from kghighways import interior as inside
    return inside(frame,box)

@lru_cache(None)
def data(layer='guides'):
    return json.loads(gzip.decompress((Path(__file__).parent/('data/kg_'+layer+'.bin')).read_bytes()))

@lru_cache(1)
def names():
    pairs={}
    for _,_,ky,ru,en,cls,pop in sorted(data()['towns'],key=lambda r:(r[5]!='village',r[5]=='city',r[6])):
        pairs[ky]=ru,en
    pairs.update({'АБА МАЙДАНЫ':('АЭРОПОРТ',''),'ТЕМИР ЖОЛ БЕКЕТИ':('ВОКЗАЛ',''),
                  'АВТОБЕКЕТ':('АВТОВОКЗАЛ',''),'СТАДИОН':('СТАДИОН',''),
                  'ООРУКАНА':('БОЛЬНИЦА',''),'ПОРТ':('ПОРТ','')})
    aliases={a:k for k,row in pairs.items() for a in row if a}
    aliases.update({k:k for k in pairs})
    return pairs,aliases

def town(raw):
    for token in re.split('[|;/]',upper(raw)):
        n=names()[1].get(token.strip())
        if n:return n
    return ''

def pair(g,x,y,name,w,h,color='white',english=''):
    ru,en=names()[0].get(name,('',''))
    other=ru if ru and ru!=name else english or en
    if not other or other==name:
        georgia.text(g,(x,y),name,w,int(h*.56),color)
    else:
        georgia.text(g,(x,y-h*.24),name,w,int(h*.45),color)
        georgia.text(g,(x,y+h*.25),other,w,int(h*.39),color)

def distance(lat,lon,refs,name):
    if not refs:return ''
    return kzguides.route_distance(data('paths')['cells'],lat,lon,refs,name)

def measured(frame,point,content):
    lat,lon,_=frame.enu_to_geodetic(*point,0.)
    return [(turn,marks,[(n,en,distance(lat,lon,[m[2] for m in marks],n)) for n,en,_ in dests])
            for turn,marks,dests in content]

def face(out,vfs,name,ru='',kind='site'):
    return kzguides.face(out,vfs,name,ru,kind,cc='kg',label=pair)

def add(frame,box,elev,pav,put,out,vfs):
    import ruguides,exitsigns as ex,numpy as np
    kzguides.add(frame,box,elev,pav,put,out,vfs,cc='KG',catalogue=data(),make_face=face)
    terminals(frame,box,pav,put,out,vfs,data()['terminals'],ruguides.PROFILES['KG'])

def terminals(frame,box,pav,put,out,vfs,points,profile):
    import ruguides,exitsigns as ex,numpy as np
    # A terminal centre is evidence for a nearby airport, not for a turn or distance.
    # Use a bilingual aircraft panel only on approaches, leaving arrows to tagged exits.
    roads=[r for r in pav if r[1].cls in ('primary','secondary','tertiary','unclassified','service')
           and r[1].width>=5 and not r[1].link]
    if not roads:return
    x,y,X,Y=box
    for lat,lon in points:
        p=np.array(frame.geodetic_to_enu(lat,lon,0.)[:2])
        if not (x-210<p[0]<X+210 and y-210<p[1]<Y+210):continue
        hit=ex._nearest(p,roads)
        if not hit or hit[0]>110:continue
        _,_,sp,line,i,t,_,_=hit
        lengths=np.linalg.norm(np.diff(line[:,:2],axis=0),axis=1)
        pos=lengths[:i].sum()+t*lengths[i]
        for sense in ((sp.dir or 1,) if sp.oneway else (1,-1)):
            target=pos-sense*65
            if not 0<=target<=lengths.sum():continue
            q,d,_=ex._station(line,target)
            if (p-q[:2])@(d*sense)>30:
                put(q[:2],d*sense,sp,ruguides.airport_panel(None,'',out,vfs,profile),'terminal')
