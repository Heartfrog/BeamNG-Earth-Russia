"""Azerbaijani guide faces and approaches. Chainage is approximate, never a surveyed post."""
import json,re,hashlib,unicodedata
from pathlib import Path
import numpy as np
import russian,azerbaijan,georgia,exitsigns as ex

DATA=json.loads((Path(__file__).parent/'data/az_guides.json').read_bytes())
SITES=[
 (40.37210,49.82868,'Təzəpir məscidi','Teze Pir Mosque'),
 (40.42914,49.82424,'Heydər məscidi','Heydar Mosque'),
 (40.62676,48.64362,'Şamaxı Cümə məscidi','Shamakhi Juma Mosque'),
 (40.67752,46.35887,'Şah Abbas məscidi','Shah Abbas Mosque'),
 (41.20105,47.19361,'Yuxarı Karvansaray','Upper Caravanserai'),
 (40.36612,49.83726,'Qız qalası','Maiden Tower'),
 (39.20602,45.40671,'Möminə Xatun türbəsi','Momine Khatun Mausoleum')]
def upper(s):return unicodedata.normalize('NFC',str(s or '')).replace('i','İ').upper().strip()
CHARS=" ABCDEFGHIJKLMNOPQRSTUVWXYZƏĞİÖŞÜÇ0123456789-./_'"
def street(s):
    a=' '.join(upper(s).replace('’',"'").split())
    return a if a not in ('NONE','NULL','NAN') and re.search('[A-ZƏĞİÖŞÜÇ]',a) and all(c in CHARS[:-2]+"'" for c in a) else ''
def number(s):
    a=upper(s).replace(' ','')
    return a if re.fullmatch(r'[0-9]{1,5}[A-ZƏĞİÖŞÜÇ]?(?:[/-][0-9]{1,4})?',a) else ''
EN={n:e for _,_,n,e,*_ in DATA['towns'] if e and e.isascii()}
EN.update({'Bakı':'Baku','Gəncə':'Ganja','Şəki':'Sheki','Şamaxı':'Shamakhi','Quba':'Guba',
 'Lənkəran':'Lankaran','Naxçıvan':'Nakhchivan','Sumqayıt':'Sumgayit','Göyçay':'Goychay',
 'Şuşa':'Shusha','Hava limanı':'Airport','Dəmiryol vağzalı':'Railway station',
 'Avtovağzal':'Bus station','Stadion':'Stadium','Xəstəxana':'Hospital','Liman':'Port'})
NAMES={e.casefold():n for n,e in EN.items()}
NAMES.update({upper(n):n for n in [*EN,*(r[2] for r in DATA['towns'])]})
def town(raw):
    for a in re.split('[|;/]',str(raw or '')):
        s=a.strip()
        if upper(s) in NAMES:return NAMES[upper(s)]
        if s.casefold() in NAMES:return NAMES[s.casefold()]
        if street(s) and not route(s):return s
    return ''
def pair(g,x,y,name,w,h,color='white',english=''):
    en=english or EN.get(name,'')
    if not en or en.casefold()==name.casefold():
        georgia.text(g,(x,y),name,w,int(h*.53),color)
    else:
        georgia.text(g,(x,y-h*.24),name,w,int(h*.45),color)
        georgia.text(g,(x,y+h*.27),en,w,int(h*.36),color)

def route(text,network=''):
    net=str(network or '').upper().strip()
    if re.match('[A-Z]{2}:',net) and not net.startswith('AZ:'):return ''
    s=re.sub(r'[\s–—-]','',str(text).upper()).translate(str.maketrans('МРЕ','MRE'))
    if s.isdigit():s={'AZ:M':'M','AZ:NATIONAL':'M','AZ:R':'R','AZ:REGIONAL':'R',
                        'E-ROAD':'E','E_ROAD':'E'}.get(net,'')+s
    if not re.fullmatch('[MRE][0-9]{1,3}',s):return ''
    n=int(s[1:])
    if s[0]=='E':return 'E002' if s=='E002' or (n==2 and net in ('E-ROAD','E_ROAD')) else s if s in ('E60','E99','E119') else ''
    return s[0]+str(n) if 1<=n<=(8 if s[0]=='M' else 66) else ''
def shield(r):
    if r:return {'M':(0,'az_m'),'R':(1,'az_r'),'E':(2,'e')}.get(r[0])
def routes(raw,network=''):
    if not isinstance(raw,(list,tuple,set)):raw=[raw]
    return sorted({r for s in raw for t in re.split('[,;/|]',str(s)) if (r:=route(t,network))},key=lambda r:(shield(r),r))

from functools import lru_cache
@lru_cache(maxsize=1)
def paths():
    import gzip
    raw=gzip.decompress((Path(__file__).parent/'data/az_paths.bin').read_bytes())
    return {k:np.asarray(v) for k,v in json.loads(raw)['paths'].items()}

