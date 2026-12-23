from PIL import Image,ImageDraw,ImageFont
import sys,io,uuid,json,copy
from pathlib import Path
sys.path[:0]=['server']
import ukraine,base64,re,urllib.request
root=Path('textures')
mat=Path('server/ps_assets/materials.json')
data=json.loads(mat.read_bytes())
def face(x,y,w,h,text,bg,fg='white',font='arialbd.ttf',stretch=False):
    if bg:draw.rectangle((x,y,x+w-1,y+h-1),fill=bg)
    if not text:return
    f=ImageFont.truetype(font,110)
    a,b,c,d=f.getbbox(text)
    mask=Image.new('L',(c-a,d-b))
    ImageDraw.Draw(mask).text((-a,-b),text,font=f,fill=255)
    scale=min(w*.87/mask.width,h*.56/mask.height)
    size=(round(w*.87),round(h*.68)) if stretch else (max(1,int(mask.width*scale)),max(1,int(mask.height*scale)))
    mask=mask.resize(size,Image.Resampling.LANCZOS)
    xx=x+(w-mask.width)//2;yy=y+(h-mask.height)//2
    im.paste(fg,(xx,yy,xx+mask.width,yy+mask.height),mask)
shops='АПТЕКА КАВ’ЯРНЯ ОПТИКА ТЕХНІКА ВЗУТТЯ КНИГИ ПЕКАРНЯ КВІТИ ОДЯГ САЛОН ПОСУД ІГРАШКИ СПОРТ КОСМЕТИКА АТЕЛЬЄ ТКАНИНИ ПОДАРУНКИ МЕБЛІ РЕМОНТ ПІЦА КРАМНИЦЯ ДІТЯМ ЗВ’ЯЗОК ЕЛЕКТРОНІКА СУМКИ КАНЦТОВАРИ ГОДИННИКИ ТЕКСТИЛЬ КОНДИТЕРСЬКА ЗАТИШОК ЧАЙ СУПЕРМАРКЕТ ФОТО КУХНІ АКСЕСУАРИ ПАРФУМИ МОДА ТУРИЗМ ПРОДУКТИ КНИГАРНЯ'.split()
titles=['АВТОСЕРВІС ПІТ-СТОП АВТОШИНИ МИЙКА ГАРАЖ КЕРМО МОТОР ДРАЙВ',
'СВІЙ-ДІМ БЕРЕГ МЕБЛІ КВАРТИРИ МАЙСТЕР РЕМОНТ ДАЧА НОВИЙ-ДІМ',
'ЯРМАРОК ВІТАМІНИ МОЛОКО ОСІНЬ САД СВІЖИЙ-СИР ВРОЖАЙ ЯБЛУКО',
'РИТМ МЕЛОДІЯ ДЖАЗ ГОЛОС МУЗИКА ОРКЕСТР РОК-ФЕСТ ПРЕМ’ЄРА',
'МАНДРІВКА ЗА-МІСТО КАРПАТИ ОБРІЙ СТЕЖКА СУПУТНИК ЗОРЯ МОРЕ',
'МЕРЕЖА СИГНАЛ ОНЛАЙН ЛІНІЯ ЦИФРА КРАПКА КОСМОС ПІКСЕЛЬ',
'КАВА ПЕКАРНЯ ПЕРЕРВА ЗАТИШОК МЛИНЦІ ЧАЙНИЙ-ДІМ ОБІД ЗУСТРІЧ',
'КІНОПАРК ДЕНЬ-МІСТА ЦИРК АФІША ПАЛІТРА СЕЗОН АРЕНА СЦЕНА']
slogans=['ДІАГНОСТИКА І РЕМОНТ','УСЕ ДЛЯ ДОМУ','СВІЖІ ПРОДУКТИ','ЖИВА МУЗИКА','ЧАС ВІДПОЧИТИ','ШВИДКИЙ ІНТЕРНЕТ','СМАЧНО Й ЗАТИШНО','КВИТКИ В КАСАХ']
for src,dst in ukraine.ATLAS.items():
 im=Image.open(root/(src+'.color.png')).convert('RGB')
 draw=ImageDraw.Draw(im)
 if src=='bne_arcade':
    for i,title in enumerate(shops):
        x=i%4*512;y=i//4*128
        color=im.getpixel((x+32,y+23))
        face(x,y,512,128,('+ ' if i==0 else '')+title,color,'#164a4a' if sum(color)>520 else 'white','georgiab.ttf' if i%4==1 else 'arialbd.ttf')
        draw.line((x+18,y+111,x+493,y+111),fill='#ebd69a',width=3)
 if src=='bne_business':
    for i,title in enumerate('МАГАЗИН АПТЕКА ПЕКАРНЯ КАФЕ КВІТИ ГАЛЕРЕЯ ОПТИКА КВАРТАЛ'.split()):
        face(i%4*512,1024+i//4*512,512,512,title,'white','#121517',stretch=True)
 if src=='bne_ps5_shops':
    for i,(title,slogan,color) in enumerate([('МАРКЕТ','8 – 22','#a6312c'),('+  АПТЕКА','24 ГОДИНИ','#116754'),('ПЕКАРНЯ','СВІЖИЙ ХЛІБ','#834120'),('КВІТИ','БУКЕТИ','#444c6c')]):
        y=i*512
        face(0,y,512,117,title,color)
        face(512,y,512,117,slogan,color)
        face(194,y+223,94,56,'ВХІД','#faf3db',color)
 if src=='bne_street':
    for i in range(128):
        x=i%8*512;y=i//8*256;row=i//8%8
        bg=('#232e44','#14365b','#4b202e','#154244','#1e2535','#441c46','#563d22','#67222f')[(row+i%8)%8]
        pad=0 if i%2 else 217
        fg='white'
        if i>=64:bg,fg='#fff7e2',bg
        face(x+pad,y,295,110,titles[row].split()[i%8].replace('-',' ') if i%8!=1 or row!=0 else 'ПІТ-СТОП',bg,fg)
        face(x+pad,y+110,295,63,slogans[row],bg,fg)
        face(x+pad,y+173,295,83,['ЩОДНЯ','У ВАШОМУ МІСТІ','ВІДЧИНЕНО','У СУБОТУ','З РОДИНОЮ','ДОЛУЧАЙСЯ','ЗАВІТАЙТЕ','У НЕДІЛЮ'][row],fg,bg)
 if src=='bne_ru_addresses':
    for i in range(4):
        x=i%2*1024;y=i//2*1024
        bg=im.getpixel((x+40,y+40));fg=im.getpixel((x+945,y+711))
        for j,ch in enumerate("ІЎ'ЇЄҐ"):
            face(x+j*128,y+768,128,128,ch,bg,fg)
 if src=='bne_ru_lettering':
    for i,(title,col) in enumerate([('Ш К О Л А','#264875'),('ВЕКТОР   АЗС','#ba2822'),('ДНІПРО   ПАЛЬНЕ','#15558c'),('А-95','#33434a')]):
        face(0,i*256,1024,256,title,col)
 if src=='bne_ru_traffic':
    for i,code in enumerate('1.19 1.24 1.1 1.2 1.3.1 1.3.2 2.1 2.2 3.21 4.10 4.14 5.5 5.38.1 5.38.2'.split()):
        path=Path('.runtime/pdr'+code+'.svg')
        if not path.exists():
            urllib.request.urlretrieve('https://green-way.com.ua/storage/app/media/books/pdd-ukr/znaki/'+code+'.svg',path)
        raw=base64.b64decode(re.search('base64,([^"]+)',path.read_text())[1])
        image=Image.open(io.BytesIO(raw)).convert('RGBA').resize((494,494),Image.Resampling.LANCZOS)
        x=i%4*512;y=i//4*512
        draw.rectangle((x,y,x+511,y+511),'white')
        im.paste(image,(x+9,y+9),image)
 if src=='bne_border':
    for i,(country,bilingual,check) in enumerate(ukraine.NEIGHBOURS.values(),1):
        y=i*256
        face(0,y,1024,128,'УКРАЇНА  •  '+country,'#144a87')
        face(0,y+128,1024,128,bilingual,'#144a87','#ffdf69')
        face(1024,y,1024,128,'ПРИКОРДОННИЙ КОНТРОЛЬ','#144a87')
        face(1024,y+128,1024,128,check,'#144a87','#ffdf69')
 if src=='bne_estate':
    for i,title in enumerate(['ПРОДУКТИ','КАВА','КВІТИ','ПРЕСА']):
        face(1024,1024+128*i,1024,128,title,['#207867','#803c28','#ae4566','#20588a'][i])
    face(1024,1792,1024,256,'ВІДХОДИ','#d7d4c9','#264337')
 name=dst+'.color.png'
 im.save(root/name)
 obj=copy.deepcopy(data[src])
 obj.update(name=dst,mapTo=dst,persistentId=str(uuid.uuid5(uuid.NAMESPACE_URL,dst)))
 obj['Stages'][0]['baseColorMap']=obj['Stages'][0]['baseColorMap'].replace(src,dst)
 data[dst]=obj
 print(dst)
mat.write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n','utf8')
