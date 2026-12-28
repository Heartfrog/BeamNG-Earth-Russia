"""Rasterize the exported Turkmen near meshes, adjoining yards and carpet swatches."""
from check_turkmenistan import tm,building,seed,model,b,np,street
from preview_kgborder import render
from PIL import Image,ImageDraw,ImageFont
CASES=[
 ('Ashgabat','gold',9,31,'Marble and gold',1),
 ('Arkadag','green',7,28,'Green hipped roof',1),
 ('Mary','carpet',7,19,'Carpet end wall',0),
 ('Dashoguz','panel',5,31,'Weathered panels',1),
 ('Ahal','screen',6,27,'Concrete sun screens',1),
 ('Caspian','glazed',4,29,'Enclosed balconies',2),
 ('Lebap','shop',4,30,'Street shops',1),
 ('Mary','carpet',5,17,'Woven medallions',2),
 ('Balkan','pastel',5,28,'Cream plaster',1),
 ('Ashgabat','manor',2,14,'Columned villa',3),
 ('Mary','veranda',1,16,'Shaded veranda',0),
 ('Lebap','brick',1,13,'Whitewashed brick',1),
 ('Karakum','mud',1,13,'Sandy adobe',2),
 ('Karakum','aged',1,11,'Eroded plaster',3),
 ('Kopet Dag','lime',2,13,'Silver metal roof',3),
 ('Mary','yard',1,14,'Ornamental double gate',0),
 ('Ahal','garden',1,16,'Summer kitchen and shed',1),
 ('Karakum','tm_yurt',1,14,'Felt yurt in a rural yard',1)]

def find(region,kind,n,w,pick):
    s=building(region,n,w,1)
    for k in range(73508,900001,41):
        seed(s,k)
        actual=tm.choose(s,0,0)
        yard=kind in ('yard','garden','tm_yurt')
        if yard:
            if actual=='aged':continue
            if kind=='yard' and k%5>=3:continue
            if kind=='tm_yurt' and k//79%100>=9:continue
            if kind=='garden' and (k//59%100>=49 or k//17%3==0):continue
        elif actual!=kind or k//59%4!=pick:continue
        if kind=='carpet' and k//127%4!=pick:continue
        if kind=='pastel' and k//37%4!=2:continue
        if actual in ('manor','brick','veranda','lime') and not yard and s.roof!='flat':s.roof='flat'
        s.ps_yard=None
        near=model(s,yard)[0]
        if kind in ('tm_yurt','garden'):
            types={p[0] for p in s.ps_yard[8]} if len(s.ps_yard)>8 else set()
            if kind=='tm_yurt' and kind not in types:continue
            if kind=='garden' and types!={'shed','kitchen'}:continue
        return near
    raise RuntimeError(kind)

def sheet():
    W,H=560,366
    page=Image.new('RGB',(3*W,6*H+114+472),'#f1f1eb')
    d=ImageDraw.Draw(page)
    d.rectangle((0,0,page.width,111),'#164538')
    def label(x,y,title,pt,col):
        d.text((x,y),title,fill=col,font=ImageFont.truetype('segoeuib.ttf',pt))
    label(34,24,'TÜRKMENISTAN   /   Homes and courtyards',44,'#fff5da')
    label(1420,41,'SCENERY  93',24,'#ffd077')
    for i,(reg,kind,n,w,name,pick) in enumerate(CASES):
        mesh=find(reg,kind,n,w,pick)
        x=i%3*W;y=i//3*H+114
        view=[.52,-.89,.29] if n>=3 else [.41,-.9,.47]
        if kind=='carpet':view=[.91,-.52,.27]
        if kind in ('garden','tm_yurt'):view=[.5,.88,.98]
        if kind=='yard':view=[.19,-1.,.33]
        page.paste(render(mesh,2*W,2*(H-66),view).resize((W,H-66),Image.Resampling.LANCZOS),(x,y))
        label(x+26,y+H-59,name,23,'#16333b')
        label(x+26,y+H-28,reg.upper(),15,'#93602f')
    mesh=b.build(street())
    y=6*H+114
    page.paste(render(mesh,3160,770,[.33,-1.,.31]).resize((1580,385),Image.Resampling.LANCZOS),(50,y))
    label(36,y+394,'MARY   /   Six adjoining courtyards along a residential street',26,'#16333b')
    page.save('docs/turkmenistan-homes.jpg',quality=95,subsampling=0)

    im=Image.open('textures/'+tm.ART+'.color.png')
    swatches=Image.new('RGB',(1640,1720),'#f4e9cf')
    d=ImageDraw.Draw(swatches)
    label(38,28,'TÜRKMENISTAN    /    32 carpet panels',42,'#154239')
    for i in range(32):
        x=i%8;y=i//8
        crop=im.crop((x*512,y*1024,x*512+512,y*1024+1024))
        swatches.paste(crop.resize((187,374),Image.Resampling.LANCZOS),(32+x*198,112+y*394))
    swatches.save('docs/turkmenistan-carpets.jpg',quality=95,subsampling=0)

if __name__=='__main__':sheet()
