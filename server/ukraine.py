"""Country-specific names, road references and regional building profiles."""
import math,re,json
from pathlib import Path
import belarus

ATLAS={k:v.replace('bne_by_','bne_ua_') for k,v in belarus.ATLAS.items()}
FOLK='bne_ua_folk'
def rect(x,y,w,h):
    return [((x+4+a*(w-8))/1024,1-(y+4+b*(h-8))/1024) for a,b in ((0,1),(1,1),(1,0),(0,0))]
ART=[rect(i%2*512,i//2*256,512,256) for i in range(4)]
ART.extend([rect(0,512,1024,128),rect(0,640,1024,128),rect(0,768,1024,256)])

CENTRES=((50.451,30.522,2.5),(49.842,24.031,1.7),(46.485,30.738,2.1),
         (48.292,25.935,1.2),(48.622,22.3,.9),(49.55,25.59,1.05),
         (49.589,34.553,1.1),(48.922,24.711,1.1),(49.994,36.23,1.7))
HUBS=tuple((a,b,19 if i==0 else 10) for i,(a,b,_) in enumerate(CENTRES))+((48.46,35.05,13),(47.84,35.14,11),(48.01,37.8,13))
def historic(lat,lon,year,floors):
    if not 2<=floors<=6 or (year and year>=1955):return 0
    for i,(a,b,r) in enumerate(CENTRES):
        if math.hypot(lat-a,(lon-b)*math.cos(math.radians(a)))*111<r:
            if i==2:return 6 if floors<=4 else 0
            return 5 if i in (1,3,4,7) else 7
    return 0

def zone(y,x):
    if x<25.7 and y<49.55:return 'Carpathians'
    if y<47.65:return 'BlackSea'
    if 47.95<=y<=49.35 and 33.65<=x<=35.65:return 'Petrykivka'
    if 48.0<=y<=49.75 and 25.7<=x<=29.7:return 'Podillia'
    if y>=50.8 and x<=33.8:return 'Polissia'
    return 'Dnipro'

TOWNS=dict(pair.split(':') for pair in (
    'КИЕВ:КИЇВ ХАРЬКОВ:ХАРКІВ ЛЬВОВ:ЛЬВІВ ОДЕССА:ОДЕСА ДНЕПР:ДНІПРО ДНЕПРОПЕТРОВСК:ДНІПРО '
    'УЖГОРОД:УЖГОРОД ЗАПОРОЖЬЕ:ЗАПОРІЖЖЯ ЧЕРНИГОВ:ЧЕРНІГІВ СУМЫ:СУМИ НИКОЛАЕВ:МИКОЛАЇВ '
    'ЖИТОМИР:ЖИТОМИР ЛУЦК:ЛУЦЬК ВИННИЦА:ВІННИЦЯ ЧЕРКАССЫ:ЧЕРКАСИ ТЕРНОПОЛЬ:ТЕРНОПІЛЬ '
    'ДОНЕЦК:ДОНЕЦЬК ЛУГАНСК:ЛУГАНСЬК БОРИСПОЛЬ:БОРИСПІЛЬ РОВНО:РІВНЕ ЧЕРНОВЦЫ:ЧЕРНІВЦІ '
    'КРОПИВНИЦКИЙ:КРОПИВНИЦЬКИЙ ИВАНО-ФРАНКОВСК:ІВАНО-ФРАНКІВСЬК ХМЕЛЬНИЦКИЙ:ХМЕЛЬНИЦЬКИЙ '
    'АЭРОПОРТ:АЕРОПОРТ ЦЕНТР:ЦЕНТР ВАРШАВА:ВАРШАВА КИШИНЕВ:КИШИНІВ').split())
def town(text):
    s=' '.join(str(text or '').upper().replace('’',"'").split())
    if re.search(r'\bА[ЕЭ]РОПОРТ\b',s):return 'АЕРОПОРТ'
    s=TOWNS.get(s,s)
    if not re.fullmatch("[А-ЩЬЮЯЄІЇҐ .'-]+",s) or re.search(r'(СКИЙ|СКАЯ|ОЕ|ОВО|АЯ)\b',s):return ''
    return s
def street(label):
    words=str(label or '').upper().replace('’',"'").replace('–','-').split()
    prefix=''
    types={'ВУЛИЦЯ':'ВУЛ.','УЛИЦА':'ВУЛ.','УЛ.':'ВУЛ.','ПРОСПЕКТ':'ПР-Т','ПРОВУЛОК':'ПРОВ.',
           'ПЛОЩА':'ПЛ.','БУЛЬВАР':'Б-Р','НАБЕРЕЖНА':'НАБ.','ШОСЕ':'Ш.'}
    for i in (0,-1):
        if words and words[i] in types:
            prefix=types[words.pop(i)]
            break
    s=' '.join(words)
    s={'ЦЕНТРАЛЬНАЯ':'ЦЕНТРАЛЬНА','САДОВАЯ':'САДОВА','МИРА':'МИРУ','НЕЗАВИСИМОСТИ':'НЕЗАЛЕЖНОСТІ'}.get(s,s)
    return (prefix+' '+s).strip() if s and not re.search(r'[ЁЪЫЭЎ]|(АЯ|СКИЙ|ОЕ)\b',s) else ''

# Ukrainian Cabinet resolution 1318, annex. Don't turn numeric IDs into shields.
ROUTES=frozenset(json.loads((Path(__file__).parent/'data/ua_routes.json').read_bytes()))
EUROPE=set('38 40 50 58 81 85 87 95 101 105 373 381 391 471 573 581 583 584'.split())
def route(text,network=''):
    net=str(network or '').upper()
    if re.match('^[A-Z]{2}:',net) and not net.startswith('UA:'):return ''
    s=re.sub(r'[\s–—-]','',str(text).upper()).translate(str.maketrans('MHNPRTЕ','МННРРТE'))
    if s.startswith('E') and s[1:] in EUROPE:return 'E '+s[1:]
    if re.fullmatch('Т[0-9]{4}',s):ref='Т-'+s[1:3]+'-'+s[3:]
    elif re.fullmatch('[МНР][0-9]{1,2}',s):ref=f'{s[0]}-{int(s[1:]):02}'
    else:return ''
    return ref if ref in ROUTES else ''
def shield(ref):
    if ref:return (2,'e') if ref.startswith('E') else (0,'ua_red') if ref[0] in 'МН' else (1,'ua_blue')

NEIGHBOURS={
    'PL':('ПОЛЬЩА','UKRAINA • POLSKA','KONTROLA GRANICZNA'),
    'SK':('СЛОВАЧЧИНА','UKRAJINA • SLOVENSKO','HRANIČNÁ KONTROLA'),
    'HU':('УГОРЩИНА','UKRAJNA • MAGYARORSZÁG','HATÁRELLENŐRZÉS'),
    'RO':('РУМУНІЯ','UCRAINA • ROMÂNIA','CONTROL DE FRONTIERĂ'),
    'MD':('МОЛДОВА','UCRAINA • MOLDOVA','CONTROL DE FRONTIERĂ'),
    'BY':('БІЛОРУСЬ','УКРАІНА • БЕЛАРУСЬ','ПАМЕЖНЫ КАНТРОЛЬ'),
    'RU':('РОСІЯ','УКРАИНА • РОССИЯ','ПОГРАНИЧНЫЙ КОНТРОЛЬ')}
