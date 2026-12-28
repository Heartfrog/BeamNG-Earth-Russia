"""Software views of the shipped Arkadag meshes."""
from check_arkadag import ar,b,building,np,R,L
from preview_ashgabat import evening
from preview_kgborder import render,Image,ImageFont,ImageDraw
from geroadart import Job

def district():
    items=[]
    for i in range(3):
        for j in range(2):
            r=R+[i*80,j*44]
            s=building(38.06+.00024*j,58.06+.00022*i,ring=r,seed=str(j*3+i))
            items.append((s,0.,0.))
    assert len({s.ark_group for s,_,_ in items})==1
    return b.build(items)

def street(kind):
    def item(t,x,w,h=0):
        return Job(t,np.array([x,0.]),np.array([1.,0.]),0.,w,height=h)
    jobs=[item('circle',0,43)] if kind=='circle' else [item('lamp',-4,4),item('shelter',0,4,.76),item('lamp',4,4)]
    return ar.art.mesh(b,jobs,np.zeros(2))

def sheet():
    w,h=500,368
    paper=Image.new('RGB',(3*w,3*h+108),'#f1f1eb')
    pen=ImageDraw.Draw(paper)
    def text(x,y,title,pt,color):
        pen.text((x,y),title,font=ImageFont.truetype('segoeuib.ttf',pt),fill=color)
    pen.rectangle((0,0,3*w,106),'#0d4236')
    text(28,10,'Arkadag   /   Türkmenistan',44,'#fffaec')
    text(31,72,'PLANNED NEIGHBORHOODS     •     ARCHITECTURE AND STREETS',17,'#c1dfcb')
    text(1204,44,'BEAMNG.EARTH    /    95',20,'#fed47f')
    def one(*args,**kw):return b.build([(building(*args,**kw),0.,0.)])
    samples=[('Matching apartment rows',district(),[.4,-1,.58]),
             ('Seven-storey slab',one(),[.38,-1,.36]),
             ('Corner apartments',one(38.054,58.0644,ring=L),[.8,1,.58]),
             ('Green-roof villas',one(38.048,58.0624,cls='house',ring=R*[.28,1]),[.42,-1,.34]),
             ('Glass civic building',one(cls='government',ring=R*[.8,1.8]),[.43,-1,.35]),
             ('Another residential district',one(38.0676,58.08166),[.28,-1,.31]),
             ('Landscaped roundabout',street('circle'),[.43,-1,.82]),
             ('Bus shelter and lamps',street('shelter'),[.39,-1,.18]),
             ('Evening lighting study',one(),[.35,-1,.27])]
    for i,(title,m,view) in enumerate(samples):
        x=i%3*w;y=108+i//3*h
        im=(evening if i==8 else render)(m,2*(w-24),2*(h-65),view)
        paper.paste(im.resize((w-24,h-65),Image.Resampling.LANCZOS),(x+12,y+9))
        pen.line((x+24,y+h-46,x+w-24,y+h-46),'#c6cebf',2)
        text(x+24,y+h-38,'%02d'%(i+1),19,'#a46a23')
        text(x+68,y+h-40,title,21,'#15383c')
    paper.save('docs/arkadag.jpg',quality=94,subsampling=0)

if __name__=='__main__':sheet()
