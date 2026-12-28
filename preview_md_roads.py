"""Render the actual near meshes in the same local coordinates as the exporter."""
from preview_kgborder import b,np,render,Image,ImageDraw,ImageFont
from geroadart import Job
import mdroadart as art

def part(name,x=0,y=0,k=1):
    return Job(name,np.array([x,y]),np.array([1.,0.]),0.,art.SIZE[name][0],seed=k)

def sheet():
    W,H=512,340
    page=Image.new('RGB',(3*W,3*H+158),'#f1f1eb')
    d=ImageDraw.Draw(page)
    def label(x,y,t,n,c='#203d43'):
        d.text((x,y),t,fill=c,font=ImageFont.truetype('segoeuib.ttf',n))
    d.rectangle((0,0,page.width,94),'#1d4245')
    label(32,18,'MOLDOVA    /    Along the highway',40,'#fff7dc')
    label(1320,30,'SCENERY   113',22,'#e8ba6c')
    rows=[('Rural shelter',[part('stop',k=0)]),('Roadside café',[part('cafe')]),
          ('Fruit and vegetable stall',[part('stall')]),('Fuel canopy',[part('fuel')]),
          ('Roadside memorial',[part('memorial')]),('Delineator posts',[part('post',i*.62) for i in range(3)]),
          ('Corrugated steel rail',[part('steel')]),('Concrete parapets',[part('block',k=2)]),
          ('Driveway culvert and open ditch',[part('culvert'),part('ditch',-5.4)])]
    for i,(title,jobs) in enumerate(rows):
        scene=art.mesh(b,jobs,np.zeros(2))
        x=i%3*W;y=i//3*H+110
        f=[.51,-1.,.34] if i<6 else [1.65,-1.,.51]
        im=render(scene,(W-28)*2,(H-60)*2,f)
        page.paste(im.resize((W-28,H-60),Image.Resampling.LANCZOS),(x+14,y))
        label(x+25,y+H-54,title,22)
    label(26,page.height-46,'Near meshes on level ground    /    Views scaled individually',19)
    page.save('docs/md_roads.jpg',quality=96,subsampling=0)

if __name__=='__main__':sheet()
