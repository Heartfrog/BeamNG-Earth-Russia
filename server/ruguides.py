"""Regional direction and roadside service panels in the optional sign stream."""
import mdguides,tmguides,uzguides,tjguides,kgguides,kzguides,azguides,amguides, logging, os, re, russian, belarus, ukraine, georgia
from pathlib import Path
from functools import lru_cache
from typing import NamedTuple, Callable
import numpy as np
import dirsigns as ds, exitsigns as ex, roads, placenames, gasstations, busstationsign

log=logging.getLogger('earthd.ruguides')
WHITE=[255]*3
BLUE=[0,78,164]
GREEN=[0,108,64]
STYLE=dict(ru=True,board={k:dict(bg=c,ink=ink,trim=ink) for k,c,ink in
    [('urban',WHITE,[15]*3),('road',BLUE,WHITE),('freeway',GREEN,WHITE)]},
    plates={'ru':[0,BLUE,WHITE,WHITE],'e':[0,GREEN,WHITE,WHITE]})

BY_STYLE=dict(STYLE,by=True,plates={**STYLE['plates'],'by':[0,[187,28,37],WHITE,WHITE]})

UA_STYLE=dict(STYLE,ua=True,plates={'ua_red':[0,[203,28,38],WHITE,WHITE],
    'ua_blue':[0,[0,126,197],WHITE,WHITE],'e':[0,[0,128,62],WHITE,WHITE]})

def route(text):
    s=re.sub(r'\s+','',str(text).upper()).replace('–','-').replace('Е','E')
    if re.fullmatch(r'E-?\d{1,3}',s):return s.replace('-','')
    s=s.translate(str.maketrans('MAPRKH','МАРРКН'))
    m=re.fullmatch(r'(Р?\d{0,2}[МАРКН])-?(\d{1,5}(?:-\d{1,3})?)',s)
    return '-'.join(m.groups()) if m else ''

def plate(ref,by=False):
    if by and ref.startswith(('М-','Р-')):return 0,'by'
    if ref:return (1,'e') if ref.startswith('E') else (0,'ru')

class GuideProfile(NamedTuple):
    code:str
    airport:str
    style:dict
    parse:Callable
    shield:Callable
    town:Callable
    airport_words:tuple=()

def mapped_route(ref,network=''):
    return route(ref)

def cyrillic(label):
    text=str(label).strip().upper()
    return text if re.search('[А-ЯЁІЎ]',text) and '|' not in text else ''

GE_STYLE=dict(STYLE,ge=True,plates={'ge':[0,BLUE,WHITE,WHITE],'sh':[0,BLUE,WHITE,WHITE],
    'e':[0,GREEN,WHITE,WHITE]})
AM_STYLE=dict(STYLE,am=True,plates={'am_m':[0,[22,84,158],WHITE,WHITE],
    'am_h':[0,BLUE,WHITE,WHITE],'e':[0,GREEN,WHITE,WHITE],'ah':[0,BLUE,WHITE,WHITE]})
AZ_STYLE=dict(STYLE,az=True,plates={'az_m':[0,BLUE,WHITE,WHITE],'az_r':[0,BLUE,WHITE,WHITE],'e':[0,GREEN,WHITE,WHITE]})
KZ_STYLE=dict(STYLE,kz=True,plates={'kaz':[0,BLUE,WHITE,WHITE],'kz':[0,BLUE,WHITE,WHITE],
    'e':[0,GREEN,WHITE,WHITE],'ah':[0,[16,60,138],WHITE,WHITE]})
KG_STYLE=dict(STYLE,kg=True,plates={'em':[0,BLUE,WHITE,WHITE],'m':[0,BLUE,WHITE,WHITE],
    'e':[0,GREEN,WHITE,WHITE],'ah':[0,[16,60,138],WHITE,WHITE]})
