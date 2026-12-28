"""Render the release checkpoint meshes and their actual texture panels."""
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from check_estates import b,ruborder as rb
from preview_tjborder import render
from make_md_border import NAME,BOARDS

def sheet():
    page=Image.new('RGB',(1600,1344),'#f1f1eb')
    d=ImageDraw.Draw(page)
    def label(x,y,text,size,color='#183450'):
        d.text((x,y),text,font=ImageFont.truetype('segoeuib.ttf',size),fill=color)
    d.rectangle((0,0,1599,102),'#132e4f')
    for i,col in enumerate(('#114aa8','#ffc62a','#c9323c')):
        d.rectangle((44+14*i,26,57+14*i,74),col)
    label(110,18,'MOLDOVA   /   Border crossings',44,'white')
    label(1370,34,'SCENERY  118',23,'#ffd651')
    for x,w,style,width,paired,view,title in (
        (26,865,'MD-RO:Leușeni',8.,True,[.24,-.96,.18],'Leușeni – Albița    /    Two-way road'),
        (927,650,'MD-UA',6.,False,[-.32,-.92,.22],'Palanca    /    Divided approach')):
        jobs=[(np.zeros(2),np.array([1.,0.]),style,width,0.,6.8,paired)]
        page.paste(render(rb.mesh(jobs,b.Mesh,b.MATERIALS),w,469,view),(x,119))
        label(x+16,600,title,27)
    d.line((44,666,1556,666),'#a5b3bb',2)
    atlas=Image.open('textures/'+NAME+'.color.png')
    def panel(key,ctrl,x,y,w):
        i=list(BOARDS).index(key)+1
        tile=atlas.crop((1024*ctrl,256*i,1024*(ctrl+1),256*(i+1)))
        page.paste(tile.resize((w,w//4),Image.Resampling.LANCZOS),(x,y))
    label(44,692,'Ukraine    /    Romanian and Ukrainian',26)
    for col in range(2):panel('UA',col,44+col*765,750,747)
    label(44,963,'Romania    /    Local crossing names',26)
    for i,key in enumerate(list(BOARDS)[:-1]):
        panel(key,0,44+(i%4)*382,1020+(i//4)*121,365)
    panel('Cahul',1,1190,1141,365)
    label(44,1279,'Two-sided signs    •    Raised barriers    •    Roadside inspection booths',23,'#546a7a')
    page.save('docs/md-border.png')

if __name__=='__main__':sheet()
