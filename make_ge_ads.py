"""Original illustrations for the 512 by 256 Georgian roadside panels."""
from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import math,random
def decorate(atlas):
    rng=random.Random(133)
    def label(x,y,text,width,size,color='white'):
        f=ImageFont.truetype('segoeuib.ttf',size)
        if f.getlength(text)>width:f=ImageFont.truetype('segoeuib.ttf',int(size*width/f.getlength(text)))
        d.text((x,y),text,font=f,fill=color,anchor='mm')
    for i in [*range(32),*range(112,128)]:
        t=Image.new('RGB',(512,256))
        d=ImageDraw.Draw(t)
        if i<12:
            sky,rock,land=[('#e4a073','#485471','#245457'),('#82c1cd','#3e5f76','#317259'),('#e6bd76','#825462','#46334e')][i%3]
            d.rectangle((0,0,512,256),sky)
            x=rng.randrange(306,430)
            d.ellipse((x-44,16,x+44,104),'#ffecb3')
            for q in range(-70,600,123):
                y=rng.randrange(15,96)
                d.polygon([(q-105,182),(q,y),(q+115,182)],rock)
                d.polygon([(q-32,y+48),(q,y),(q+29,y+42),(q+10,y+31),(q-8,y+48),(q-13,y+33)],'#f3efe0')
            d.polygon([(0,119),(190,150),(386,114),(512,135),(512,256),(0,256)],land)
            d.polygon([(0,145),(322,171),(512,139),(512,256),(0,256)],'#193c45')
            label(256,193,['სვანეთი','ყაზბეგი','აჭარა','რაჭა','თუშეთი','ბორჯომი'][i//2],454,48)
            label(256,231,'აღმოაჩინე საქართველო',433,19,'#f5d490')
        elif i<24:
            bg=['#552133','#162f29','#3e243a','#712934'][i%4]
            d.rectangle((0,0,511,255),bg,outline='#e4bd79',width=14)
            for row in range(5):
                for col in range(5-row):
                    x=50+row*14+col*29;y=80+row*26
                    d.ellipse((x-16,y-16,x+16,y+16),rng.choice(['#aa566c','#ca8090','#863e57'] if i%2 else ['#b8b753','#ddca75','#999344']),bg,2)
            d.polygon([(101,65),(44,48),(63,30),(95,37),(104,58),(155,24),(171,48),(139,65)],'#81a65b')
            label(330,56,'მარანი',244,29,'#e4bd79')
            label(330,126,['საფერავი','რქაწითელი','ქისი','მუკუზანი','ქინძმარაული','წინანდალი'][i//2-6],288,47)
            label(330,203,'კახეთი   •   ქართული ღვინო',282,21,'#e4bd79')
        elif i<32:
            # Nonpartisan election notices, no party, candidate or invented polling date.
            bg=['#173264','#185e64','#613459','#254f78'][i%4]
            d.rectangle((0,0,512,256),bg)
            d.rectangle((28,99,166,203),'#eee9dc')
            d.rectangle((51,81,145,104),bg)
            d.polygon([(52,56),(135,34),(151,96),(71,96)],'white')
            d.line([(81,68),(96,80),(120,49)],bg,9)
            d.rectangle((28,162,166,181),'#d15047')
            label(330,86,'არჩევნები',301,50)
            label(330,157,'საარჩევნო ინფორმაცია' if i%2 else 'ინფორმაცია',295,29,'#efeac5')
        elif i<116:
            for x in range(0,512,32):
                for y in range(0,256,32):
                    col=['#d69435','#218788','#163944','#d15d3d','#f4e1b0','#265681'][(round(math.hypot(x-256,y-128)/34)+i)%6]
                    d.rectangle((x,y,x+30,y+30),col)
                    d.polygon([(x,y),(x+30,y),(x,y+30)],rng.choice([col,'#a9c6bd','#144c5a']))
        else:
            title,sub,bg=[('თონე','ცხელი შოთი','#8a3c24'),('საცხობი','ახალი პური','#9c5627'),('კიოსკი','პრესა  •  ყავა','#165961'),('მარკეტი','ღიაა 24 საათი','#284972'),('გაჩერება','ავტობუსი','#145c91'),('გაჩერება','თბილისი','#266864')][(i-116)%6]
            d.rectangle((0,0,511,255),bg)
            for text,sz,y,H,col in ((title,89,17,119,'white'),(sub,58,148,83,'#ffe2ac')):
                f=ImageFont.truetype('segoeuib.ttf',sz)
                l,b,r,h=f.getbbox(text)
                mask=Image.new('L',(r-l,h-b))
                ImageDraw.Draw(mask).text((-l,-b),text,font=f,fill=255)
                W=min(418,int(mask.width*.88))
                t.paste(col,(256-W//2,y,256-W//2+W,y+H),mask.resize((W,H),Image.Resampling.LANCZOS))
        atlas.paste(t,(i%8*512,i//8*256))
if __name__=='__main__':
    path=Path('textures/bne_ge_street.color.png')
    im=Image.open(path).convert('RGB')
    decorate(im)
    im.save(path)