TJ_STYLE=dict(STYLE,tj=True,plates={'rb':[0,BLUE,WHITE,WHITE],'rj':[0,BLUE,WHITE,WHITE],
    'e':[0,GREEN,WHITE,WHITE],'ah':[0,[16,60,138],WHITE,WHITE]})
UZ_STYLE=dict(STYLE,uz=True,plates={'uz_ma':[0,BLUE,WHITE,WHITE],'uz_d':[0,BLUE,WHITE,WHITE],
    'e':[0,GREEN,WHITE,WHITE],'ah':[0,[16,60,138],WHITE,WHITE]})
TM_STYLE=dict(STYLE,tm=True,plates={'tm_main':[0,BLUE,WHITE,WHITE],
    'e':[0,GREEN,WHITE,WHITE],'ah':[0,[16,60,138],WHITE,WHITE]})
MD_BLUE=[7,22,234]
MD_STYLE=dict(STYLE,md=True,board=dict(STYLE['board'],road=dict(bg=MD_BLUE,ink=WHITE,trim=WHITE)),
    plates={'md_m':[0,[237,28,36],WHITE,WHITE],'md_r':[0,MD_BLUE,WHITE,WHITE],
    'md_g':[0,[18,92,160],WHITE,WHITE],'md_l':[0,[63,80,97],WHITE,WHITE],
    'e':[0,[0,151,0],WHITE,WHITE]})
PROFILES={
    'MD':GuideProfile('MD','AEROPORT',MD_STYLE,mdguides.route,mdguides.shield,mdguides.town,('AEROPORTUL','AEROPORT')),
    'TM':GuideProfile('TM','HOWA MENZILI',TM_STYLE,tmguides.route,tmguides.shield,tmguides.town,('AEROPORT','AEROPORTY')),
    'UZ':GuideProfile('UZ','AEROPORT',UZ_STYLE,uzguides.route,uzguides.shield,uzguides.town,('AEROPORTI',)),
    'TJ':GuideProfile('TJ','ФУРУДГОҲ',TJ_STYLE,tjguides.route,tjguides.shield,tjguides.town,('ФУРУДГОҲИ',)),
    'KG':GuideProfile('KG','АБА МАЙДАНЫ',KG_STYLE,kgguides.route,kgguides.shield,kgguides.town,('АЭРОПОРТУ',)),
    'KZ':GuideProfile('KZ','ӘУЕЖАЙ',KZ_STYLE,kzguides.route,kzguides.shield,kzguides.town),
    'AZ':GuideProfile('AZ','Hava limanı',AZ_STYLE,azguides.route,azguides.shield,azguides.town),
    'AM':GuideProfile('AM','Օդանավակայան',AM_STYLE,amguides.route,amguides.shield,amguides.town),
    'GE':GuideProfile('GE','აეროპორტი',GE_STYLE,georgia.route,georgia.shield,georgia.town),
    'RU':GuideProfile('RU','АЭРОПОРТ',STYLE,mapped_route,plate,cyrillic),
    'BY':GuideProfile('BY','АЭРАПОРТ',BY_STYLE,mapped_route,lambda r:plate(r,True),
                      lambda n:belarus.town(cyrillic(n))),
    'UA':GuideProfile('UA','АЕРОПОРТ',UA_STYLE,ukraine.route,ukraine.shield,ukraine.town),
}

def destination(name,profile):
    text=str(name).strip().upper()
    # Recognize cross-language map labels, never infer a turning from proximity.
    words=('AIRPORT','АЭРОПОРТ','АЭРАПОРТ','АЕРОПОРТ',profile.airport,*profile.airport_words)
    tokens=set(re.findall(r'\w+',text))
    if profile.code=='TM' and 'HOWA MENZIL' in text:return profile.airport
    if profile.code=='KG' and 'АБА МАЙДАН' in text:return profile.airport
    if profile.code=='AM' and 'օդանավակայան' in text.lower():return profile.airport
    if profile.code=='GE' and 'აეროპორტი' in text.lower():return profile.airport
    if any(word in tokens for word in words):return profile.airport
    if profile.code=='AZ':
        return profile.airport if 'HAVA LİMANI' in azguides.upper(name) else azguides.town(name)
    return profile.town(text)

