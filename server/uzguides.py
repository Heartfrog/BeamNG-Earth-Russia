"""Offline Uzbek signs. Local names and road distances come from the packed map."""
from pathlib import Path
from functools import lru_cache
import gzip,json,re,zipfile
import numpy as np
import georgia,kzguides,uzbekistan
from tjguides import nearby
from uzrefs import upper,route,routes,shield,street,number,CHARS

ROOT=Path(__file__).parent/'data'

def interior(frame,box):
    if frame is None:return False
    x,y,X,Y=box
    lat,lon,_=frame.enu_to_geodetic((x+X)/2,(y+Y)/2,0.)
    if not (37<lat<45.7 and 55.9<lon<73.3):return False
    grid=np.array([(a,b) for a in (x,(x+X)/2,X) for b in (y,(y+Y)/2,Y)])
    la,lo,_=frame.enu_to_geodetic(*grid.T,0.)
    return uzbekistan.inside(la,lo)

@lru_cache(None)
def data(layer='guides'):
    return json.loads(gzip.decompress((ROOT/('uz_'+layer+'.bin')).read_bytes()))

@lru_cache(1)
def boundary():return np.asarray(data()['border'])

def karakalpak(y,x):
    import rusigns
    return x<63 and y>40 and rusigns.in_ring((x,y),boundary())

def profile(p,y,x):
    return p._replace(style=dict(p.style,kaa=True)) if karakalpak(y,x) else p

class AddressCells:
    @staticmethod
    @lru_cache(8)
    def get(key,default=()):
        with zipfile.ZipFile(ROOT/'uz_addresses.bin') as cells:
            try:return json.loads(cells.read(key))
            except KeyError:return default

def addresses(frame,box):
    return nearby(frame,box,AddressCells,lon_first=True)

@lru_cache(1)
def names():
    pairs={}
    for _,_,name,ru,en,cls,pop in sorted(data()['towns'],key=lambda r:(r[5]!='village',r[5]=='city',r[6])):
        pairs[name]=ru,en
    pairs.update({'AEROPORT':('АЭРОПОРТ','AIRPORT'),'VOKZAL':('ВОКЗАЛ',''),
                  'AVTOVOKZAL':('АВТОВОКЗАЛ',''),'STADION':('СТАДИОН',''),
                  'SHIFOXONA':('БОЛЬНИЦА',''),'BANDARGOH':('ПОРТ','')})
    aliases={a:k for k,row in pairs.items() for a in row if a}
    aliases.update(data()['aliases'])
    aliases.update({a:k for k,a in data()['kaa'].items() if k in pairs})
    aliases.update({k:k for k in pairs})
    return pairs,aliases

def town(raw):
    for part in re.split('[|;/]',upper(raw)):
        n=names()[1].get(part.strip())
        if n:return n
    return ''

def pair(g,x,y,name,w,h,color='white',english='',kaa=False):
    ru=english if re.search('[А-Яа-яЁё]',english or '') else names()[0].get(name,('',''))[0]
    local=data()['kaa'].get(name) if kaa else ''
    labels=list(dict.fromkeys(filter(None,[local,name,ru])))
    for i,text in enumerate(labels):
        dy=h/len(labels)
        georgia.text(g,(x,y+dy*(i-(len(labels)-1)/2)),text,w,int(dy*(.56 if len(labels)==1 else .90 if not i else .78)),color)

def local_pair(*a,**kw):return pair(*a,kaa=True,**kw)

def distance(lat,lon,refs,name):
    return kzguides.route_distance(data('paths')['cells'],lat,lon,refs,name).replace(' км',' km') if refs else ''

def measured(frame,point,content):
    lat,lon,_=frame.enu_to_geodetic(*point,0.)
    return [(turn,marks,[(n,en,distance(lat,lon,[m[2] for m in marks],n)) for n,en,_ in dests])
            for turn,marks,dests in content]

def facilities(frame,box):
    x,y,X,Y=box
    for la,lo,k in nearby(frame,box,data()['services']):
        p=np.array(frame.geodetic_to_enu(la,lo,0.)[:2])
        if x-155<p[0]<X+155 and y-155<p[1]<Y+155:yield p,k


def face(out,vfs,name,ru='',kind='site',*,kaa=False):
    return kzguides.face(out,vfs,name,ru,kind,cc='kaa' if kaa else 'uz',
                         label=local_pair if kaa else pair)

def risk(y,x,seed):
    import aral,fergana
    if any(abs(y-a)<.005 and abs(x-b)<.006 for a,b in data()['pasture']):return 'cattle'
    if seed>=16:return
    if any(k=='farmyard' for k,p in fergana.nearby(y,x,.003)):return 'cattle'
    if seed<5 and aral.masks(np.array([y]),np.array([x]))[1][0]:return 'camel'

def warnings(frame,box,pav,put,out,vfs,kaa):
    from kghighways import stations
    from rudetail import roll
    for fid,sp,line,_ in pav:
        if sp.cls not in ('trunk','primary','secondary','tertiary','unclassified') or sp.link or len(line)<2:continue
        if any(getattr(sp,k,False) for k in ('urban','bridge','tunnel','oneway')):continue
        for s,p,u in stations(line,box,1700,135,18):
            y,x,_=frame.enu_to_geodetic(*p,0.)
            seed=(fid,int(s))
            kind=risk(y,x,roll(seed,'uz-herds'))
            if not kind:continue
            name,ru=('TUYALAR','ВЕРБЛЮДЫ') if kind=='camel' else ('MOL HAYDASH','ПЕРЕГОН СКОТА')
            put(p,u if roll(seed,'uz-bank')<50 else -u,sp,face(out,vfs,name,ru,kind,kaa=kaa),kind)

def add(frame,box,elev,pav,put,out,vfs,profile):
    import kgguides
    from functools import partial
    kaa=profile.style.get('kaa',False)
    kzguides.add(frame,box,elev,pav,put,out,vfs,cc='UZ',catalogue=data(),
                 make_face=partial(face,kaa=kaa),profile=profile)
    kgguides.terminals(frame,box,pav,put,out,vfs,data()['terminals'],profile)
    warnings(frame,box,pav,put,out,vfs,kaa)
