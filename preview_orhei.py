"""Mesh previews using the same material atlas and geometry as the launcher."""
from check_md_central import b,site,home,md,np
from preview_kgborder import render
from PIL import Image,ImageDraw,ImageFont

def sheet():
    W,H=552,369
    page=Image.new('RGB',(3*W,4*H+180),'#f1f1eb')
    d=ImageDraw.Draw(page)
    def label(x,y,title,pt,col='#303e40'):d.text((x,y),title,fill=col,font=ImageFont.truetype('segoeuib.ttf',pt))
    d.rectangle((0,0,page.width,106),'#244447')
    label(36,19,'SOROCA    /    ORHEIUL VECHI',44,'#fff1de')
    label(1370,38,'SCENERY   110',24,'#edc183')
    def place(items,x,y,w,h,title,view):
        img=render(b.build(items),w*2,(h-57)*2,view)
        page.paste(img.resize((w,h-57),Image.Resampling.LANCZOS),(x,y))
        label(x+26,y+h-50,title,22)
    for key,i,j,width,height,title,view in [
        ('soroca',0,0,2,2,'Soroca Fortress    /    Open courtyard and gatehouse',[.60,-1.,.58]),
        ('maria',2,0,1,1,'Saint Mary’s Church',[-.77,-1.,.37]),
        ('pestera',2,1,1,1,'Peștera bell tower',[.25,-1.,.23]),
        ('bosie',0,2,1,1,'Boșie cliff monastery',[-.28,1.,.26]),
        ('sanctuary',1,2,1,1,'Butuceni citadel remains',[.74,-1.,.54])]:
        place(site(key),i*W,118+j*H,width*W,height*H,title,view)
    place(home(0),W*2,118+2*H,W,H,'Limestone gallery and carved posts',[.48,-1.,.27])
    for i,(p,n,title) in enumerate([(5,1,'Orhei village house'),(1,2,'Soroca    /    Columned villa'),(4,3,'Soroca    /    Turreted mansion')]):
        place(home(p,n,n>1),i*W,118+3*H,W,H,title,[.52 if i!=1 else -.46,-1.,.33])
    label(26,page.height-46,'MOLDOVA    /    Model previews on flat terrain',18,'#675940')
    page.save('docs/orhei.jpg',quality=96,subsampling=0)
if __name__=='__main__':sheet()
