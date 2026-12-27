"""Contact sheet of actual generated near meshes with the shipped Tajik atlas."""
from check_tajikistan import tj,building,seed,model,b,np
from preview_kgborder import render
from PIL import Image,ImageDraw,ImageFont

CASES=[
    ('Dushanbe','gold',9,29,'Cream and gold',0),
    ('Sughd','rosette',6,23,'Floral end wall',1),
    ('Khatlon','pastel',5,31,'Pastel apartments',2),
    ('Hisor','panel',5,31,'Weathered panels',1),
    ('Sughd','screen',6,28,'Concrete sun screens',1),
    ('Rasht','glazed',4,28,'Mixed balcony glazing',2),
    ('Dushanbe','frame',6,26,'Exposed concrete',0),
    ('Dushanbe','shop',4,26,'Street shops',1),
    ('Dushanbe','manor',2,14,'Suburban villa',2),
    ('Hisor','veranda',1,15,'Carved veranda',1),
    ('Sughd','brick',1,13,'Fired brick',0),
    ('Khatlon','mud',1,13,'Earth walls',2),
    ('Zeravshan','aged',1,11,'Worn plaster',3),
    ('West Pamir','stone',1,12,'Stone and parapet',1),
    ('Khatlon','lime',1,14,'Whitewash',3),
    ('Hisor','yard',1,14,'Carved double gate',0),
    ('Sughd','yard',2,14,'Open metal gates',1),
    ('Khatlon','garden',1,13,'Grapes and summer kitchen',2)]


def find(region,kind,n,w,pick):
    s=building(region,n,w,1)
    for k in range(73508,900001,41):
        seed(s,k)
        actual=tj.choose(s,0,0)
        if kind in ('yard','garden'):
            if actual=='aged':continue
            if kind=='yard' and ((k%5>=3)!=bool(pick) or (tj.finish(region,k)[1]>=25)!=bool(pick)):continue
            if kind=='garden' and k//59%100>=49:continue
        elif actual!=kind or k//59%4!=pick:continue
        if kind=='pastel' and k//37%4!=3:continue
        if kind=='rosette' and k//127%4!=0:continue
        near=model(s,kind in ('yard','garden'))[0]
        if kind=='garden' and (len(s.ps_yard)<9 or len(s.ps_yard[8])<2):continue
        return near
    raise RuntimeError(kind)


def sheet():
    W,H=560,367
    page=Image.new('RGB',(3*W,6*H+115),'#f1f1eb')
    d=ImageDraw.Draw(page)
    d.rectangle((0,0,page.width,111),'#173d41')
    def label(x,y,title,pt,col):
        d.text((x,y),title,fill=col,font=ImageFont.truetype('segoeuib.ttf',pt))
    label(34,24,'ТОҶИКИСТОН   /   Residential buildings',44,'#fff5da')
    label(1420,41,'SCENERY  72',24,'#ffd077')
    for i,(reg,kind,n,w,name,pick) in enumerate(CASES):
        mesh=find(reg,kind,n,w,pick)
        x=i%3*W;y=i//3*H+114
        view=[.52,-.89,.29] if n>=3 else [.41,-.9,.47]
        if kind=='garden':view=[.64,.85,.91]
        if kind=='yard':view=[.19,-1.,.38]
        page.paste(render(mesh,2*W,2*(H-66),view).resize((W,H-66),Image.Resampling.LANCZOS),(x,y))
        label(x+26,y+H-59,name,23,'#16333b')
        label(x+26,y+H-28,reg.upper(),15,'#93602f')
    page.save('docs/tajikistan-homes.jpg',quality=95,subsampling=0)


if __name__=='__main__':sheet()
