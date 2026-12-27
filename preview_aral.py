"""Render the actual exported game meshes in the desktop preview renderer."""
from check_aral import b,Job,np,aral,plan,NORTH,SOUTH,TOPRAK,DESERT,displays,houses,sample
from preview_kgborder import render,Image,ImageDraw,ImageFont

def demo(kind,w,h,k=0,x=0,y=0):
    return Job(kind,np.array([x,y],float),np.array([1.,0.]),0.,w,height=h,seed=k)

def props(*jobs):
    return aral.art.mesh(b,jobs,np.zeros(2))

def sheet():
    W,H=550,382
    page=Image.new('RGB',(3*W,4*H+142),'#f5f1e6')
    d=ImageDraw.Draw(page)
    def label(x,y,t,size,c):
        d.text((x,y),t,fill=c,font=ImageFont.truetype('segoeuib.ttf',size))
    d.rectangle((0,0,page.width,130),'#17353c')
    label(34,10,'Moynaq     /     The Aral Sea and Kyzylkum',47,'#fcf4d9')
    label(37,85,'KARAKALPAKSTAN      •      THE FORMER PORT      •      DESERT SETTLEMENTS      •      KHOREZM',19,'#91d3ce')
    label(1270,52,'REGIONAL SCENERY     /     86',21,'#f4cb7c')
    ships=sorted(displays(NORTH)+displays(SOUTH),key=lambda row:len(b.build([row])[0]))
    factory=sample('industrial',35,17,point=DESERT,abandoned='yes')
    data=[
      ('Moynaq • fishing vessel',b.build([ships[-1]]),(.62,-1,.44)),
      ('Stripped hull',b.build([ships[0]]),(.75,-1,.71)),
      ('Former port • dock crane',props(demo('quay',12,8)),(.55,-1,.32)),
      ('Earthen courtyard house',houses('mud',1,15),(.66,-1,.47)),
      ('Weathered panel flats',houses('panel',5,35),(.54,-1,.44)),
      ('Abandoned workshop',b.build([(factory,0.,0.)]),(.56,-1,.46)),
      ('Karakalpak felt yurt',props(demo('camp',5.6,4,14)),(.42,-1,.36)),
      ('Livestock enclosure',props(demo('pen',19,3)),(.41,-1,.62)),
      ('Saxaul and salt crust',props(demo('salt',8,0,11),demo('saxaul',4,3,8,-1.9,.2),demo('saxaul',4,1.9,19,2,1)),(.38,-1,.34)),
      ('Irrigation canal',props(demo('canal',19,7)),(.95,-.63,.59)),
      ('Eroded rampart',props(demo('wall',12,5.8,28),demo('wall',12,4.1,29,12)),(.64,-1,.37)),
      ('Toprak Kala • palace walls',props(*[j for j in plan(TOPRAK) if j.kind=='wall' and abs(j.c[0])<79 and abs(j.c[1])<104]),(.4,-1,.72))]
    for i,(title,mesh,view) in enumerate(data):
        x=i%3*W;y=138+i//3*H
        im=render(mesh,2*(W-22),2*(H-65),view)
        page.paste(im.resize((W-22,H-65),Image.Resampling.LANCZOS),(x+11,y+9))
        d.line((x+24,y+H-46,x+W-24,y+H-46),'#c6cebf',2)
        label(x+24,y+H-38,'%02d'%(i+1),19,'#a46a23')
        label(x+68,y+H-40,title,22,'#143941')
    page.save('docs/aral.jpg',quality=94,subsampling=0)
if __name__=='__main__':sheet()
