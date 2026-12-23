"""Belarus localization. Shared geometry keeps its atlas coordinates."""
import math

CENTRES=((53.904,27.557,2.65),(53.679,23.83,1.55),(52.093,23.69,1.6),
         (55.194,30.205,1.35),(52.425,31.01,1.45),(53.894,30.332,1.3),
         (53.22,26.69,.85),(55.486,28.77,1.0),(53.599,25.824,.8),
         (53.133,26.015,.8),(53.891,25.305,.9),(52.115,26.103,.95))
HUBS=tuple((a,b,22 if i==0 else 10) for i,(a,b,_) in enumerate(CENTRES[:6]))
def historic(lat,lon,year,floors):
    if not 2<=floors<=7 or (year and year>=1965):return 0
    for i,(a,b,r) in enumerate(CENTRES):
        d=math.hypot(lat-a,(lon-b)*math.cos(math.radians(a)))*111
        if d<r:
            # Upper Town and western market centres favour gabled street fronts.
            if i==0 and d>.75 and floors<4 and not year:return 0
            return 3 if floors<=4 and (i or d<.75) else 4
    return 0

ATLAS={'bne_'+x:'bne_by_'+x.removeprefix('ru_') for x in
       ('arcade','business','ps5_shops','street','ru_addresses','ru_lettering','ru_traffic','border','estate')}
def local_mesh(mesh,atlas=ATLAS):
    if mesh is None:return None
    names=[atlas.get(n,n) for n in mesh[4]]
    return (*mesh[:4],names,mesh[5],*(local_mesh(m,atlas) for m in mesh[6:]))

def local_buildings(bld,atlas=ATLAS):
    if not bld:return bld
    meshes,boxes,col=bld
    return [local_mesh(m,atlas) for m in meshes],boxes,col

TOWNS=dict(pair.split(':') for pair in (
 'МИНСК:МІНСК БРЕСТ:БРЭСТ ГОМЕЛЬ:ГОМЕЛЬ ГРОДНО:ГРОДНА МОГИЛЁВ:МАГІЛЁЎ МОГИЛЕВ:МАГІЛЁЎ '
 'ВИТЕБСК:ВІЦЕБСК БОБРУЙСК:БАБРУЙСК БАРАНОВИЧИ:БАРАНАВІЧЫ БОРИСОВ:БАРЫСАЎ ПИНСК:ПІНСК '
 'ЛИДА:ЛІДА ОРША:ОРША МОЗЫРЬ:МАЗЫР ПОЛОЦК:ПОЛАЦК НОВОПОЛОЦК:НАВАПОЛАЦК СОЛИГОРСК:САЛІГОРСК '
 'МОЛОДЕЧНО:МАЛАДЗЕЧНА ЖОДИНО:ЖОДЗІНА ЖЛОБИН:ЖЛОБІН КОБРИН:КОБРЫН СЛУЦК:СЛУЦК РЕЧИЦА:РЭЧЫЦА '
 'НЕСВИЖ:НЯСВІЖ МИР:МІР СМОРГОНЬ:СМАРГОНЬ ДЗЕРЖИНСК:ДЗЯРЖЫНСК ЗАСЛАВЛЬ:ЗАСЛАЎЕ '
 'СМОЛЕВИЧИ:СМАЛЯВІЧЫ БЕРЕЗИНО:БЕРАЗІНО НОВОГРУДОК:НАВАГРУДАК ВОЛКОВЫСК:ВАЎКАВЫСК '
 'СЛОНИМ:СЛОНІМ ЛОГОЙСК:ЛАГОЙСК ФАНИПОЛЬ:ФАНІПАЛЬ МЯДЕЛЬ:МЯДЗЕЛ ВИЛЕЙКА:ВІЛЕЙКА '
 'ВИЛЬНЮС:ВІЛЬНЮС МОСКВА:МАСКВА ВАРШАВА:ВАРШАВА КИЕВ:КІЕЎ РИГА:РЫГА СМОЛЕНСК:СМАЛЕНСК').split())
def town(label):
    name=str(label).strip().upper()
    return TOWNS.get(name,name)

TYPES={'УЛИЦА':'ВУЛ.','ВУЛІЦА':'ВУЛ.','УЛ.':'ВУЛ.','ПРОСПЕКТ':'ПР-Т','ПРАСПЕКТ':'ПР-Т',
       'ПЕРЕУЛОК':'ЗАВ.','ЗАВУЛАК':'ЗАВ.','ПРОЕЗД':'ПР-Д','ПРАЕЗД':'ПР-Д',
       'ПЛОЩАДЬ':'ПЛ.','ПЛОШЧА':'ПЛ.','НАБЕРЕЖНАЯ':'НАБ.','НАБЯРЭЖНАЯ':'НАБ.',
       'ШОССЕ':'ШАСЭ','БУЛЬВАР':'Б-Р'}
WORDS={'НЕЗАВИСИМОСТИ':'НЕЗАЛЕЖНАСЦІ','ПОБЕДИТЕЛЕЙ':'ПЕРАМОЖЦАЎ','ПОБЕДЫ':'ПЕРАМОГІ',
       'ЛЕНИНА':'ЛЕНІНА','СОВЕТСКАЯ':'САВЕЦКАЯ','МОСКОВСКАЯ':'МАСКОЎСКАЯ','ЦЕНТРАЛЬНАЯ':'ЦЭНТРАЛЬНАЯ',
       'ОКТЯБРЬСКАЯ':'КАСТРЫЧНІЦКАЯ','КИРОВА':'КІРАВА','СТАЛИНА':'СТАЛІНА','САДОВАЯ':'САДОВАЯ',
       'КОМСОМОЛЬСКАЯ':'КАМСАМОЛЬСКАЯ','ЗЕЛЁНАЯ':'ЗЯЛЁНАЯ','ПУШКИНА':'ПУШКІНА',
       'ПЕРВОМАЙСКАЯ':'ПЕРШАМАЙСКАЯ','МИРА':'МІРУ','СВОБОДЫ':'СВАБОДЫ','ШКОЛЬНАЯ':'ШКОЛЬНАЯ',
       'НЕМІГА':'НЯМІГА','НЕМИГА':'НЯМІГА','КАЛИНИНА':'КАЛІНІНА','МОЛОДЁЖНАЯ':'МАЛАДЗЁЖНАЯ',
       'ЯКУБА КОЛАСА':'ЯКУБА КОЛАСА','ЯНКИ КУПАЛЫ':'ЯНКІ КУПАЛЫ','БОГДАНОВИЧА':'БАГДАНОВІЧА',
       'КРАСНАЯ':'ЧЫРВОНАЯ','ПАРТИЗАНСКИЙ':'ПАРТЫЗАНСКІ','МАШЕРОВА':'МАШЭРАВА'}
def street(text):
    words=str(text or '').upper().replace('’',"'").replace('–','-').split()
    if not words:return ''
    prefix=''
    for i in (0,-1):
        if words[i] in TYPES:
            prefix=TYPES[words.pop(i)]
            break
    name=' '.join(words)
    return (prefix+' '+WORDS.get(name,name)).strip() if name else ''
