"""Preview exported meshes plus simulated vegetation and terrain tests."""
from check_md_south import b,house,works,vines,VINES,WEST,segments,land,s,np
from preview_kgborder import render
from PIL import Image,ImageDraw,ImageFont

def sheet():
    W,H=554,335
    page=Image.new('RGB',(3*W,3*H+573),'#f1f1eb')
    d=ImageDraw.Draw(page)
    def label(x,y,title,pt,col='#3b3230'):d.text((x,y),title,fill=col,font=ImageFont.truetype('segoeuib.ttf',pt))
    d.rectangle((0,0,page.width,107),'#572d39')
    label(34,19,'GAGAUZIA    /    CAHUL    /    Southern Moldova',42,'#fff2dd')
    label(1375,37,'SCENERY   111',24,'#efc184')
    cases=[(works('cellar'),'Arched wine cellar'),(works('press'),'Press hall and fermentation tanks'),(works('cellar',2),'Winery gallery'),
           (works('grain'),'Grain store and silos'),(works('shed'),'Machinery shed'),(works('barn'),'Brick livestock barn'),
           (house(0,1),'Gagauzia    /    Painted veranda'),(house(1,1),'Cahul    /    Ochre plaster'),(house(0,3,'brick'),'Brick and timber courtyard house')]
    for i,(items,title) in enumerate(cases):
        x=i%3*W;y=i//3*H+116
        img=render(b.build(items),W*2,(H-58)*2,[.48 if i%2==0 else -.54,-1.,.36 if i<6 else .26])
        page.paste(img.resize((W,H-58),Image.Resampling.LANCZOS),(x,y))
        label(x+25,y+H-50,title,22)
    top=3*H+135
    d.rectangle((0,top,page.width,page.height),'#e8e2d5')
    label(26,top+14,'Placement tests    /    Flat terrain',29)
    for i,pt in enumerate([VINES,WEST]):
        rows,chm,mask=vines(pt,True)
        chart=Image.new('RGB',(1024,1024),'#d9bd84')
        canvas=ImageDraw.Draw(chart)
        canvas.rectangle((0,117*4,1023,135*4),'#999a92')
        canvas.rectangle((131*4,36*4,178*4,96*4),'#aa6747')
        for seg in segments(rows,chm):canvas.line([tuple(q) for q in seg*4],fill='#4f692f',width=6)
        page.paste(chart.resize((342,342),Image.Resampling.LANCZOS),(25+i*366,top+66))
    label(757,top+77,'Vine rows around a road and building',22)
    label(757,top+119,'Left   /   Comrat',19)
    label(757,top+153,'Right   /   Cahul',19)
    label(757,top+208,'Both tests use mapped vineyard outlines',18)
    label(757,top+237,'with the same simulated obstacles.',18)
    label(757,top+321,'Dry grass and green patches   →',20)
    label(757,top+358,'Sample grassland near 45.813, 28.457',17)
    y,x=np.mgrid[45.817:45.809:342j,28.451:28.463:342j]
    src=np.full(y.shape,s.GRASS,'B')
    dry=land.paint(src,dict(lat=y,lon=x))==s.DRYGRASS
    page.paste(Image.fromarray(np.where(dry[:,:,None],[207,176,110],[130,152,87]).astype('uint8')),(1292,top+66))
    page.save('docs/south.jpg',quality=96,subsampling=0)
if __name__=='__main__':sheet()