@lru_cache(8)
def reader(root,fetcher):
    return placenames.PlaceNames(root,fetcher)

def towns(md,lat,lon):
    if mdguides.moldova.zone(float(lat),float(lon)):
        return ds.Places(dict(places=[dict(cc='MD',name=n,lon=x,lat=y,pop=pop,**{'class':cls})
            for y,x,n,ru,en,cls,pop in mdguides.data()['towns']
            if abs(y-lat)<1.2 and abs(x-lon)<1.9 and (cls!='village' or pop>=3000)]))
    if tmguides.turkmenistan.zone(float(lat),float(lon)):
        return ds.Places(dict(places=[dict(cc='TM',name=n,lon=x,lat=y,pop=pop,**{'class':cls})
            for y,x,n,ru,en,cls,pop in tmguides.data()['towns']
            if abs(y-lat)<1.2 and abs(x-lon)<1.9 and (cls!='village' or pop>=3000)]))
    if uzguides.uzbekistan.zone(float(lat),float(lon)):
        return ds.Places(dict(places=[dict(cc='UZ',name=n,lon=x,lat=y,pop=pop,**{'class':cls})
            for y,x,n,ru,en,cls,pop in uzguides.data()['towns']
            if abs(y-lat)<1.2 and abs(x-lon)<1.9 and (cls!='village' or pop>=3000)]))
    if tjguides.tajikistan.zone(float(lat),float(lon)):
        return ds.Places(dict(places=[dict(cc='TJ',name=n,lon=x,lat=y,pop=pop,**{'class':cls})
            for y,x,n,ru,en,cls,pop in tjguides.data()['towns']
            if abs(y-lat)<1.2 and abs(x-lon)<1.9 and (cls!='village' or pop>=3000)]))
    if kgguides.kyrgyzstan.zone(float(lat),float(lon)):
        return ds.Places(dict(places=[dict(cc='KG',name=n,lon=x,lat=y,pop=pop,**{'class':cls})
            for y,x,n,ru,en,cls,pop in kgguides.data()['towns']
            if abs(y-lat)<1.2 and abs(x-lon)<1.9 and (cls!='village' or pop>=3000)]))
    if kzguides.kazakhstan.zone(lat,lon):
        return ds.Places(dict(places=[dict(cc='KZ',name=n,lon=x,lat=y,pop=pop,**{'class':cls})
            for y,x,n,ru,en,cls,pop in kzguides.data()['towns']
            if abs(y-lat)<1.2 and abs(x-lon)<1.9 and (cls!='village' or pop>=3000)]))
    cc='AZ' if azguides.azerbaijan.zone(lat,lon) else 'AM' if amguides.armenia.zone(float(lat),float(lon)) else russian.country(float(lat),float(lon)) or 'RU'
    src=reader(md.cache_dir,md.fetcher)
    found={}
    nearby=set(placenames.cells_for(lat,lon,24000))
    for key in placenames.cells_for(lat,lon,120000):
        if not os.path.isfile(src.path(key)) and (key not in nearby or md.fetcher is None):continue
        try:t=src.cell(key,'prefetch')[0]
        except Exception:
            log.debug('Locality cell unavailable %s',key,exc_info=True)
            continue
        for i in np.flatnonzero((t['country']==cc) & (t['subtype']=='locality')):
            name=str(t['name'][i]).strip()
            if cc=='UA':
                name=ukraine.town(t['name_uk'][i] if 'name_uk' in t and t['name_uk'][i] else name)
            if cc=='BY':
                local=str(t['name_be'][i]).strip() if 'name_be' in t else ''
                name=local if local and local not in ('None','nan') else belarus.town(name)
            pop=float(t['population'][i])
            cls=str(t['class'][i])
            if cc in ('GE','AM','AZ'):
                name=azguides.town(name) if cc=='AZ' else amguides.town(name) if cc=='AM' else georgia.town(name)
                if not name:continue
            elif not re.search('[А-Яа-яЁё]',name):continue
            if cls not in ('city','town','megacity') and not (cls=='village' and pop>=3000):continue
            found[t['id'][i]]={'cc':cc,'name':name if cc in ('AM','GE','AZ') else name.upper(),'pop':int(pop) if np.isfinite(pop) else 0,
                'class':'city' if cls=='megacity' else cls,'lon':t['lon'][i],'lat':t['lat'][i]}
    if cc=='AZ':
        seen={r['name'] for r in found.values()}
        for y,x,n,_,kind,pop in azguides.DATA['towns']:
            if n not in seen and abs(y-lat)<1.1 and abs(x-lon)<1.5 and (kind!='village' or pop>=3000):
                found[y,x]=dict(cc=cc,name=n,pop=pop,lat=y,lon=x,**{'class':kind})
    return ds.Places(dict(places=list(found.values())))

