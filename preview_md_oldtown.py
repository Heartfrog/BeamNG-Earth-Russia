"""Chișinău street elevations rendered from the add-on meshes and textures."""
from check_md_oldtown import b,sample,CASES
from preview_kgborder import render
from PIL import Image,ImageDraw,ImageFont

def sheet():
    page=Image.new('RGB',(1560,1430),'#f7f4ed')
    draw=ImageDraw.Draw(page)
    def label(x,y,text,size,color='#173c40'):
        draw.text((x,y),text,fill=color,font=ImageFont.truetype('segoeuib.ttf',size))
    draw.rectangle((0,0,1560,107),'#183c42')
    label(44,17,'Chișinău   /   Centrul istoric',48,'#fff7e6')
    label(1274,36,'MOLDOVA    120',25,'#ebc78b')
    def view(its,x,y,w,h,v):
        im=render(b.build(its),2*w,2*h,v)
        page.paste(im.resize((w,h),Image.Resampling.LANCZOS),(x,y))
    row=[]
    off=0
    for idx in [3,1,5,2]:
        it=sample(*CASES[idx],seed=59)
        it[0][0].ring[:,0]+=off
        off+=CASES[idx][2]+.15
        row+=it
    view(row,22,128,1516,287,[.245,-1.,.22])
    label(44,424,'Street study    /    Mixed shopfronts and townhouses',27)
    draw.line((44,489,1516,489),'#b2b6ad',2)
    names=['Pedimented villa','Curved parapet townhouse','Arched market hall','Brick shopfront',
           'Balcony apartments','Merchant house','Brick tenement']
    for i,j in enumerate([0,1,2,3,4,5]):
        x=25+(i%3)*510;y=512+(i//3)*452
        view(sample(*CASES[j]),x,y,488,371,[.42,-1.,.27])
        label(x+8,y+377,names[j],26)
    page.save('docs/md-oldtown.jpg',quality=95,subsampling=0)
if __name__=='__main__':sheet()
