from PIL import Image,ImageDraw,ImageFont
import sys,uuid,json,copy
from pathlib import Path
sys.path[:0]=['server']
import georgia
root=Path('textures')
mat=Path('server/ps_assets/materials.json')
data=json.loads(mat.read_bytes())
def face(x,y,w,h,text,bg,fg='white',font='segoeuib.ttf',stretch=False):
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
shops='აფთიაქი კაფე ოპტიკა ტექნიკა ფეხსაცმელი წიგნები თონე ყვავილები ტანსაცმელი სალონი ჭურჭელი სათამაშოები სპორტი კოსმეტიკა ატელიე ქსოვილები საჩუქრები ავეჯი რემონტი პიცა მაღაზია ბავშვები კავშირი ელექტრონიკა ჩანთები საკანცელარიო საათები ტექსტილი საკონდიტრო სახლი ჩაი მარკეტი ფოტო სამზარეულო აქსესუარები პარფიუმერია მოდა ტურიზმი პროდუქტები ღვინო'.split()
slogans=['ახალი კოლექცია','ყველაფერი სახლისთვის','საუკეთესო ფასი','დიდი არჩევანი','ახალი სეზონი','შეთავაზება','ფასდაკლება','ჩვენი ქალაქი']
for src,dst in georgia.ATLAS.items():
 if src=="bne_ru_traffic":continue  # Built separately by make_ge_signs.py.
 im=Image.open(root/(src+'.color.png')).convert('RGB')
 draw=ImageDraw.Draw(im)
 if src=='bne_arcade':
    for i,title in enumerate(shops):
        x=i%4*512;y=i//4*128
        color=im.getpixel((x+32,y+23))
        face(x,y,512,128,('+ ' if i==0 else '')+title,color,'#164a4a' if sum(color)>520 else 'white','segoeuib.ttf')
        draw.line((x+18,y+111,x+493,y+111),fill='#ebd69a',width=3)
 if src=='bne_business':
    for i,title in enumerate('მაღაზია აფთიაქი თონე კაფე ყვავილები გალერეა ოპტიკა ბაზარი'.split()):
        face(i%4*512,1024+i//4*512,512,512,title,'white','#121517',stretch=True)
 if src=='bne_ps5_shops':
    for i,(title,slogan,color) in enumerate([('მარკეტი','8 – 22','#a6312c'),('+  აფთიაქი','24 საათი','#116754'),('თონე','ახალი პური','#834120'),('ყვავილები','თაიგულები','#444c6c')]):
        y=i*512
        face(0,y,512,117,title,color)
        face(512,y,512,117,slogan,color)
        face(194,y+223,94,56,'შესვლა','#faf3db',color)
 if src=='bne_street':
    for i in range(128):
        x=i%8*512;y=i//8*256;row=i//8%8
        bg=('#232e44','#14365b','#4b202e','#154244','#1e2535','#441c46','#563d22','#67222f')[(row+i%8)%8]
        pad=0 if i%2 else 217
        fg='white'
        if i>=64:bg,fg='#fff7e2',bg
        face(x+pad,y,295,110,shops[(row*8+i%8)%len(shops)],bg,fg)
        face(x+pad,y+110,295,63,slogans[row],bg,fg)
        face(x+pad,y+173,295,83,['ყოველდღე','ჩვენთან','ღიაა','შაბათს','ოჯახთან ერთად','შემოგვიერთდი','გვეწვიეთ','კვირას'][row],fg,bg)
 if src=='bne_street':
    from make_ge_ads import decorate
    decorate(im)
 if src=='bne_ru_addresses':
    for i in range(4):
        x=i%2*1024;y=i//2*1024
        bg=im.getpixel((x+40,y+40));fg=im.getpixel((x+945,y+711))
        bg,fg=[('#174175','white'),('#f8f3e3','#263948')][i%2]
        draw.rectangle((x,y,x+1023,y+1023),bg)
        for j,ch in enumerate(georgia.GLYPHS[i//2]):
            a=x+j%8*128;b=y+j//8*128
            if ch=='_':draw.rectangle((a,b,a+127,b+127),fg)
            elif ch!=' ':draw.text((a+64,b+54),ch,font=georgia.font(82),fill=fg,anchor='mm')
 if src=='bne_ru_lettering':
    for i,(title,col) in enumerate([('სკოლა','#264875'),('საწვავი','#ba2822'),('ენერგია','#15558c'),('A-95','#33434a')]):
        face(0,i*256,1024,256,title,col)
 if src=='bne_estate':
    for i,title in enumerate(['პროდუქტები','ყავა','ყვავილები','პრესა']):
        face(1024,1024+128*i,1024,128,title,['#207867','#803c28','#ae4566','#20588a'][i])
    face(1024,1792,1024,256,'ნარჩენები','#d7d4c9','#264337')
 name=dst+'.color.png'
 im.save(root/name)
 obj=copy.deepcopy(data[src])
 obj.update(name=dst,mapTo=dst,persistentId=str(uuid.uuid5(uuid.NAMESPACE_URL,dst)))
 obj['Stages'][0]['baseColorMap']=obj['Stages'][0]['baseColorMap'].replace(src,dst)
 data[dst]=obj
 print(dst)
mat.write_bytes((json.dumps(data,indent=2,ensure_ascii=False)+'\n').encode())

# Homes use a single material, including their balcony glass and tiled roofs.
import numpy as np,random
rnd=random.Random(402)
rng=np.random.default_rng(402)
tiles=Image.new('RGB',(2048,2048))
def put(i,t):tiles.paste(t,((i%4)*512,(i//4)*512))
for i in range(16):
    t=Image.new('RGB',(512,512),'#f6f2ea');d=ImageDraw.Draw(t)
    if i in (0,2):
        d.rectangle((0,0,512,512),'#a49987')
        h=25 if i==0 else 60
        for y in range(-4,512,h):
            x=-rnd.randrange(60)
            while x<512:
                w=61 if not i else rnd.randrange(70,151)
                col=rnd.choice(['#b9714d','#c78360','#9f5b44','#aa644a'] if not i else ['#b8af99','#948d81','#d1bc9e','#878074','#ab9a83'])
                d.rounded_rectangle((x,y,x+w-3,y+h-3),2 if not i else 10,col)
                x+=w
    elif i==3:
        for y in range(0,512,32):
            n=rnd.randrange(202,238)
            d.rectangle((0,y,511,y+31),(n,n-9,n-17))
            d.rectangle((0,y,511,y+3),'#8c8376')
            for j in range(18):
                x=rnd.randrange(513);v=y+rnd.randrange(5,32)
                d.line((x,v,x+125,v),(n-25,n-32,n-42))
    elif i in (4,5):
        for x in range(0,512,32):
            for j in range(32):
                n=int(205+46*np.cos(j*.196))
                d.line((x+j,0,x+j,512),(n,n,n))
        if i==4:
            for y in range(0,512,44):
                d.line((0,y,512,y),'#777473',5)
                d.line((0,y+4,512,y+4),'#f5ece1',2)
    elif i==6:
        d.rectangle((0,0,511,511),'#c5bdb0',outline='#81786a',width=6)
        for j in range(30):
            x=rnd.randrange(512)
            d.line((x,4,x,rnd.randrange(20,160)),'#a69984',rnd.randrange(1,5))
    elif 8<=i<=12:
        n=(2,3,2,2,5)[i-8]
        d.rectangle((0,0,511,511),'#4a3930' if i in (8,11) else '#d4d1c8',outline='#524a42',width=8)
        for j in range(n):
            x=20+int(j*476/n);X=10+int((j+1)*476/n)
            c=rnd.choice(['#526372','#435055','#64727a','#303337'])
            for y,Y in [(22,108),(120,490 if i!=11 else 333)]:
                d.rectangle((x,y,X,Y),c)
                d.polygon([(x,y),(X,y),(X,y+(Y-y)//3),(x,y+(Y-y)//2)],'#819098')
            if i in (8,10) and j==0:
                d.polygon([(x,120),(X-12,120),(x+30,321),(x+34,489),(x,489)],'#cfbfa3')
            if i==11:d.rectangle((x,349,X,483),outline='#927860',width=10)
    elif i==13:
        d.rectangle((0,0,512,512),'#645447')
        for x in range(0,512,85):d.rectangle((x+5,29,x+78,480),outline='#dbbb8b',width=8)
    elif i==14:
        for x in range(0,512,64):
            d.polygon([(x+32,12),(x+60,260),(x+32,500),(x+4,260)],'#776047')
    elif i==15:
        d.rectangle((0,0,512,512),'#ddd8c4',outline='#948c7b',width=19)
        for r in range(193,7,-17):d.ellipse((218-r,256-r,218+r,256+r),fill='#3c4140',outline='#92948c',width=5)
        for y in range(80,400,22):d.line((431,y,483,y),'#504f4e',6)
    pixels=np.asarray(t).astype(float)
    if i!=7:
        pixels+=rng.normal(0,7,(512,512,1))
        pixels+=np.asarray(Image.fromarray(rng.normal(0,6,(14,14)).astype('f')).resize((512,512)))[:,:,None]
    put(i,Image.fromarray(np.clip(pixels,0,255).astype('uint8')))
name='bne_ge_homes'
tiles.save(root/(name+'.color.png'))
obj=copy.deepcopy(data['bne_region'])
obj.update(name=name,mapTo=name,persistentId=str(uuid.uuid5(uuid.NAMESPACE_URL,name)))
obj['Stages'][0]['baseColorMap']=obj['Stages'][0]['baseColorMap'].replace('bne_region',name)
data[name]=obj
mat.write_bytes((json.dumps(data,indent=2,ensure_ascii=False)+'\n').encode())
