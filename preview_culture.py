"""Render actual exported near meshes on flat test terrain."""
from check_md_culture import b,md,site,geodesy,BOUNDS,flat,mem,detail,np
from preview_kgborder import render
from PIL import Image,ImageDraw,ImageFont

def model(i):
    item=site(i)[0]
    s=item[0];u=s.ring[1]-s.ring[0];u/=np.linalg.norm(u)
    s.ring=(s.ring-s.ring.mean(0))@np.array([u,[-u[1],u[0]]]).T
    return b.build([item])

def collection(pt,span):
    frame=geodesy.EnuFrame(*pt)
    return b.build(b.tile_buildings(frame,-span,-span,span,span,[],flat))

def objects(kind):
    jobs=[]
    for j in range(3 if kind=='graves' else 1):
        for i in range(3):
            seed=i+2*j
            c=np.array([i*(4.1 if kind=='graves' else 2.93),j*2.61])
            jobs.append(detail(kind,seed)._replace(c=c))
    return mem.mesh(b,jobs,np.zeros(2))

def sheet():
    W,H=536,396
    page=Image.new('RGB',(3*W,4*H+171),'#f1f1eb')
    d=ImageDraw.Draw(page)
    def label(x,y,title,pt,col='#253947'):d.text((x,y),title,fill=col,font=ImageFont.truetype('segoeuib.ttf',pt))
    d.rectangle((0,0,page.width,106),'#203e52')
    label(35,19,'MOLDOVA    /    Churches and cultural halls',43,'#fff4de')
    label(1328,36,'SCENERY   112',24,'#efc184')
    cases=[(218347979,'Curchi    /    Nativity church'),(84193388,'Căpriana    /    Saint George'),(897536665,'Hîncu    /    Cathedral'),
        (84193424,'Căpriana    /    Dormition church'),(897606389,'Hîncu    /    Summer church'),(812507268,'Saint Nicholas    /    Village parish'),
        (1533915826,'Village chapel'),(218348008,'Monastery wing'),(105242080,'Gherman    /    House of Culture'),
        ('wayside','Wayside crosses'),('graves','Orthodox cemetery plots'),(617885915,'Curchi    /    Open gatehouse')]
    for i,(key,title) in enumerate(cases):
        mesh=model(key) if isinstance(key,int) else objects(key) if key!='compound' else collection((47.33380,28.65320),95)
        x=i%3*W;y=i//3*H+118
        f=[-.56,-1.,.32] if i<9 or i==11 else [.44,-1.,.29 if i==9 else .63]
        img=render(mesh,W*2,(H-58)*2,f)
        page.paste(img.resize((W,H-58),Image.Resampling.LANCZOS),(x,y))
        label(x+24,y+H-51,title,21)
    label(25,page.height-46,'Model previews on flat terrain    /    Mapped sites with stylized architecture',19)
    page.save('docs/culture.jpg',quality=96,subsampling=0)
if __name__=='__main__':sheet()
