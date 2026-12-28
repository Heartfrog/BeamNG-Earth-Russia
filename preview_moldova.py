"""Offline model sheet rendered from game meshes, with a separate well close-up."""
from check_moldova import md,building,seed,model,b,np,street
from preview_kgborder import render
from PIL import Image,ImageDraw,ImageFont

CASES=[
 ('Orhei','porch',1,15,'Painted veranda',0),
 ('West','lime',1,13,'Whitewash and clay tile',1),
 ('Codrii','pastel',1,14,'Carved window surrounds',2),
 ('Orhei','stone',1,13,'Exposed limestone',4),
 ('North','brick',1,16,'Fired brick and metal roofing',3),
 ('South','aged',1,12,'Chipped plaster and boards',5),
 ('Chișinău','villa',2,16,'Suburban villa',6),
 ('Orhei','md_well',1,15,'Roofed roadside well',1),
 ('Gagauzia','md_vine',1,15,'Grapevine driveway',3),
 ('South','yard',1,17,'Painted double gates',5),
 ('Codrii','md_cellar',1,15,'Wine cellar and outbuildings',1),
 ('North','kitchen',1,15,'Summer kitchen',0),
 ('Bălți','panel',5,33,'Weathered panels',1),
 ('Dniester','glazed',12,22,'Enclosed balconies',0),
 ('Orhei','limestone',4,29,'Limestone walk-up',0),
 ('Chișinău','modern',10,26,'Contemporary apartments',1),
 ('Bălți','color',6,32,'Renovated façade',0),
 ('Chișinău','shop',5,33,'Romanian shopfronts',0)]

def find(region,kind,n,w,pick):
    s=building(region,n,w,1)
    if kind=='md_well':
        a=md.tj.Kit(False)
        md.well(a,(0.,0.),(1.,0.),1.72,1.53,55,0.)
        m=b.Mesh()
        a.flush(m,b.MATERIALS,md.palette(region,'stone',354),md.MAT)
        p,uv,t,ids,c=m.arrays()
        return p,uv,t,ids,b.MATERIALS,c
    for k in range(73508,221000,41):
        seed(s,k)
        actual=md.choose(s,0,0)
        yard=kind in ('md_vine','kitchen','md_cellar','yard')
        if yard:
            if kind=='md_vine' and (k%5<3 or k//73%100>=48 or k//23%3):continue
            if kind=='kitchen' and (k//97%3!=0 or k//159%3==0):continue
            if kind=='md_cellar' and (k//97%3!=2 or k//159%3==0):continue
            if kind=='yard' and (k%5>=3 or k//31%3==0):continue
        elif actual!=kind or k//59%7!=pick:continue
        if kind=='porch' and k//37%6!=0:continue
        if kind=='pastel' and (k//37%6!=1 or k//13%3==0):continue
        if kind=='modern' and not k%2:continue
        s.ps_yard=None
        near=model(s,yard)[0]
        if yard and kind!='yard':
            if not s.ps_yard or len(s.ps_yard)<9 or kind not in {p[0] for p in s.ps_yard[8]}:continue
        return near
    raise RuntimeError(kind)

def sheet():
    W,H=560,374
    page=Image.new('RGB',(3*W,6*H+114+450),'#f1f1eb')
    d=ImageDraw.Draw(page)
    d.rectangle((0,0,page.width,111),'#18465a')
    def label(x,y,title,pt,col):d.text((x,y),title,fill=col,font=ImageFont.truetype('segoeuib.ttf',pt))
    label(34,24,'MOLDOVA    /    Homes and courtyards',44,'#fff5da')
    label(1410,41,'SCENERY  106',24,'#ffd077')
    for i,(reg,kind,n,w,name,pick) in enumerate(CASES):
        print(kind,flush=True)
        mesh=find(reg,kind,n,w,pick)
        x=i%3*W;y=i//3*H+114
        view=[.45,-.94,.26] if n>=3 else [.41,-.9,.44]
        if kind in ('kitchen','md_cellar'):view=[.53,.9,.96]
        if kind in ('yard','md_vine'):view=[.26,-1.,.39]
        page.paste(render(mesh,2*W,2*(H-66),view).resize((W,H-66),Image.Resampling.LANCZOS),(x,y))
        label(x+26,y+H-61,name,23,'#16333b')
        label(x+26,y+H-28,reg.upper(),15,'#886438')
    y=6*H+114
    page.paste(render(b.build(street()),3120,720,[.26,-1.,.33]).resize((1560,360),Image.Resampling.LANCZOS),(60,y))
    label(36,y+376,'ORHEI    /    Six neighboring courtyards',26,'#16333b')
    page.save('docs/moldova-homes.jpg',quality=95,subsampling=0)

if __name__=='__main__':sheet()