def posted(label,profile):
    names=(destination(n,profile) for n in label.get('names',()))
    refs=map(profile.parse,label.get('routes',()))
    if profile.code in ('GE','AM','AZ','KZ','KG','TJ','UZ','TM','MD'):
        values=(mdguides if profile.code=='MD' else tmguides if profile.code=='TM' else uzguides if profile.code=='UZ' else tjguides if profile.code=='TJ' else kgguides if profile.code=='KG' else kzguides if profile.code=='KZ' else azguides if profile.code=='AZ' else amguides if profile.code=='AM' else georgia).routes(label.get('routes',()))
        refs=[r for r in values if not r.startswith(('E','AH'))][:1]+[r for r in values if r.startswith(('E','AH'))][:(2 if profile.code in ('UZ','TM','MD') else 1)]
    return [*dict.fromkeys(filter(None,names))][:2],[*dict.fromkeys(filter(None,refs))][:(3 if profile.code in ('UZ','TM','MD') else 2)]

def exits(md,frame,box,profile):
    x,y,X,Y=box
    la,lo,_=frame.enu_to_geodetic(np.array([x-600,X+600]),np.array([y-600,Y+600]),0.)
    for obj in md.highway_signs.tags.query(lo.min(),la.min(),lo.max(),la.max(),{'exit','through'}):
        a=obj.get('exit') or obj.get('through')
        if not a or not a.get('approach'):continue
        names,refs=posted(a['label'],profile)
        if not names and not refs:continue
        path=ex._xy(frame,a['approach'])
        end=ex._station(path,1e9)
        if not end:continue
        if 'through' in obj:
            q=ex._xy(frame,[a['point']])[0]
            yield q,ex._nearest(q,[('',None,path,0)])[7],0,names,refs,''
        else:
            for offset in (500,45):
                if end[2]<offset+15:continue
                q,d,_=ex._station(path,end[2]-offset)
                yield q,d,int(a['side']),names,refs,'500 м' if offset==500 else ''

CATEGORIES={'gas_station':'fuel','fueling_station':'fuel','restaurant':'food','cafe':'food',
            'fast_food_restaurant':'food','motel':'bed','hotel':'bed','auto_repair':'repair',
            'auto_repair_shop':'repair','car_wash':'wash'}

