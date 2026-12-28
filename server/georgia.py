"""Georgian profiles, bilingual labels and DDS direction boards."""
import re,hashlib,json
from pathlib import Path
from functools import lru_cache

HUBS=((41.72,44.8,17),(41.64,41.64,8),(42.26,42.7,7),(41.55,45.,5))
CENTRES=((41.692,44.807,1.6),(41.65,41.64,1.1),(42.27,42.705,1.2))
ATLAS={'bne_'+x:'bne_ge_'+x.removeprefix('ru_') for x in
       ('ru_traffic','arcade','business','ps5_shops','street','ru_addresses','ru_lettering','estate')}
def zone(y,x):
    if 41.55<y<41.88 and 44.57<x<45.02:return 'GE_Tbilisi'
    if y>42.61 or (y>42.29 and x>44.28) or (y<41.71 and 42.3<x<43.96):return 'GE_Highland'
    if x<41.88 and y<41.95:return 'GE_Adjara'
    if x<43.55:return 'GE_West'
    return 'GE_East'

KA='აბგდევზთიკლმნოპჟრსტუფქღყშჩცძწჭხჯჰ'
GLYPHS=(' '+KA+'0123456789-./_', ' ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-./_')
ROMAN=dict(zip(KA,"a b g d e v z t i k l m n o p zh r s t u p k gh q sh ch ts dz ts ch kh j h".split()))
EN={'აეროპორტი':'Airport','სადგური':'Railway station','ავტოსადგური':'Bus station',
    'სტადიონი':'Stadium','საავადმყოფო':'Hospital','პორტი':'Port','ცენტრი':'Centre',
    'თბილისი':'Tbilisi','ბათუმი':'Batumi','ქუთაისი':'Kutaisi','ფოთი':'Poti','გორი':'Gori',
    'სიღნაღი':'Sighnaghi','რუსთავი':'Rustavi','ზუგდიდი':'Zugdidi','მესტია':'Mestia',
    'თელავი':'Telavi','ქობულეთი':'Kobuleti','მცხეთა':'Mtskheta','სტეფანწმინდა':'Stepantsminda',
    'ბორჯომი':'Borjomi','ბაკურიანი':'Bakuriani','გუდაური':'Gudauri','სენაკი':'Senaki',
    'ახალციხე':'Akhaltsikhe','ხაშური':'Khashuri','სამტრედია':'Samtredia','სარფი':'Sarpi',
    'ჭიათურა':'Chiatura','ოზურგეთი':'Ozurgeti','ზესტაფონი':'Zestafoni','ლანჩხუთი':'Lanchkhuti',
    'ლაგოდეხი':'Lagodekhi','წნორი':'Tsnori','საგარეჯო':'Sagarejo','მარნეული':'Marneuli',
    'ხონი':'Khoni','კასპი':'Kaspi','ახალქალაქი':'Akhalkalaki','ხობი':'Khobi','ყაზბეგი':'Kazbegi',
    'სოხუმი':'Sokhumi','ერევანი':'Yerevan','ბაქო':'Baku','ტრაბზონი':'Trabzon'}
LOCAL={v.lower():k for k,v in EN.items()}
def town(raw):
    s=' '.join(str(raw or '').lower().split())
    for part in re.split(r'[/;|()]',s):
        t=part.strip()
        if re.fullmatch('[ა-ჰ][ა-ჰ 0-9.-]{0,47}',t):return t
    return LOCAL.get(s,'')
def latin(s):
    if s in EN:return EN[s]
    return ''.join(ROMAN.get(c,c) for c in s).title()
def entry_lines(name,local):
    for source in (name,local):
        ka=town(source)
        if not ka:
            pieces=re.findall('[ა-ჰ]+',str(source).lower())
            if pieces:ka=' '.join(pieces)
        if ka:return [ka,latin(ka)]

def street(raw):
    s=town(raw)
    return s.replace(' ქუჩა',' ქ.').replace(' გამზირი',' გამზ.').replace(' მოედანი',' მოედ.')
def route(text,network=''):
    net=str(network or '').strip().lower().replace('ს','s').replace('შ','sh').upper()
    if re.match('^[A-Z]{2}:',net) and not net.startswith('GE:'):return ''
    s=re.sub(r'[\s–—-]','',str(text).lower())
    if s.isdigit():
        s={'GE:S':'s','GE:SH':'sh','GE:INTERNATIONAL':'s',
           'GE:SECONDARY':'sh','E-ROAD':'e','E_ROAD':'e','EUR:E':'e'}.get(net,'')+s
    hit=re.fullmatch('(ს|შ|s|sh|e)([0-9]{1,3})',s)
    if not hit:return ''
    prefix,n=hit.groups();n=int(n)
    if prefix=='e':
        if n==1 and (s=='e001' or net in ('E-ROAD','E_ROAD','EUR:E')):return 'E001'
        return 'E'+str(n) if n in (60,70,97,117,691,692) else ''
    if prefix in ('ს','s'):return 'ს'+str(n) if 1<=n<=13 else ''
    return 'შ'+str(n) if n else ''
