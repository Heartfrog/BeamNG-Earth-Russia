"""Turkmen directions, mapped amenities, addresses and sparse rural warnings."""
from pathlib import Path
from functools import lru_cache
import gzip,json,re,zipfile
import numpy as np
import georgia,kzguides,turkmenistan
from tjguides import nearby
from tmrefs import upper,route,routes,shield,street,number,CHARS

ROOT=Path(__file__).parent/'data'

def interior(frame,box):
    if frame is None:return False
    x,y,X,Y=box
    lat,lon,_=frame.enu_to_geodetic((x+X)/2,(y+Y)/2,0.)
    if not (35.1<lat<43 and 52<lon<66.9):return False
    la,lo,_=frame.enu_to_geodetic(np.tile([x,(x+X)*.5,X],3),np.repeat([y,(y+Y)*.5,Y],3),0.)
    return turkmenistan.inside(la,lo)

@lru_cache(None)
def data(layer='guides'):
    return json.loads(gzip.decompress((ROOT/('tm_'+layer+'.bin')).read_bytes()))

class AddressCells:
    @staticmethod
    @lru_cache(8)
    def get(key,default=()):
        with zipfile.ZipFile(ROOT/'tm_addresses.bin') as cells:
            try:return json.loads(cells.read(key))
            except KeyError:return default

def addresses(frame,box):return nearby(frame,box,AddressCells,lon_first=True)

@lru_cache(1)
def names():
    pairs={}
    for _,_,name,ru,en,cls,pop in sorted(data()['towns'],key=lambda r:(r[5]!='village',r[5]=='city',r[6])):
        pairs[name]=ru,en
    pairs.update({'HOWA MENZILI':('АЭРОПОРТ','AIRPORT'),'WOKZAL':('ВОКЗАЛ',''),
                  'AWTOWOKZAL':('АВТОВОКЗАЛ',''),'STADION':('СТАДИОН',''),
                  'HASSAHANA':('БОЛЬНИЦА',''),'DEŇIZ MENZILI':('МОРСКОЙ ВОКЗАЛ','')})
    aliases={a:k for k,row in pairs.items() for a in row if a}
    aliases.update(data()['aliases'])
    aliases.update({k:k for k in pairs})
    return pairs,aliases

def town(raw):
    for part in re.split('[|;/]',upper(raw)):
        n=names()[1].get(part.strip())
        if n:return n
    return ''

def pair(g,x,y,name,w,h,color='white',english=''):
    ru=english if re.search('[А-ЯЁ]',english or '') else names()[0].get(name,('',''))[0]
    if not ru or ru==name:
        georgia.text(g,(x,y),name,w,int(h*.56),color)
    else:
        georgia.text(g,(x,y-.23*h),name,w,int(h*.46),color)
        georgia.text(g,(x,y+.26*h),ru,w,int(h*.38),color)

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

def face(out,vfs,name,ru='',kind='site'):
    return kzguides.face(out,vfs,name,ru,kind,cc='tm',label=pair)

def risk(y,x,seed):
    import karakum
    if any(abs(y-a)<.005 and abs(x-b)<.006 for a,b in data()['pasture']):return 'cattle'
    if seed<4 and karakum.belt(y,x):return 'camel'

WARN={'camel':('DÜÝELER','ВЕРБЛЮДЫ'),'cattle':('MAL GEÇELGESI','ПЕРЕГОН СКОТА')}
def warnings(frame,box,pav,put,out,vfs):
    from kghighways import stations
    from rudetail import roll
    for fid,sp,line,_ in pav:
        if sp.cls not in ('trunk','primary','secondary','tertiary','unclassified') or sp.link or len(line)<2:continue
        if any(getattr(sp,k,False) for k in ('urban','bridge','tunnel','oneway')):continue
        for s,p,u in stations(line,box,1700,135,18):
            y,x,_=frame.enu_to_geodetic(*p,0.)
            seed=(fid,int(s))
            kind=risk(y,x,roll(seed,'tm-herds'))
            if kind:put(p,u if roll(seed,'tm-bank')<50 else -u,sp,face(out,vfs,*WARN[kind],kind),kind)

def add(frame,box,elev,pav,put,out,vfs,profile):
    import kgguides
    kzguides.add(frame,box,elev,pav,put,out,vfs,cc='TM',catalogue=data(),make_face=face,profile=profile)
    kgguides.terminals(frame,box,pav,put,out,vfs,data()['terminals'],profile)
    warnings(frame,box,pav,put,out,vfs)