def facilities(md,frame,tx,ty,profile):
    categories=dict(CATEGORIES,hospital='hospital') if profile.code in ('BY','KZ','KG','TJ','UZ','TM','MD') else CATEGORIES
    categories=dict(categories,airport='airport',airport_terminal='airport',international_airport='airport')
    if profile.code=='MD':yield from mdguides.facilities(frame,roads.tile_bbox(tx,ty))
    if profile.code=='TM':yield from tmguides.facilities(frame,roads.tile_bbox(tx,ty))
    if profile.code=='UZ':yield from uzguides.facilities(frame,roads.tile_bbox(tx,ty))
    if profile.code=='TJ':yield from tjguides.facilities(frame,roads.tile_bbox(tx,ty))
    keys=roads.cells_of_tile(frame,tx,ty,margin=165)
    seen=set()
    if hasattr(md,'osm_fuel_cached'):
        for row in gasstations._osm_points(frame,[md.osm_fuel_cached(k) for k in keys]):
            yield np.array([row['x'],row['y']]),'fuel'
    for key in keys:
        f=md.cell(key,layers=('places',),kind='prefetch').layers.get('places')
        if f is None or 'basic_category' not in f.attrs:continue
        xy=None
        for i in np.flatnonzero(np.isin(f.attrs['basic_category'],list(categories))):
            if f.ids[i] in seen:continue
            seen.add(f.ids[i])
            if 'operating_status' in f.attrs and 'closed' in str(f.attrs['operating_status'][i]).lower():continue
            if 'confidence' in f.attrs and float(f.attrs['confidence'][i] or 1)<.65:continue
            if xy is None:xy=f.xy_in(frame)
            yield xy[f.coord_off[f.ring_off[f.part_off[i]]],:2],categories[f.attrs['basic_category'][i]]

def service(pin,main):
    near=ex._nearest(pin,main)
    if near is None or near[0]>65:return
    dist,fid,sp,line,k,t,at,d=near
    side=(pin-at)@np.array([d[1],-d[0]])
    if abs(side)<sp.width/2+2 or (sp.oneway and side*(sp.dir or 1)<0):return
    if side<0:
        line=line[::-1];k=len(line)-2-k;t=1-t
    lengths=np.linalg.norm(np.diff(line[:,:2],axis=0),axis=1)
    along=lengths[:k].sum()+lengths[k]*t
    if along<21 or abs(side)<dist*.88:return
    step=100 if along>110 else 50 if along>60 else 15
    q,v,_=ex._station(line,along-step)
    return q[:2],v,sp,str(step)+' м' if step>=50 else ''

def icon(kind,metres,out,vfs):
    import imagery
    from PIL import Image,ImageDraw,ImageFont
    key='bne_dir_ru24_'+kind+metres.split(' ')[0]+('_ge' if metres.endswith(' m') else '')
    file=Path(out)/(key+'.dds')
    if not file.exists():
        im=Image.new('RGB',(384,576),tuple(BLUE));g=ImageDraw.Draw(im)
        g.rectangle((32,32,352,352),'white')
        def line(*points,w=15):g.line(points,'black',w,joint='curve')
        if kind=='airport':
            g.polygon([(192,56),(205,83),(206,159),(311,224),(311,245),(206,209),
                       (202,271),(240,296),(240,310),(192,299),(144,310),(144,296),
                       (182,271),(178,209),(73,245),(73,224),(178,159),(179,83)],'black')
        elif kind=='hospital':
            g.rectangle((155,75,229,307),'#00944b')
            g.rectangle((76,154,308,228),'#00944b')
        elif kind=='fuel':
            g.rounded_rectangle((100,88,230,282),12,'black');g.rectangle((115,108,215,170),'white')
            g.rectangle((82,277,246,295),'black')
            line((224,189),(247,189),(251,259),(286,259),(286,146),(249,106))
            line((262,125),(262,160),(286,160))
        elif kind=='food':
            for x in (95,126,157):line((x,83),(x,158),(126,185))
            line((126,156),(126,303),w=22)
            g.polygon([(213,196),(222,132),(255,78),(255,302),(232,302),(232,200)],'black')
        elif kind=='bed':
            line((75,113),(75,273));line((306,168),(306,273));line((74,229),(304,229),w=23)
            g.ellipse((96,150,146,200),'black');g.rounded_rectangle((154,160,300,201),9,'black')
        elif kind=='repair':
            line((122,263),(239,146),w=34);g.ellipse((86,233,149,296),'black')
            g.ellipse((104,251,131,278),'white');g.ellipse((184,82,286,184),'black')
            g.polygon([(215,137),(258,75),(302,114),(246,159)],'white')
        else:
            g.rounded_rectangle((75,201,309,260),12,'black')
            line((94,210),(121,155),(266,155),(294,210))
            for x in (105,277):
                g.rectangle((x-12,250,x+12,278),'black');g.ellipse((x-9,212,x+9,230),'white')
            for x in range(100,301,45):line((x,81),(x-20,125),w=9)
        if metres:g.text((192,450),metres,'white',font=ImageFont.truetype(ds.FONTS[1],84),anchor='mm')
        imagery.write_dds(str(file),np.asarray(im.resize((512,512),Image.Resampling.LANCZOS)))
    return key,vfs+'/'+file.name,1.02,1.53

