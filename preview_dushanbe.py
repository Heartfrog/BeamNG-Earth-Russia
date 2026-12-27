"""Render shipped meshes and vertex colours with their actual texture coordinates."""
from check_dushanbe import b,site,city,du,np
from preview_kgborder import render,Image,ImageFont,ImageDraw
from geroadart import Job

def street():
    jobs=[]
    for x in range(-10,11,5):
        jobs.append(Job('median',np.array([x,0]),np.array([1.,0.]),0.,5.,0.,2.6,2+x//5))
    for x in range(-10,11,4):
        jobs.append(Job('rail',np.array([x,-4]),np.array([1.,0.]),0.,4.,0.,.14))
    jobs.append(Job('fountain',np.array([-2,10]),np.array([1.,0.]),0.,12.))
    return du.art.mesh(b,jobs,np.zeros(2))

def sheet():
    W,H=490,382
    page=Image.new('RGB',(3*W,4*H+118),'#f1f1eb')
    d=ImageDraw.Draw(page)
    def label(x,y,title,pt,c):
        d.text((x,y),title,font=ImageFont.truetype('segoeuib.ttf',pt),fill=c)
    d.rectangle((0,0,page.width,115),'#113d44')
    label(28,15,'Dushanbe   /   Душанбе',46,'#ffefd1')
    label(31,76,'TAJIKISTAN     •     LANDMARKS AND CITY ARCHITECTURE',18,'#b2deda')
    label(1170,48,'BEAMNG.EARTH    /    73',20,'#f8d380')
    titles=['Palace of Nations','Ismoil Somoni Monument','Dushanbe Flagpole','Navruz Palace','Central Mosque','Independence Monument',
            'Government offices','Glass office tower','Crowned apartments','Hotel','Shopping centre','Boulevard and fountain']
    for i,title in enumerate(titles):
        x=i%3*W;y=118+i//3*H
        if i<6:
            key=list(du.SITES)[i]
            m=b.build(site(key))
            t=np.radians(du.SITES[key][2])
            r=[.26,.16,.11,.49,.76,.33][i]
            view=(np.cos(t)*r+np.sin(t),np.sin(t)*r-np.cos(t),[.36,.17,.12,.49,.57,.33][i])
        else:
            m=b.build(city(i-6)) if i<11 else street()
            view=[.46,-.98,.37 if i!=11 else .52]
        im=render(m,2*(W-22),2*(H-65),view)
        page.paste(im.resize((W-22,H-65),Image.Resampling.LANCZOS),(x+11,y+9))
        d.line((x+24,y+H-46,x+W-24,y+H-46),'#c6cebf',2)
        label(x+24,y+H-38,'%02d'%(i+1),19,'#a46a23')
        label(x+68,y+H-40,title,21,'#15383c')
    page.save('docs/dushanbe.jpg',quality=94,subsampling=0)

if __name__=='__main__':sheet()
