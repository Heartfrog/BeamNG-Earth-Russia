"""Kazakh / Russian guide text, road distances and mapped roadside notices."""
from pathlib import Path
from functools import lru_cache
import gzip,hashlib,json,math,re
import numpy as np
import russian,kazakhstan,georgia,exitsigns as ex
from kzrefs import upper,route,routes,shield

CHARS=' АБВГДЕЁЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯӘҒҚҢӨҰҮҺІ0123456789-./_'
def street(s):
    a=' '.join(upper(s).replace('–','-').split())
    return a if re.search('[А-ЯЁӘҒҚҢӨҰҮҺІ]',a) and all(c in CHARS[:-1] for c in a) else ''
def number(s):
    a=upper(s).replace(' ','').translate(str.maketrans('ABCEHKMOPTXY','АВСЕНКМОРТХУ'))
    return a if re.fullmatch('[0-9]{1,5}[А-ЯЁӘҒҚҢӨҰҮҺІ]?(?:[/-][0-9]{1,4})?',a) else ''

@lru_cache(None)
def data(layer='guides'):
    return json.loads(gzip.decompress((Path(__file__).parent/('data/kz_'+layer+'.bin')).read_bytes()))

@lru_cache(None)
def names():
    pairs={'ӘУЕЖАЙ':('АЭРОПОРТ','AIRPORT'),'ТЕМІРЖОЛ ВОКЗАЛЫ':('ВОКЗАЛ',''),
           'АВТОВОКЗАЛ':('АВТОВОКЗАЛ',''),'СТАДИОН':('СТАДИОН',''),
           'АУРУХАНА':('БОЛЬНИЦА',''),'ПОРТ':('ПОРТ','')}
    for _,_,kk,ru,en,kind,pop in sorted(data()['towns'],key=lambda r:(r[5]!='village',r[-1])):
        pairs[kk]=ru,en
    aliases={a:k for k,values in pairs.items() for a in values if a}
    aliases.update({k:k for k in pairs})
    aliases.update({'НУР-СУЛТАН':'АСТАНА','НҰР-СҰЛТАН':'АСТАНА','АЛМА-АТА':'АЛМАТЫ'})
    return pairs,aliases

def town(raw):
    for token in re.split('[|;/]',upper(raw)):
        n=names()[1].get(token.strip())
        if n:return n
    return ''

def pair(g,x,y,name,w,h,color='white',english=''):
    ru,en=names()[0].get(name,('',''))
    other=english or (ru if ru and ru!=name else en)
    if not other or other==name:
        georgia.text(g,(x,y),name,w,int(h*.55),color)
    else:
        georgia.text(g,(x,y-h*.24),name,w,int(h*.46),color)
        georgia.text(g,(x,y+h*.25),other,w,int(h*.39),color)

def interior(frame,box):
    if frame is None:return False
    x,y,X,Y=box
    lat,lon,_=frame.enu_to_geodetic((x+X)*.5,(y+Y)*.5,0.)
    if not kazakhstan.zone(float(lat),float(lon)):return False
    la,lo,_=frame.enu_to_geodetic(np.tile([x,(x+X)*.5,X],3),np.repeat([y,(y+Y)*.5,Y],3),0.)
    return all(c=='KZ' for c in russian.borders().codes_at(np.column_stack((la,lo))))

def distance(lat,lon,refs,name):
    if not refs:return ''
    return route_distance(data('paths')['cells'],lat,lon,refs,name)

def route_distance(cells,lat,lon,refs,name):
    near=[]
    for y in range(int(lat*10)-1,int(lat*10)+2):
        for x in range(int(lon*10)-1,int(lon*10)+2):
            for a,b,ref,n,d in cells.get(f'{y}:{x}',()):
                if ref not in refs or name!=n:continue
                offset=math.hypot((a-lat)*111195,(b-lon)*111195*math.cos(math.radians(lat)))
                if offset<380:near.append((offset,d))
    if not near:return ''
    offset,d=min(near)
    if any(abs(m-d)>1200 for delta,m in near if delta<offset+85):return ''
    return str(round(d/1000))+' км'

def measured(frame,point,content):
    lat,lon,_=frame.enu_to_geodetic(*point,0.)
    return [(turn,marks,[(n,en,distance(lat,lon,[m[2] for m in marks],n)) for n,en,_ in dests])
            for turn,marks,dests in content]

