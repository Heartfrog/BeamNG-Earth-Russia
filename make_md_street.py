"""Generate the low-poly street kit's padded atlas, including all Moldovan lettering."""
from pathlib import Path
import json,math,uuid
import numpy as np
from PIL import Image,ImageDraw,ImageFont

NAME='bne_md_street'
# Reuse the existing neutral concrete, glazing, shelves, timber and tint swatches.
atlas=Image.open('textures/bne_kz_street.color.png').convert('RGB')
base=atlas
atlas=Image.new('RGB',(2048,4096))
atlas.paste(base)
rng=np.random.default_rng(1010)
gold='#ffc756';cream='#fff1cd';red='#ac2830';ink='#14334b'
def canvas(bg):
    global tile,d
    tile=Image.new('RGB',(1024,512),bg)
    d=ImageDraw.Draw(tile)
def save(i,mosaic=False):
    a=np.asarray(tile.resize((496,240),Image.Resampling.LANCZOS))
    if mosaic:
        y,x=np.indices(a.shape[:2]);s=6
        a=a[np.minimum(239,y//s*s+3),np.minimum(495,x//s*s+3)].astype(float)
        a*=rng.uniform(.79,1.14,(41,84))[y//s,x//s,None]
        a[(x%s==0)|(y%s==0)]*=.56
        a=np.uint8(np.clip(a,0,255))
    atlas.paste(Image.fromarray(np.pad(a,((8,8),(8,8),(0,0)),mode='edge')),(i%4*512,i//4*256))
def label(s,x,y,w,h,color):
    f=ImageFont.truetype('segoeuib.ttf',h)
    f=ImageFont.truetype('segoeuib.ttf',min(h,int(w*h/max(1,f.getlength(s)))))
    d.text((x,y),s,font=f,fill=color,anchor='mm')
def diamond(x,y,r,c):
    d.polygon([(x-r,y),(x,y-r),(x+r,y),(x,y+r)],c)
def braid(y,size,c,b):
    for x in range(0,1100,size*2):
        diamond(x,y,size,c);diamond(x,y,size*.67,b);diamond(x,y,size*.32,c)
        for side in (-1,1):
            a=x+side*size
            d.line([(a-size*.5,y-size*.66),(a,y-size*.2),(a+size*.5,y-size*.66)],c,max(2,size//8))
            d.line([(a-size*.5,y+size*.66),(a,y+size*.2),(a+size*.5,y+size*.66)],c,max(2,size//8))
def flower(x,y,r,b):
    # Eight petals with contrasting inset leaves and a gold rosette.
    for t in np.arange(8)*math.pi/4:
        def leaf(size,col):
            d.polygon([(x+r*size*a*math.cos(t+angle),y+r*size*a*math.sin(t+angle))
                       for angle,a in [(0,.08),(-.35,.58),(0,1),(.35,.58)]],col)
        leaf(1,cream);leaf(.76,red);leaf(.50,gold)
    d.ellipse((x-r*.29,y-r*.29,x+r*.29,y+r*.29),b,outline=gold,width=max(3,int(.06*r)))
    diamond(x,y,r*.22,cream)
green='#126858'; plum='#672443'; blue='#15508e'; sky='#4a98ae'
def grapes(x,y,r):
    d.line((x,y,x+r*.1,y-r*.48,x+r*.52,y-r*.69),cream,12)
    for side in (-1,1):
        d.polygon([(x,y),(x+side*r*.76,y-r*.1),(x+side*r*.94,y-r*.55),(x+side*r*.32,y-r*.48)],'#92ae49')
    for row in range(4):
        for col in range(4-row):
            u=x+(col-(3-row)/2)*r*.38;v=y+(row+.55)*r*.35
            d.ellipse((u-r*.198,v-r*.198,u+r*.198,v+r*.198),('#622e55','#92486c')[(row+col)%2],outline=cream,width=5)
def wheat(x,y,r):
    for i in (-1,0,1):
        u=x+i*r*.39
        d.line((x,y+r*.92,u,y-r*.6),cream,7)
        for j in range(5):
            v=y-r*.59+j*r*.16
            for h in (-1,1):
                a=u-i*j*r*.039
                d.polygon([(a,v+24),(a+h*21,v+3),(a+h*26,v-25),(a+h*6,v-11)],gold)
def landscape(i):
    canvas((sky,'#1b5885','#d88350','#246c71')[i])
    d.ellipse((100,25,402,333),gold)
    for j,bg in enumerate(('#3f8184','#4e883f','#295854')):
        d.polygon([(0,512)]+[(x,247+j*72+int(math.sin(x/166+2*j)*53)) for x in range(0,1050,10)]+[(1024,512)],bg)
    if i==0:grapes(681,161,193)
    if i==1:
        for x in (537,745,921):wheat(x,274,177)
    if i==2:
        for x,y,r in ((312,271,110),(533,203,164),(795,273,124)):
            d.line((x,y,x,490),green,16);flower(x,y,r,plum)
    if i==3:
        for x,y in ((222,127),(479,236),(680,115),(859,237)):
            d.polygon([(x-145,y-80),(x-27,y-48),(x,y),(x+106,y-75),(x+146,y-56),(x,y+49)],cream)
    for y in (21,492):braid(y,30,cream,plum)
for i,cell in enumerate((1,2,10,11)):
    landscape(i);save(cell,True)
canvas(cream)
for y,r in ((50,47),(256,157),(460,47)):braid(y,r,red,ink)
save(3)
signs=[
(8,'MAGAZIN','МАГАЗИН',blue),(9,'FARMACIE','АПТЕКА',green),(12,'RESTAURANT','РЕСТОРАН',plum),
(13,'BENZINĂ','БЕНЗИН',red),(14,'CARBURANȚI','ТОПЛИВО',blue),(15,'FRUCTE ȘI LEGUME','ОВОЩИ И ФРУКТЫ',green),
(16,'STAȚIE','ОСТАНОВКА',blue),(17,'BRUTĂRIE','ПЕКАРНЯ','#9b4e21'),(18,'MOTORINĂ','ДИЗЕЛЬ',green),(19,'PIAȚĂ','РЫНОК',red),
(32,'PLĂCINTĂRIE','ПЛАЦИНДЫ',plum),(33,'ALIMENTARĂ','ПРОДУКТЫ',green),(34,'SPĂLĂTORIE AUTO','АВТОМОЙКА',sky),
(35,'SERVICE AUTO','АВТОСЕРВИС',ink),(36,'MATERIALE DE CONSTRUCȚII','СТРОЙМАТЕРИАЛЫ',blue),(37,'VINĂRIE','ВИНОДЕЛЬНЯ',plum)]
for i,(cell,ro,ru,bg) in enumerate(signs):
    for slot,s in ((cell,ro),(40+i,ru)):
        canvas(bg)
        d.rectangle((14,17,1009,494),outline=cream,width=11)
        if cell==9:
            for x in (92,932):
                d.rectangle((38+x-92,218,x+54,284),cream)
                d.rectangle((x-18,160,x+18,342),cream)
        label(s,512,237,670 if cell==9 else 914,262,cream)
        save(slot)
ads=[('VINĂRIE','DEGUSTĂRI ÎN CRAMĂ',plum),('ROADA NOASTRĂ','CEREALE • SEMINȚE',green),
     ('MERE DE LIVADĂ','PROASPETE ȘI LOCALE',red),('MOLDOVA','DESCOPERĂ SATELE',blue),
     ('DRUMUL VINULUI','VIZITE LA VINĂRII','#4e2534'),('BRUTĂRIE','PÂINE CALDĂ ZILNIC','#a25026'),
     ('FARMACIE','DESCHIS NONSTOP',green),('PLĂCINTE','CA LA MAMA ACASĂ',plum),
     ('STRUGURI','DIN VIILE NOASTRE',green),('AGROSERVICII','TEHNICĂ AGRICOLĂ',ink),
     ('PIAȚA LOCALĂ','FRUCTE ȘI LEGUME','#b94a26'),('PENSIUNE','CAZARE ȘI MASĂ',blue)]
east=[('ВИНОДЕЛЬНЯ','ЭКСКУРСИИ'),('УРОЖАЙ','ЗЕРНО И СЕМЕНА'),('ЯБЛОКИ','ПРЯМО ИЗ САДА'),('ОТДЫХ','НА БЕРЕГУ ДНЕСТРА'),
      ('ВИНОГРАД','СВЕЖИЙ УРОЖАЙ'),('ПЕКАРНЯ','СВЕЖИЙ ХЛЕБ'),('АПТЕКА','КРУГЛОСУТОЧНО'),('ПЛАЦИНДЫ','ДОМАШНЯЯ ВЫПЕЧКА')]
for i,(head,sub,bg) in enumerate(ads+[(a,b,ads[i][2]) for i,(a,b) in enumerate(east)]):
    j=i if i<12 else i-12
    canvas(bg)
    d.ellipse((-206,-77,456,590),'#ead9b0')
    d.ellipse((-178,-65,436,562),'#43817c' if j%2 else '#be7247')
    if j in (0,4,8):grapes(207,190,182)
    elif j in (1,5,9):wheat(214,232,186)
    elif j in (2,10):
        for x,y in ((143,185),(277,189),(199,315)):
            d.ellipse((x-78,y-77,x+78,y+76),'#bc2436',outline=cream,width=6)
            d.polygon([(x,y-57),(x+45,y-120),(x+89,y-118),(x+67,y-78)],'#a6bd49')
    else:flower(207,238,175,red)
    label(head,731,178,529,118,cream)
    d.line((488,257,969,257),gold,5)
    label(sub,731,321,520,57,gold)
    braid(491,30,cream,bg)
    save(20+i if i<12 else 56+i-12)
canvas('#173a77')
for j,col in enumerate((blue,'#ffd231','#c52a39')):d.rectangle((j*342,0,j*342+341,512),col)
for y in (38,472):braid(y,37,cream,red)
save(39)
# Pack the pylon labels into the white paint cell, with a solid margin for tinting.
canvas('white')
for i,s in enumerate(('95','98','DIESEL')):
    x=24+i*290
    d.rectangle((x,132,x+269,380),ink)
    label(s,x+134,248,243,122,cream)
save(7)
atlas.save('textures/'+NAME+'.color.png')
p=Path('server/ps_assets/materials.json')
m=json.loads(p.read_bytes())
m[NAME]=json.loads(json.dumps(m['bne_kz_street']).replace('bne_kz_street',NAME))
m[NAME]['persistentId']=str(uuid.uuid5(uuid.NAMESPACE_URL,'beamng-earth/'+NAME))
p.write_bytes((json.dumps(m,ensure_ascii=False,indent=2)+'\n').encode())
