"""Render the actual near meshes at independent scales."""
from check_tmheritage import b,site,rows,np
from preview_kgborder import render,Image,ImageFont,ImageDraw

def sheet():
    w,h=480,340
    paper=Image.new('RGB',(3*w,5*h+114),'#f4efe4')
    d=ImageDraw.Draw(paper)
    def text(x,y,title,pt,color):
        d.text((x,y),title,font=ImageFont.truetype('segoeuib.ttf',pt),fill=color)
    d.rectangle((0,0,paper.width,111),'#143b3b')
    text(28,9,'Turkmenistan    /    Built heritage',44,'#fff8e7')
    text(31,75,'MERV     •     KUNYA-URGENCH     •     NISA     •     CIVIC ARCHITECTURE',17,'#a8dfdb')
    text(1156,44,'BEAMNG.EARTH    /    97',20,'#ffdc91')
    samples=[
        ('sanjar','Sultan Sanjar Mausoleum',.29),('greater','Greater Kyz Kala',.43),('lesser','Lesser Kyz Kala',.43),
        ('turabek','Turabek Khanum Mausoleum',.25),('kutlug','Kutlug Timur Minaret',.18),('tekesh','Sultan Tekesh Mausoleum',.3),
        ('hall','Old Nisa   /   Square Hall',.67),('rooms','Old Nisa   /   Palace ruins',.72),('dayahatyn','Dayahatyn caravanserai',.57),
        ('gold','Gilded mosque',.3),('blue','Turquoise village mosque',.35),('enclosure','Family enclosure',.44),
        ('culture','House of Culture',.28),('memory','Memorial stele',.3),('horse','Akhal-Teke monument',.24)]
    for i,(kind,label,pitch) in enumerate(samples):
        candidates=sorted((r for r in rows if r[0]==('mosque' if kind in ('gold','blue') else kind)),key=lambda r:-r[4]*r[5])
        for r in candidates:
            if kind=='blue' and (r[5]>17 or r[4]>23):continue
            if kind=='rooms' and r[-1]!=355784077:continue
            item=site(r)
            import armenia
            k=armenia.seed(item[0])
            if kind=='gold' and k%3 or kind=='blue' and (k%3==0 or k%2) or kind=='enclosure' and k%3:continue
            break
        t=np.radians(r[3]);u=np.array([np.cos(t),np.sin(t)])
        axis=[u[1]+.47*u[0],-u[0]+.47*u[1],pitch]
        x=i%3*w;y=114+i//3*h
        im=render(b.build([item]),2*(w-24),2*(h-65),axis)
        paper.paste(im.resize((w-24,h-65),Image.Resampling.LANCZOS),(x+12,y+9))
        d.line((x+24,y+h-46,x+w-24,y+h-46),'#c9bfa7',2)
        text(x+24,y+h-38,'%02d'%(i+1),19,'#a46a23')
        text(x+68,y+h-40,label,21,'#163937')
    paper.save('docs/tmheritage.jpg',quality=94,subsampling=0)

if __name__=='__main__':sheet()
