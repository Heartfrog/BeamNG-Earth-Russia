"""Render shipped meshes and vertex colours with their actual texture coordinates."""
from check_ashgabat import b,site,city,du,np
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

def detail(kind):
    j=Job(kind,np.array([0.,0.]),np.array([1.,0.]),0.,24. if kind=='circle' else 6.)
    return du.art.mesh(b,[j],np.zeros(2))

def evening(m,w,h,view):
    # Software approximation using the shipped emissive mask and actual lit face selection.
    import nightwindows,preview_kgborder as preview
    from unittest.mock import patch
    from functools import lru_cache
    base=preview.tex
    @lru_cache(None)
    def night(name):
        if name!=du.art.MAT+'_lit':return base(name)*.2
        lights=Image.fromarray(base('bne_n63_tm_city_evening')).resize((2048,2048))
        return base(du.art.MAT)*.20+np.asarray(lights)*1.6
    with patch.object(preview,'tex',night):
        frame=np.array(render(nightwindows.select(m),w,h,view))
        frame[(frame==[241,241,235]).all(2)]=[22,40,60]
        return Image.fromarray(frame)

def sheet():
    W,H=490,382
    page=Image.new('RGB',(3*W,4*H+118),'#f1f1eb')
    d=ImageDraw.Draw(page)
    def label(x,y,title,pt,c):
        d.text((x,y),title,font=ImageFont.truetype('segoeuib.ttf',pt),fill=c)
    d.rectangle((0,0,page.width,115),'#113d44')
    label(28,15,'Ashgabat   /   Aşgabat',46,'#ffefd1')
    label(31,76,'TURKMENISTAN     •     LANDMARKS AND CITY ARCHITECTURE',18,'#b2deda')
    label(1170,48,'BEAMNG.EARTH    /    94',20,'#f8d380')
    titles=['Monument of Neutrality','Independence Monument','Wedding Palace',
            'Government offices','Glass office tower','Crowned apartments','Hotel','Shopping centre','Boulevard and fountain',
            'Roundabout garden','Pedestrian underpass','Evening lighting study']
    for i,title in enumerate(titles):
        x=i%3*W;y=118+i//3*H
        if i<3:
            key=list(du.SITES)[i]
            m=b.build(site(key))
            t=np.radians(du.SITES[key][2])
            r=[.37,.28,.35][i]
            view=(np.cos(t)*r+np.sin(t),np.sin(t)*r-np.cos(t),[.21,.21,.43][i])
        elif i>=9:
            m=detail('circle' if i==9 else 'metro') if i<11 else b.build(city(2))
            view=[.49,-.98,.69] if i==9 else [-.68,-.97,.37]
        else:
            m=b.build(city(i-3)) if i<8 else street()
            view=[.46,-.98,.37 if i!=8 else .52]
        im=(evening if i==11 else render)(m,2*(W-22),2*(H-65),view)
        page.paste(im.resize((W-22,H-65),Image.Resampling.LANCZOS),(x+11,y+9))
        d.line((x+24,y+H-46,x+W-24,y+H-46),'#c6cebf',2)
        label(x+24,y+H-38,'%02d'%(i+1),19,'#a46a23')
        label(x+68,y+H-40,title,21,'#15383c')
    page.save('docs/ashgabat.jpg',quality=94,subsampling=0)

if __name__=='__main__':sheet()
