"""Render the generated meshes with independent scales. Live client particles excluded."""
from check_karakum import fixture as f,mesh,k,np,bowl,geodesy
from preview_kgborder import render,Image,ImageFont,ImageDraw
def sheet():
    w,h=476,322
    paper=Image.new('RGB',(3*w,4*h+114),'#f4efe4')
    d=ImageDraw.Draw(paper)
    def text(x,y,title,pt,color):
        d.text((x,y),title,font=ImageFont.truetype('segoeuib.ttf',pt),fill=color)
    d.rectangle((0,0,paper.width,111),'#402f2a')
    text(28,9,'Turkmenistan    /    Karakum',44,'#fff8e7')
    text(31,75,'DARVAZA     •     RURAL SETTLEMENTS     •     THE DESERT HIGHWAY',17,'#ecc38b')
    text(1156,44,'BEAMNG.EARTH    /    98',20,'#ffdc91')
    jobs=k.crater(geodesy.EnuFrame(*k.PIT),(-80,-80,80,80),bowl)
    samples=[
        ('Darvaza   /   terrain and vents',jobs,1.34),
        ('Felt camp',[f('yurt',-3,1),f('yurt',3,-2),f('scrub',4,-5)],.34),
        ('Herd at rest',[f('camel',-2),f('camel',1,-1,i=1,t=-.23),f('camel',1,1.7,i=0,t=2.9)],.22),
        ('Adobe homes',[f('home',-4.5),f('home',5,-1),f('stock',2,-6),f('saxaul',-5,-5)],.35),
        ('Desert vegetation',[f('saxaul',-1),f('scrub',1,-1),f('scrub',-2,-1),f('scrub',2,0)],.28),
        ('Sand fence and markers',[f('wind',0,1),f('barrier',-1,-1.4),f('marker',3,-2)],.29),
        ('Fuel stop',[f('fuel')],.3),('Roadside café',[f('cafe')],.29),('Concrete shelter',[f('stop')],.28),
        ('Camel warning',[f('warning'),f('marker',1.2,-.7)],.2),('Truck parking',[f('truck')],.54),
        ('Maintenance yard',[f('depot'),f('pipe',1,-6)],.35)]
    for i,(label,jobs,pitch) in enumerate(samples):
        x=i%3*w;y=114+i//3*h
        im=render(mesh(jobs),2*(w-24),2*(h-65),[.35,-1,pitch])
        paper.paste(im.resize((w-24,h-65),Image.Resampling.LANCZOS),(x+12,y+9))
        d.line((x+24,y+h-46,x+w-24,y+h-46),'#c9bfa7',2)
        text(x+24,y+h-38,'%02d'%(i+1),19,'#a46a23')
        text(x+68,y+h-40,label,21,'#49352c')
    paper.save('docs/karakum.jpg',quality=94,subsampling=0)
if __name__=='__main__':sheet()
