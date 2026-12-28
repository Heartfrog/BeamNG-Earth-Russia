"""Northern Moldova model sheet. Bottom panel shows actual emitted orchard positions."""
from check_md_north import b,city,home,orchard,np
from preview_kgborder import render
from PIL import Image,ImageDraw,ImageFont

def sheet():
    W,H=548,343
    page=Image.new('RGB',(3*W,4*H+610),'#f1f1eb')
    d=ImageDraw.Draw(page)
    d.rectangle((0,0,page.width,106),'#25483e')
    def label(x,y,title,pt,col='#233d34'):d.text((x,y),title,fill=col,font=ImageFont.truetype('segoeuib.ttf',pt))
    label(35,18,'BĂLȚI    /    Northern Moldova',46,'#fff8dd')
    label(1370,38,'SCENERY   109',24,'#f6c57b')
    cases=[(city(0),'Brick mill and roof tower'),(city(1),'Industrial workshop'),(city(2),'Loading depot'),
           (city(6),'Department store'),(city(5),'Shopping gallery'),(city(4),'Enamel signs and awnings'),
           (home(0,'panel',5),'Panel flats with ceramic tiles'),(home(1,'panel',9),'Enclosed balconies'),(city(3),'Clerestory factory hall'),
           (home(0),'Timber veranda'),(home(1,'brick'),'Brick and painted wood'),(home(2,'pastel'),'Painted shutters and trim')]
    for i,(items,title) in enumerate(cases):
        x=i%3*W;y=i//3*H+118
        view=[.5,-1.,.39]
        if i in (4,5):view=[.31,-1.,.22]
        if i in (6,7):view=[.79,-.86,.29]
        img=render(b.build(items),W*2,(H-60)*2,view)
        page.paste(img.resize((W,H-60),Image.Resampling.LANCZOS),(x,y))
        label(x+25,y+H-51,title,22)
    p,chm,mask=orchard(True)
    y=4*H+147
    d.rectangle((0,y-10,page.width,page.height),'#e1e5d8')
    label(36,y+39,'Orchard placement test',35)
    label(36,y+109,'West of Bălți   /   47.76984, 27.88459',23)
    label(36,y+178,'Each dot marks a tree generated on a mapped plot.',20)
    label(36,y+215,'Grey areas simulate a road and a building.',20)
    label(36,y+253,'Rows stop short of both obstacles.',20)
    label(36,y+336,'PLACEMENT DIAGRAM    /    FLAT TEST TERRAIN',17,'#5e664b')
    from amland import pixels
    import vegetation as v
    r,c=pixels(chm,*v._to3857(p.lon,p.lat))
    left=755;scale=min(795/max(1,np.ptp(c)),356/max(1,np.ptp(r)))
    cx=(c.min()+c.max())*.5;cy=(r.min()+r.max())*.5
    panel=Image.new('RGB',(835,388),'#c9d5ae')
    canvas=ImageDraw.Draw(panel)
    def xy(i,j):return (int((i-cx)*scale+418),int((j-cy)*scale+194))
    canvas.rectangle([xy(-500,81),xy(500,109)],'#969e95')
    canvas.rectangle([xy(74,132),xy(134,167)],'#80867e')
    for i,j in zip(c,r):
        x,y0=xy(i,j)
        canvas.ellipse((x-5,y0-5,x+5,y0+5),'#325939')
    page.paste(panel,(left,y+24))
    page.save('docs/balti.jpg',quality=95,subsampling=0)
if __name__=='__main__':sheet()
