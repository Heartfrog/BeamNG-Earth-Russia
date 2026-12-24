"""Armenian guide boards, route families and mapped heritage approaches."""
import re,json,hashlib,math
from pathlib import Path
import numpy as np
import armenia,russian,georgia,exitsigns as ex
DATA=json.loads((Path(__file__).parent/'data/am_guides.json').read_bytes())
LATIN={**DATA['towns'],**{hy:en for _,_,hy,en in DATA['sites'] if en},
       'Օդանավակայան':'Airport','Կայարան':'Station','Ավտոկայան':'Bus station','Մարզադաշտ':'Stadium',
       'Հիվանդանոց':'Hospital','Նավահանգիստ':'Port','Թբիլիսի':'Tbilisi','Իրան':'Iran','Վրաստան':'Georgia',
       'Զվարթնոց':'Zvartnots','Երևան':'Yerevan','Էջմիածին':'Etchmiadzin','Նորավանք':'Noravank'}
def norm(s):return str(s).strip().casefold().replace('եւ','և').replace('եվ','և')
NAMES={norm(v):k for k,v in LATIN.items()}
NAMES.update({norm(s):s for s in LATIN})
NAMES.update({'yerevan':'Երևան','erevan':'Երևան','ереван':'Երևան','гюмри':'Գյումրի'})
LETTERS=dict(zip('աբգդեզէըթժիլխծկհձղճմյնշոչպջռսվտրցւփքօֆև',
             'a b g d e z e y t zh i l kh ts k h dz gh ch m y n sh o ch p j r s v t r ts v p k o f ev'.split()))

def interior(frame,box):
    if frame is None:return False
    x,y,X,Y=box
    lat,lon,_=frame.enu_to_geodetic((x+X)*.5,(y+Y)*.5,0.)
    if not armenia.zone(float(lat),float(lon)):return False
    la,lo,_=frame.enu_to_geodetic(np.tile([x,(x+X)*.5,X],3),np.repeat([y,(y+Y)*.5,Y],3),0.)
    return all(c=='AM' for c in russian.borders().codes_at(np.column_stack((la,lo))))

def town(raw):
    s=str(raw or '').strip()
    for part in re.split(r'[|/;]',s):
        key=norm(part)
        if key in NAMES:return NAMES[key]
        if re.fullmatch(r'[ա-ֆև ֊.,()0-9–-]+',key) and re.search('[ա-ֆև]',key):
            return ' '.join(w[:1].upper()+w[1:] for w in key.split())
    return ''

def latin(name):
    if name in LATIN:return LATIN[name]
    def word(w):
        w=norm(w).replace('ու','u')
        if w.startswith('ե'):w='ye'+w[1:]
        if w.startswith('ո'):w='vo'+w[1:]
        return ''.join(LETTERS.get(c,c) for c in w).capitalize()
    return ' '.join(word(w) for w in name.split())

def pair(g,x,y,name,w,h,color='white',english=''):
    name=town(name) or name
    georgia.text(g,(x,y-h*.24),name,w,int(h*.45),color)
    georgia.text(g,(x,y+h*.27),english or latin(name),w,int(h*.37),color)

def route(text,network=''):
    net=str(network or '').upper().strip()
    if re.match('[A-Z]{2}:',net) and not net.startswith('AM:'):return ''
    s=re.sub(r'[\s֊–—-]','',str(text).upper())
    if s.isdigit():
        s={'AM:M':'M','AM:Մ':'M','AM:INTERSTATE':'M','AM:H':'H','AM:Հ':'H',
           'AM:REPUBLICAN':'H','E-ROAD':'E','E_ROAD':'E','AH':'AH','ASIANHIGHWAY':'AH'}.get(net,'')+s
    hit=re.fullmatch(r'(AH|[MՄHՀE])([0-9]{1,3})',s)
    if not hit:return ''
    family,num=hit.groups();n=int(num)
    if family in ('Մ','M'):return 'Մ-'+str(n) if 1<=n<=17 else ''
    if family in ('Հ','H'):return 'Հ-'+str(n) if 1<=n<=85 else ''
    if family=='AH':return 'AH'+str(n) if n in (81,82) else ''
    if n in (1,2) and (len(num)==3 or net in ('E-ROAD','E_ROAD')):return f'E{n:03d}'
    return 'E'+str(n) if n in (117,691) else ''

