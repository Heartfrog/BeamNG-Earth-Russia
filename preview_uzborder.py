"""Rasterize the shipped station meshes and show the bilingual sign artwork."""
from check_estates import b, ruborder as rb
from make_uz_border import NAME
from PIL import Image,ImageFont,ImageDraw
from preview_tjborder import render
import numpy as np

def sheet():
    page=Image.new('RGB',(1600,1600),'#f1f1eb')
    d=ImageDraw.Draw(page)
    ink='#172e41'
    def label(x,y,text,size,color=ink):
        d.text((x,y),text,font=ImageFont.truetype('segoeuib.ttf',size),fill=color)
    d.rectangle((0,0,1600,106),ink)
    label(48,20,'OʻZBEKISTON   /   Border crossings',45,'#fffdf5')
    label(1320,36,'SCENERY   92',25,'#ffcf60')
    for x,w,code,width,paired,view,title in (
          (30,860,'UZ-KZ',8.,True,[.30,-.96,.23],'Two-way road    /    Kazakhstan'),
          (935,630,'UZ-AF',6.,False,[-.42,-.92,.25],'One-way approach    /    Afghanistan')):
        jobs=[(np.zeros(2),np.array([1.,0.]),code,width,0.,6.8,paired)]
        page.paste(render(rb.mesh(jobs,b.Mesh,b.MATERIALS),w,455,view),(x,127))
        label(x+15,590,title,25)
    d.line((44,645,1556,645),'#aab1b1',2)
    label(48,668,'NEIGHBOUR',20)
    label(346,668,'CANOPY',20)
    label(991,668,'BORDER CONTROL',20)
    atlas=Image.open('textures/'+NAME+'.color.png')
    for i,title in enumerate(('Kazakhstan','Kyrgyzstan','Tajikistan','Afghanistan','Turkmenistan')):
        y=716+170*i
        label(48,y+37,title,32)
        label(49,y+85,('Kazakh','Kyrgyz','Tajik','Dari','Turkmen')[i],23,'#53697b')
        for j,x in enumerate((346,991)):
            tile=atlas.crop((1024*j,256*(1+i),1024*(1+j),256*(2+i)))
            page.paste(tile.resize((564,141),Image.Resampling.LANCZOS),(x,y))
    page.save('docs/uz-border.png')

if __name__=='__main__':sheet()
