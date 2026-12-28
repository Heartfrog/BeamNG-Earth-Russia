"""Orthographic studies from the full-detail game meshes."""
from check_chisinau import b,city,gates,site
from preview_kgborder import render
from PIL import Image,ImageDraw,ImageFont

def sheet():
    W,H=512,360
    page=Image.new('RGB',(3*W,5*H+595),'#f1f1eb')
    d=ImageDraw.Draw(page)
    d.rectangle((0,0,page.width,104),'#173c40')
    def label(x,y,title,pt,col):d.text((x,y),title,fill=col,font=ImageFont.truetype('segoeuib.ttf',pt))
    label(36,17,'CHIȘINĂU    /    Moldova',46,'#fff8e4')
    label(1280,33,'SCENERY    107',25,'#ffcf72')
    def photo(items,x,y,w,h,v):
        image=render(b.build(items),2*w,2*h,v)
        page.paste(image.resize((w,h),Image.Resampling.LANCZOS),(x,y))
    photo(gates(),10,113,3*W-20,393,[.73,-.67,.19])
    label(44,513,'Porțile Orașului    /    Bulevardul Dacia',32,'#173c40')
    d.line((38,577,1498,577),'#bdbfb8',2)
    view=[.46,-.98,.31]
    cases=[('romanita','Romanița Tower',view),('circus','State Circus',[.89,-.58,.45]),
       ('cosmos','Hotel Cosmos',[.35,-1.,.28]),('arch','Triumphal Arch',[.24,-1.,.32]),
       ('cathedral','Nativity Cathedral',[-.3,-1.,.39]),('bell','Cathedral bell tower',view),
       ('presidency','Presidential Palace',[.35,-1.,.31]),('parliament','Parliament',[.77,.66,.44]),
       (0,'Limestone government offices',view),(6,'Historic shopfronts',view),
       (7,'Soviet modernism',view),(3,'Concrete balcony screens',view),
       (1,'Glass offices',view),(2,'Contemporary apartments',view),(4,'Enclosed market',view)]
    for i,(key,title,v) in enumerate(cases):
        x=i%3*W;y=i//3*H+595
        photo(site(key) if isinstance(key,str) else city(key),x,y,W,H-60,v)
        label(x+26,y+H-53,title,23,'#173c40')
    page.save('docs/chisinau.jpg',quality=95,subsampling=0)
if __name__=='__main__':sheet()