def routes(raw,network=''):
    if not isinstance(raw,(list,tuple,set)):raw=[raw]
    refs={r for s in raw for part in re.split('[,;/|]',str(s)) if (r:=route(part,network))}
    return sorted(refs,key=lambda r:(shield(r),r))
def shield(r):
    if r:return {'Մ':(0,'am_m'),'Հ':(1,'am_h'),'E':(2,'e'),'A':(3,'ah')}.get(r[0])

def face(out,vfs,hy,en,height=0):
    from PIL import Image,ImageDraw
    import imagery
    key='bne_dir_am_site_'+hashlib.sha1(f'{hy}|{en}|{height}|1'.encode()).hexdigest()[:16]
    path=Path(out)/(key+'.dds')
    if not path.exists():
        bg='#175599' if height else '#784025'
        im=Image.new('RGB',(1024,512),bg);d=ImageDraw.Draw(im)
        d.rounded_rectangle((11,11,1012,500),26,outline='white',width=10)
        if height:
            d.polygon([(58,406),(155,272),(201,327),(274,202),(418,406)],'white')
            d.polygon([(207,406),(263,304),(287,332),(310,319),(376,406)],bg)
            pair(d,512,126,hy,902,182,english=en)
            georgia.text(d,(703,334),str(height)+' m',510,118)
        else:
            d.line((177,85,177,144),'white',12);d.line((154,104,200,104),'white',12)
            d.polygon([(105,200),(177,131),(249,200)],'white')
            d.rectangle((127,211,227,287),'white')
            d.polygon([(57,319),(177,248),(297,319),(297,407),(57,407)],'white')
            d.rounded_rectangle((154,321,200,426),22,fill=bg)
            for x in (97,257):d.line((x,331,x,365),bg,12)
            pair(d,646,243,hy,678,241,english=en)
        imagery.write_dds(str(path),np.asarray(im))
    w=3.5 if height else 3.25
    return key,vfs+'/'+path.name,w,w/2

def add(frame,box,elev,pav,put,out,vfs):
    import gesigns
    streets=[p for p in pav if p[1].cls in ('trunk','primary','secondary','tertiary','unclassified')
             and not p[1].link and not getattr(p[1],'tunnel',False) and not getattr(p[1],'bridge',False)]
    if not streets:return
    for q,d,sp,hy,en,h in gesigns.summits(frame,box,elev,streets,DATA['passes']):
        put(q,d,sp,face(out,vfs,hy,en,h),'pass')
    x,y,X,Y=box
    lat,lon,_=frame.enu_to_geodetic((x+X)/2,(y+Y)/2,0.)
    for la,lo,hy,en in DATA['sites']:
        if abs(la-lat)*110000>Y-y+280 or abs(lo-lon)*81000>X-x+280:continue
        p=np.array(frame.geodetic_to_enu(la,lo,0.)[:2])
        hit=ex._nearest(p,streets)
        if not hit or hit[0]>155:continue
        dist,_,sp,line,i,t,_,_=hit
        lengths=np.linalg.norm(np.diff(line[:,:2],axis=0),axis=1)
        pos=lengths[:i].sum()+t*lengths[i]
        for sense in ((sp.dir or 1,) if sp.oneway else (1,-1)):
            target=pos-sense*55
            if not 0<=target<=lengths.sum():continue
            q,d,_=ex._station(line,target)
            if (p-q[:2])@(d*sense)<10:continue
            # Informational marker only. A nearby point does not establish a turn.
            put(q[:2],d*sense,sp,face(out,vfs,hy,en),'monastery')