def face(out,vfs,name,ru='',kind='site',*,cc='kz',label=pair):
    from PIL import Image,ImageDraw
    import imagery
    key='bne_dir_'+cc+'_'+kind+'_'+hashlib.sha1(f'{name}|{ru}|1'.encode()).hexdigest()[:15]
    path=Path(out)/(key+'.dds')
    if not path.exists():
        bg='#754225' if kind=='site' else '#0b4078'
        im=Image.new('RGB',(1024,512),bg);d=ImageDraw.Draw(im)
        d.rounded_rectangle((10,10,1013,501),24,outline='white',width=10)
        if kind=='site':
            d.polygon([(48,198),(181,115),(314,198)],'white')
            for x in range(74,281,59):d.rectangle((x,214,x+25,351),'white')
            d.rectangle((53,368,309,391),'white')
        else:
            d.polygon([(40,377),(195,83),(350,377)],'#fffdf8')
            d.line([(195,83),(350,377),(40,377),(195,83)],'#e42b28',21,joint='curve')
            ink='#141921'
            if kind=='snow':
                for angle in range(0,360,60):
                    u=np.array([math.cos(math.radians(angle)),math.sin(math.radians(angle))])
                    v=np.array([-u[1],u[0]])
                    c=np.array([195,275])
                    d.line([tuple(c),tuple(c+u*74)],ink,10)
                    for s in (-1,1):d.line([tuple(c+u*42),tuple(c+u*59+s*19*v)],ink,8)
            elif kind=='camel':
                d.polygon([(132,274),(146,263),(156,241),(166,241),(180,257),(191,236),(202,236),
                           (216,261),(226,264),(230,222),(225,211),(238,214),(254,225),(251,234),
                           (242,232),(239,281),(228,291),(212,284),(199,296),(158,296),(145,289)],ink)
                for a,b in [(146,134),(155,164),(199,193),(209,221)]:
                    d.line((a,286,a,311,b,341,b+7,341),ink,7)
                d.line((139,273,129,282,123,312),ink,5)
            else:
                d.rounded_rectangle((138,266,221,311),12,ink)
                d.polygon([(205,277),(219,246),(239,253),(254,279),(242,284),(222,271),(217,298)],ink)
                for x in (146,161,201,214):d.line((x,301,x-3,336),ink,8)
                d.line((143,273,130,286,124,312),ink,6)
                d.line((223,253,213,241,213,232),ink,6)
                d.line((235,254,243,237),ink,6)
        label(d,674,248,name,585,216,english=ru)
        imagery.write_dds(str(path),np.asarray(im))
    return key,vfs+'/'+path.name,3.28,1.64

def add(frame,box,elev,pav,put,out,vfs,*,cc='KZ',catalogue=None,make_face=face,profile=None):
    if catalogue is None:catalogue=data()
    import ruguides
    x,y,X,Y=box
    lat,lon,_=frame.enu_to_geodetic((x+X)/2,(y+Y)/2,0.)
    rows=[p for p in pav if not p[1].link and not getattr(p[1],'tunnel',False) and not getattr(p[1],'bridge',False)]
    classes=('motorway','trunk','primary','secondary') if cc in ('KG','TJ','UZ','TM') else ('motorway','trunk','primary')
    if cc=='MD':classes=('motorway','trunk','primary','secondary','tertiary')
    main=[p for p in rows if p[1].cls in classes]
    def close(a,b,r):return abs(a-lat)*110000<(Y-y)/2+r and abs(b-lon)*61000<(X-x)/2+r
    for la,lo,dy,dx,ref,intl,name,km in catalogue.get('guides',()):
        if not main or not close(la,lo,60):continue
        p=np.array(frame.geodetic_to_enu(la,lo,0.)[:2])
        v=np.array(frame.geodetic_to_enu(la+dy,lo+dx,0.)[:2])-p
        v/=np.linalg.norm(v)
        hits=[]
        for row in main:
            if cc=='TM' and (row[1].cls=='motorway')!=bool(not ref):continue
            hit=ex._nearest(p,[row])
            if not hit or hit[0]>18:continue
            sp=hit[2]
            d=hit[7]*(sp.dir or 1) if sp.oneway else ex._travel(hit,v)
            if d@v>=.93:hits.append((hit[0],sp,hit[6],d))
        if not hits:continue
        _,sp,q,d=min(hits,key=lambda h:h[0])
        board=ruguides.panel(0,[name],([ref] if ref else [])+(intl[:2] if cc in ('KG','TJ','UZ','TM','MD') else intl[:1]),str(km)+(' km' if cc in ('UZ','TM','MD') else ' км'),
                            'freeway' if sp.cls=='motorway' else 'road',out,vfs,profile or ruguides.PROFILES[cc])
        put(q,d,sp,board,(name,ref,km))
    streets=[p for p in rows if p[1].cls in ('primary','secondary','tertiary','unclassified','residential')]
    notices=[(*s,'site') for s in catalogue.get('sites',())]
    for la,lo,kind in catalogue.get('hazards',()):
        labels=('ҚАРЛЫ БОРАН','МЕТЕЛЬ') if kind=='snow' else ('МАЛ ӨТКЕЛІ','ПЕРЕГОН СКОТА')
        notices.append((la,lo,*labels,kind))
    for la,lo,name,ru,kind in notices:
        if not close(la,lo,505):continue
        p=np.array(frame.geodetic_to_enu(la,lo,0.)[:2])
        hazard=kind!='site'
        choices=main+[r for r in streets if r[1].cls=='secondary'] if hazard else streets
        if not choices:continue
        hit=ex._nearest(p,choices)
        if not hit or hit[0]>{'snow':320,'cattle':30,'site':130}[kind]:continue
        _,_,sp,line,i,t,_,_=hit
        lengths=np.linalg.norm(np.diff(line[:,:2],axis=0),axis=1)
        pos=lengths[:i].sum()+t*lengths[i]
        for sense in ((sp.dir or 1,) if sp.oneway else (1,-1)):
            target=pos-sense*(160 if hazard else 55)
            if not 0<=target<=lengths.sum():continue
            q,d,_=ex._station(line,target)
            if (p-q[:2])@(d*sense)>10:put(q[:2],d*sense,sp,make_face(out,vfs,name,ru,kind),kind)