def airport_panel(turn,metres,out,vfs,profile):
    # Use a direction arrow only for a posted airport destination.
    from PIL import Image,ImageDraw,ImageFont
    import imagery
    key='bne_dir_'+profile.code.lower()+('_east' if profile.style.get('east') else '')+'_air_v2_'+('near' if turn is None else str(int(turn)))+'_'+metres.split(' ')[0]
    file=Path(out)/(key+'.dds')
    if not file.exists():
        im=Image.new('RGB',(1024,256),tuple(profile.style['board']['road']['bg']))
        g=ImageDraw.Draw(im)
        g.rounded_rectangle((5,5,1018,250),22,outline='white',width=8)
        g.polygon([(127,31),(139,64),(140,108),(209,149),(209,167),(140,142),
                   (137,190),(163,208),(163,219),(127,210),(91,219),(91,208),
                   (117,190),(114,142),(45,167),(45,149),(114,108),(115,64)],'white')
        if profile.code in ('GE','AM','AZ','KZ','KG','TJ','UZ','TM','MD'):
            (mdguides if profile.code=='MD' else tmguides if profile.code=='TM' else uzguides if profile.code=='UZ' else tjguides if profile.code=='TJ' else kgguides if profile.code=='KG' else kzguides if profile.code=='KZ' else azguides if profile.code=='AZ' else amguides if profile.code=='AM' else georgia).pair(g,512,92 if metres else 125,profile.airport,554,157)
            if metres:georgia.text(g,(512,207),metres if profile.code in ('KZ','KG','TJ') else metres.replace(' м',' m'),320,48)
        else:
            airport_text(g,metres,profile)
        if turn is not None:g.text((896,122),{0:'↑',1:'→',-1:'←'}[turn],'white',font=ImageFont.truetype('arialbd.ttf',162),anchor='mm')
        imagery.write_dds(str(file),np.asarray(im))
    return key,vfs+'/'+file.name,4.,1.

def airport_text(g,metres,profile):
    from PIL import ImageFont
    font=ImageFont.truetype(ds.FONTS[1],107)
    if font.getlength(profile.airport)>550:
        font=ImageFont.truetype(ds.FONTS[1],int(107*550/font.getlength(profile.airport)))
    g.text((512,96 if metres else 128),profile.airport,'white',font=font,anchor='mm')
    if metres:g.text((512,188),metres,'white',font=ImageFont.truetype(ds.FONTS[1],65),anchor='mm')

def panel(turn,names,refs,metres,kind,out,vfs,profile):
    if profile.code in ('AZ','UZ','TM','MD'):metres=metres.replace(' м',' m')
    if names==[profile.airport] and not refs:
        return airport_panel(turn,metres,out,vfs,profile)
    ds._set_fonts()
    marks=[(profile.shield(r)[1],r) for r in refs]
    dests=[(n,'',metres if i==0 else '') for i,n in enumerate(names)]
    if not dests:dests=[('', '',metres)]
    return ds._face(out,vfs,profile.style,sorted({k for k,_ in marks}),kind,
                    [(turn,marks,dests)],dict(ds.styles()['face'],cap_m=.27))

