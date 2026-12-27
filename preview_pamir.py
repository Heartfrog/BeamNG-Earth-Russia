"""Preview the Pamir meshes with the actual game texture atlas."""
from check_sughd import b,np,building,model,sample
from preview_kgborder import render,Image,ImageDraw,ImageFont
import pamir as pm
from geroadart import Job

def view(key):
    eye=[.49,-1.,.51]
    if key in ('chid','hillside','court','white'):
        s=building('East Pamir' if key=='white' else 'West Pamir',1,14,44031 if key!='hillside' else 141)
        if key=='court':return model(s,True)[0],[.37,-1.,.82]
        m=b.build([(s,0.,3.5 if key=='hillside' else 0.)])
        if key=='chid':eye=[.47,-1.,.98]
    elif key in ('government','ruins','yurt'):
        s=sample(key,9 if key=='yurt' else 24,9 if key=='yurt' else 12,2 if key=='government' else 1,(38.17,73.97))
        m=b.build([(s,0.,0.)])
    else:
        def job(kind,x=0.,y=0.,z=0.,k=1):
            return Job(kind,np.array([x,y]),np.array([1.,0.]),z,13. if kind=='bridge' else pm.art.SIZE[kind][0],seed=k)
        jobs=[job(key,z=.58 if key=='bridge' else 0.)]
        if key=='container':jobs=[job(key,i*6.4,k=i) for i in range(3)]
        if key=='terrace':
            jobs=[job(key,6*i,6*j,.8*j,j+1) for j in range(3) for i in range(3)]
            jobs+=[job('canal',6*i,-3.58) for i in range(3)]
        m=pm.art.mesh(b,jobs,np.zeros(2))
    return m,eye

def sheet():
    rows=[('chid','Pamiri house and chorkhona'),('hillside','Hillside stone foundation'),('court','Walled courtyard'),
          ('terrace','Irrigated terraces'),('bridge','Timber footbridge'),('hydro','Hydroelectric station'),
          ('white','Whitewashed plateau house'),('government','District office'),('yurt','Felt yurt'),
          ('container','Murghab container shops'),('fuel','Roadside petrol stop'),('ruins','Disused workshop')]
    W,H=485,334
    page=Image.new('RGB',(3*W,4*H+116),'#f1f1eb')
    d=ImageDraw.Draw(page)
    def label(x,y,title,pt,c):
        d.text((x,y),title,font=ImageFont.truetype('segoeuib.ttf',pt),fill=c)
    d.rectangle((0,0,page.width,111),'#153f58')
    label(28,10,'The Pamirs   /   Помир',47,'#fff1d8')
    label(31,74,'GORNO-BADAKHSHAN     /     WESTERN VALLEYS AND THE MURGHAB PLATEAU',18,'#a0dfdc')
    label(1165,48,'BEAMNG.EARTH    /    75',20,'#ffd893')
    for i,(key,title) in enumerate(rows):
        x=i%3*W;y=116+i//3*H
        m,f=view(key)
        im=render(m,2*(W-22),2*(H-65),f)
        page.paste(im.resize((W-22,H-65),Image.Resampling.LANCZOS),(x+11,y+9))
        d.line((x+24,y+H-46,x+W-24,y+H-46),'#c6cebf',2)
        label(x+24,y+H-38,'%02d'%(i+1),19,'#a46a23')
        label(x+68,y+H-40,title,20,'#15383c')
    page.save('docs/pamir.jpg',quality=94,subsampling=0)

if __name__=='__main__':sheet()