def distance(lat,lon,refs,name):
    for ref in refs:
        pts=paths().get(ref+'|'+name)
        if pts is None:continue
        offset=np.hypot((pts[:,0]-lat)*111195,(pts[:,1]-lon)*85000)
        i=offset.argmin()
        if offset[i]>340:continue
        nearby=pts[offset<offset[i]+80,2]
        if np.ptp(nearby)>1200:continue
        return str(round(pts[i,2]/1000))+' km'
    return ''

def measured(frame,point,content):
    lat,lon,_=frame.enu_to_geodetic(*point,0.)
    return [(turn,marks,[(name,en,distance(lat,lon,[m[2] for m in marks],name))
                         for name,en,_ in dests]) for turn,marks,dests in content]

def interior(frame,box):
    if frame is None:return False
    x,y,X,Y=box
    lat,lon,_=frame.enu_to_geodetic((x+X)*.5,(y+Y)*.5,0.)
    if not azerbaijan.zone(float(lat),float(lon)):return False
    la,lo,_=frame.enu_to_geodetic(np.tile([x,(x+X)*.5,X],3),np.repeat([y,(y+Y)*.5,Y],3),0.)
    return all(c=='AZ' for c in russian.borders().codes_at(np.column_stack((la,lo))))

def face(out,vfs,name,en):
    from PIL import Image,ImageDraw
    import imagery
    key='bne_dir_az_site_'+hashlib.sha1(f'{name}|{en}|1'.encode()).hexdigest()[:16]
    path=Path(out)/(key+'.dds')
    if not path.exists():
        bg='#784025'
        im=Image.new('RGB',(1024,512),bg);d=ImageDraw.Draw(im)
        d.rounded_rectangle((11,11,1012,500),26,outline='white',width=10)
        if 'məscidi' in name:
            for x in (73,277):
                d.rectangle((x-10,182,x+10,389),'white')
                d.polygon([(x-14,175),(x,103),(x+14,175)],'white')
                d.line((x-18,225,x+18,225),'white',9)
            d.pieslice((103,181,247,324),180,360,'white')
            d.ellipse((155,130,195,170),'white');d.ellipse((169,126,201,158),bg)
            d.rectangle((97,264,253,389),'white')
        else:
            for x in (74,216):
                d.rectangle((x,164,x+62,389),'white')
                for i in range(3):d.rectangle((x+i*24,136,x+i*24+14,165),'white')
                d.rectangle((x+24,202,x+38,245),bg)
            d.rectangle((122,232,222,389),'white')
        d.rounded_rectangle((150,295,200,410),24,fill=bg)
        pair(d,646,243,name,678,241,english=en)
        imagery.write_dds(str(path),np.asarray(im))
    return key,vfs+'/'+path.name,3.25,1.625

def add(frame,box,elev,pav,put,out,vfs):
    import ruguides
    x,y,X,Y=box
    lat,lon,_=frame.enu_to_geodetic((x+X)/2,(y+Y)/2,0.)
    rows=[p for p in pav if not p[1].link and not getattr(p[1],'tunnel',False) and not getattr(p[1],'bridge',False)]
    main=[p for p in rows if p[1].cls in ('motorway','trunk','primary')]
    for la,lo,dy,dx,ref,intl,name,km in DATA['guides']:
        if not main or abs(la-lat)*110000>Y-y or abs(lo-lon)*81000>X-x:continue
        p=np.array(frame.geodetic_to_enu(la,lo,0.)[:2])
        v=np.array(frame.geodetic_to_enu(la+dy,lo+dx,0.)[:2])-p
        v/=np.linalg.norm(v)
        # A route trace may follow the opposite half of a divided highway.
        hits=[]
        for row in main:
            hit=ex._nearest(p,[row])
            if not hit or hit[0]>19:continue
            sp=hit[2]
            d=hit[7]*(sp.dir or 1) if sp.oneway else ex._travel(hit,v)
            if d@v>=.93:hits.append((hit[0],sp,hit[6],d))
        if not hits:continue
        _,sp,q,d=min(hits,key=lambda h:h[0])
        kind='freeway' if sp.cls=='motorway' else 'road'
        board=ruguides.panel(0,[name],routes([ref,intl])[:2],str(km)+' km',kind,out,vfs,ruguides.PROFILES['AZ'])
        put(q,d,sp,board,(name,ref,km))
    streets=[p for p in rows if p[1].cls in ('primary','secondary','tertiary','unclassified','residential')]
    if not streets:return
    for la,lo,name,en in SITES:
        if abs(la-lat)*110000>Y-y+280 or abs(lo-lon)*81000>X-x+280:continue
        p=np.array(frame.geodetic_to_enu(la,lo,0.)[:2])
        hit=ex._nearest(p,streets)
        if not hit or hit[0]>155:continue
        _,_,sp,line,i,t,_,_=hit
        lengths=np.linalg.norm(np.diff(line[:,:2],axis=0),axis=1)
        pos=lengths[:i].sum()+t*lengths[i]
        for sense in ((sp.dir or 1,) if sp.oneway else (1,-1)):
            target=pos-sense*55
            if not 0<=target<=lengths.sum():continue
            q,d,_=ex._station(line,target)
            if (p-q[:2])@(d*sense)>10:put(q[:2],d*sense,sp,face(out,vfs,name,en),'heritage')