def build(md,frame,tx,ty,elev,ctx,decks,out,vfs,dirs,aid):
    box=roads.tile_bbox(tx,ty)
    profile=PROFILES.get('MD' if mdguides.interior(frame,box) else 'TM' if tmguides.interior(frame,box) else 'UZ' if uzguides.interior(frame,box) else 'TJ' if tjguides.interior(frame,box) else 'KG' if kgguides.interior(frame,box) else 'KZ' if kzguides.interior(frame,box) else 'AZ' if azguides.interior(frame,box) else 'AM' if amguides.interior(frame,box) else russian.tile_country(frame,box))
    if profile is None:return None,{}
    x,y,X,Y=box
    lat,lon,_=frame.enu_to_geodetic((x+X)/2,(y+Y)/2,0.)
    la,lo,_=frame.enu_to_geodetic(np.array([x,X,x,X]),np.array([y,y,Y,Y]),0.)
    if profile.code=='MD':profile=mdguides.profile(profile,lat,lon)
    if profile.code=='UZ':profile=uzguides.profile(profile,lat,lon)
    pav=ctx.pavements(frame,np.c_[lo,la],margin=210)
    idx=ex._near_rows(pav,[(x+X)/2,(y+Y)/2],max(X-x,Y-y)/2+220)
    main=[r for r in (pav[i] for i in idx) if r[1].cls in ('motorway','trunk','primary') and not r[1].link]
    from rugantry import Gantries
    overhead=Gantries(frame,box,elev,pav,decks)
    used=[];frames=[];pics={};mats=[ds.METAL]
    def put(q,d,sp,face,desc):
        name,path,w,h=face
        p=q+np.array([d[1],-d[0]])*(sp.width/2+1.9+w/2)
        if not roads.box_owns(box,*p) or any(np.linalg.norm(p-b)<70 for b in used):return
        if isinstance(desc,tuple) and overhead.add(q,d,lambda room:[face]):
            used.append(p);return
        if ex._on_deck(p,decks,w/2+1) or not ex._clear(p,w/2+.35,ex._outlines(pav)):return
        zg=ex._ground_z(frame,elev,p);zr=ex._ground_z(frame,elev,q)
        if not np.isfinite([zg,zr]).all() or abs(zg-zr)>2.3:return
        if name not in mats:mats.append(name)
        frames.append([*p,zg,zr,*d,w,h,mats.index(name),2.15])
        pics[name]=path;used.append(p)
        log.info('%s guide %s near %.4f %.4f',profile.code,desc,lat,lon)
    pl=None
    if dirs:
        try:pl=towns(md,lat,lon)
        except Exception:log.warning('Regional locality data unavailable',exc_info=True)
    if dirs and (main or (profile.code=='MD' and any(pav[i][1].cls=='secondary' for i in idx))):
        try:
            import uajunction
            for q,d,sp,arms in uajunction.boards(md,frame,tx,ty,[pav[i] for i in idx],profile,pl):
                put(q,d,sp,uajunction.face(arms,out,vfs,profile),'roundabout')
        except Exception:log.warning('%s roundabout data unavailable',profile.code,exc_info=True)
        try:
            for q,d,turn,names,refs,metres in exits(md,frame,box,profile):
                if not (x-35<q[0]<X+35 and y-35<q[1]<Y+35):continue
                near=ex._nearest(q,main)
                if not near or near[0]>10:continue
                sp=near[2]
                v=near[7]*(sp.dir or 1) if sp.oneway else ex._travel(near,d)
                if v@d<.85:continue
                kind='freeway' if sp.cls=='motorway' else 'road'
                put(near[6],v,sp,panel(turn,names,refs,metres,kind,out,vfs,profile),(names,refs,metres))
        except Exception:log.warning('RU exit data unavailable',exc_info=True)
    base=None;faces={}
    if pl is not None:
        try:
            if len(pl.names):
                base,faces=ds.build_tile(md,frame,tx,ty,elev,ctx,decks,False,False,out,vfs,
                                        show_en=False,aid=aid,russian=(pl,profile.style,used,overhead))
        except Exception:log.warning('RU junction data unavailable',exc_info=True)
    if dirs and profile.code=='MD':
        try:mdguides.add(frame,box,elev,[pav[i] for i in idx],put,out,vfs,profile)
        except Exception:log.warning('Moldovan guide data unavailable',exc_info=True)
    if dirs and profile.code=='TM':
        try:tmguides.add(frame,box,elev,[pav[i] for i in idx],put,out,vfs,profile)
        except Exception:log.warning('Turkmen guide data unavailable',exc_info=True)
    if dirs and profile.code=='UZ':
        try:uzguides.add(frame,box,elev,[pav[i] for i in idx],put,out,vfs,profile)
        except Exception:log.warning('Uzbek guide data unavailable',exc_info=True)
    if dirs and profile.code=='TJ':
        try:tjguides.add(frame,box,elev,[pav[i] for i in idx],put,out,vfs)
        except Exception:log.warning('Tajik guide data unavailable',exc_info=True)
    if dirs and profile.code=='KG':
        try:kgguides.add(frame,box,elev,[pav[i] for i in idx],put,out,vfs)
        except Exception:log.warning('Kyrgyz guide data unavailable',exc_info=True)
    if dirs and profile.code=='KZ':
        try:kzguides.add(frame,box,elev,[pav[i] for i in idx],put,out,vfs)
        except Exception:log.warning('Kazakh guide data unavailable',exc_info=True)
    if dirs and profile.code=='AZ':
        try:azguides.add(frame,box,elev,[pav[i] for i in idx],put,out,vfs)
        except Exception:log.warning('Azerbaijani guide data unavailable',exc_info=True)
    if dirs and profile.code=='AM':
        try:amguides.add(frame,box,elev,[pav[i] for i in idx],put,out,vfs)
        except Exception:log.warning('Armenian tourist sign data unavailable',exc_info=True)
    if dirs and profile.code=='GE':
        import gesigns
        gesigns.add(md,frame,tx,ty,box,elev,[pav[i] for i in idx],put,out,vfs)
    if main:
        try:
            for pin,kind in facilities(md,frame,tx,ty,profile):
                if not (x-150<pin[0]<X+150 and y-150<pin[1]<Y+150):continue
                hit=service(pin,main)
                if not hit:continue
                q,d,sp,metres=hit
                if sp.cls=='primary' and (sp.kmh or 0)<70 and kind not in ('fuel','airport'):continue
                if kind not in ('fuel','airport') and (sp.kmh or 0)<70 and sp.cls!='motorway':continue
                # A separate parallel street beside the pin makes highway access ambiguous.
                nearby=[pav[i] for i in ex._near_rows(pav,pin,65) if pav[i][1].cls in
                        ('residential','secondary','tertiary') and not pav[i][1].link]
                other=ex._nearest(pin,nearby)
                if other and other[0]+8 < ex._nearest(pin,main)[0]:continue
                if any(np.linalg.norm(q-b)<175 for b in used):continue
                if profile.code in ('GE','AM','AZ','UZ','TM','MD'):metres=metres.replace(' м',' m')
                put(q,d,sp,icon(kind,metres,out,vfs),kind)
        except Exception:log.warning('RU service data unavailable',exc_info=True)
    if frames:
        p,t,u,m=ds.fast._ef.dirsign_mesh(np.asarray(frames,float),[float(x),float(y),0.])
        base=busstationsign.merge(base,(p,t,u,mats,m))
    return busstationsign.merge(base,overhead.mesh),{**faces,**pics,**overhead.faces}