def routes(raw,network=''):
    if raw is None:return []
    if not isinstance(raw,(list,tuple,set)):raw=[raw]
    found={r for item in raw for token in re.split(r'[,;/|]',str(item)) if (r:=route(token,network))}
    return sorted(found,key=lambda r:(shield(r),r))

def shield(ref):
    if ref:return (2,'e') if ref.startswith('E') else (0,'ge') if ref.startswith('ს') else (1,'sh')

@lru_cache(96)
def font(size):
    from PIL import ImageFont
    return ImageFont.truetype('segoeuib.ttf',size)
def text(g,xy,s,w,h,color='white'):
    f=font(h)
    if f.getlength(s)>w:f=font(max(9,int(h*w/f.getlength(s))))
    g.text(xy,s,color,font=f,anchor='mm')
def pair(g,x,y,name,w,h,color='white',english=''):
    text(g,(x,y-h*.24),name,w,int(h*.47),color)
    text(g,(x,y+h*.27),english or latin(name),w,int(h*.37),color)
def board(out,vfs,style,kind,rows):
    from PIL import Image,ImageDraw
    import numpy as np,imagery
    lines=[(int(turn),refs if i==0 else [],name,en,dist if style.get('tj') or style.get('kz') or style.get('kg') else dist.replace(' м',' m'))
           for turn,refs,dests in rows for i,(name,en,dist) in enumerate(dests)]
    if style.get('md'):
        import mdguides
        east=style.get('east')
        lines=[(t,r,mdguides.local(n,east),en,d.replace(' km',' км').replace(' m',' м') if east else d) for t,r,n,en,d in lines]
    regional_pair=pair
    if style.get('md'):regional_pair=mdguides.pair
    if style.get('am'):
        import amguides
        regional_pair=amguides.pair
    if style.get('az'):
        import azguides
        regional_pair=azguides.pair
    if style.get('kz'):
        import kzguides
        regional_pair=kzguides.pair
    if style.get('kg'):
        import kgguides
        regional_pair=kgguides.pair
    if style.get('tj'):
        import tjguides
        regional_pair=tjguides.pair
    if style.get('uz'):
        import uzguides
        regional_pair=uzguides.local_pair if style.get('kaa') else uzguides.pair
    if style.get('tm'):
        import tmguides
        regional_pair=tmguides.pair
    key=('bne_dir_md_' if style.get('md') else 'bne_dir_tm_' if style.get('tm') else 'bne_dir_kaa_' if style.get('kaa') else 'bne_dir_uz_' if style.get('uz') else 'bne_dir_tj_' if style.get('tj') else 'bne_dir_kg_' if style.get('kg') else 'bne_dir_kz_' if style.get('kz') else 'bne_dir_az_' if style.get('az') else 'bne_dir_am_' if style.get('am') else 'bne_dir_ge_')+hashlib.sha1(json.dumps([kind,lines,mdguides.SHIELD_REV if style.get('md') else 2]).encode()).hexdigest()[:15]
    path=Path(out)/(key+'.dds')
    h=220*len(lines)+32
    if not path.exists():
        colors=style['board'][kind];ink=tuple(colors['ink'])
        im=Image.new('RGB',(1024,h),tuple(colors['bg']));g=ImageDraw.Draw(im)
        g.rounded_rectangle((7,7,1016,h-8),25,outline=ink,width=9)
        for i,(turn,refs,name,en,dist) in enumerate(lines):
            y=126+220*i
            if i:g.line((24,y-110,1000,y-110),ink,3)
            text(g,(87,y),{-1:'←',0:'↑',1:'→'}.get(turn,'↑'),115,122,ink)
            a=370 if refs else 154
            if style.get('md'):
                a=mdguides.route_column(g,y,refs,style)
            elif (style.get('kg') or style.get('tj') or style.get('uz') or style.get('tm')) and len(refs)==3:
                for j,(mark,ref) in enumerate(refs):
                    cy=y+(j-1)*65
                    g.rounded_rectangle((162,cy-29,348,cy+29),8,tuple(style['plates'][mark][1]),'white',4)
                    text(g,(255,cy-2),ref,162,45)
            else:
                for j,(mark,ref) in enumerate(refs[:2]):
                    cy=y+(j*96-48 if len(refs)>1 else 0)
                    col=style['plates'][mark][1]
                    if kind=='freeway' and mark=='ge':col=style['plates']['e'][1]
                    g.rounded_rectangle((160,cy-43,350,cy+43),10,tuple(col),'white',5)
                    text(g,(255,cy-3),ref,164,60)
            b=828 if dist else 991
            if name:regional_pair(g,(a+b)//2,y,name,b-a,175,ink,en)
            if dist:text(g,(915,y),dist,152,64,ink)
        im=im.resize((1024,2**round(np.log2(h))),Image.Resampling.LANCZOS)
        imagery.write_dds(str(path),np.asarray(im))
    return key,vfs+'/'+path.name,4.45,h*4.45/1024
