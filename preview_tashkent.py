"""Inspect the release meshes using the game atlas, UVs and vertex colours."""
from check_tashkent import b,city,site,du,np
from preview_kgborder import Image,ImageDraw,ImageFont,render
from geroadart import Job
from check_uzbekistan import building,uz

def street():
    jobs=[]
    for x in range(-10,11,5):
        jobs.append(Job('median',np.array([x,0]),np.array([1.,0.]),0.,5.,0.,2.6,2+x//5))
    jobs.extend([Job('metro',np.array([-6,8]),np.array([1.,0.]),0.,6.),
                 Job('fountain',np.array([6,10]),np.array([1.,0.]),0.,11.)])
    return du.art.mesh(b,jobs,np.zeros(2))

def sheet():
    W,H=460,360
    page=Image.new('RGB',(W*3,H*6+118),'#f1f1eb')
    d=ImageDraw.Draw(page)
    def label(x,y,title,pt,c):d.text((x,y),title,font=ImageFont.truetype('segoeuib.ttf',pt),fill=c)
    d.rectangle((0,0,page.width,115),'#113d44')
    label(28,12,'Toshkent   /   Tashkent',46,'#ffefd1')
    label(31,76,'OʻZBEKISTON     •     LANDMARKS AND CITY ARCHITECTURE',18,'#b2deda')
    label(1114,48,'BEAMNG.EARTH    /    83',20,'#f8d380')
    titles=['Television Tower','Hotel Uzbekistan','Chorsu Bazaar','Nest One','International Congress Center',
            'Friendship of Peoples Palace','Independence Square','Zhemchug','Hilton Tashkent City','Aloqa Bank','Bomi Finance Center',
            'Boulevard and metro entrance','Modernist public hall','Government offices','Glass office tower','Luxury apartments','City hotel','Shopping centre']
    for i,title in enumerate(titles):
        x=i%3*W;y=118+i//3*H
        if i<11:
            key=list(du.SITES)[i]
            items=site(key)
            m=b.build([row for row in items if row[0].uz_form==key])
            t=np.radians(du.SITES[key][2])
            r=[.29,.37,.41,.37,.52,.35,.45,.51,.48,.44,.52][i]
            view=(np.cos(t)*r+np.sin(t),np.sin(t)*r-np.cos(t),[.13,.27,.54,.26,.47,.38,.4,.31,.35,.32,.27][i])
        else:
            m=street() if i==11 else b.build(city(i-12))
            view=[.46,-.98,.55 if i==11 else .36]
        im=render(m,2*(W-22),2*(H-65),view)
        page.paste(im.resize((W-22,H-65),Image.Resampling.LANCZOS),(x+11,y+9))
        d.line((x+24,y+H-46,x+W-24,y+H-46),'#c6cebf',2)
        label(x+24,y+H-38,'%02d'%(i+1),19,'#a46a23')
        label(x+68,y+H-40,title,21,'#15383c')
    page.save('docs/tashkent.jpg',quality=94,subsampling=0)
    page=Image.new('RGB',(1440,2416),'#f1f1eb')
    d=ImageDraw.Draw(page)
    d.rectangle((0,0,page.width,105),'#113d44')
    label(30,16,'Toshkent   /   64 end-wall mosaics',42,'#ffefd1')
    label(33,75,'GEOMETRIC STARS     •     COTTON     •     BIRDS     •     IKAT     •     OLD CITY',16,'#b2deda')
    atlas=Image.open('textures/'+uz.ART+'.color.png')
    for i in range(64):
        x=i%8*512;y=i//8*512
        page.paste(atlas.crop((x,y,x+512,y+512)).resize((164,218),Image.Resampling.LANCZOS),(i%8*177+18,126+i//8*230))
    num=0
    for i in range(150):
        s=building('Tashkent',8,36,127*i+132)
        m=b.build([(s,0.,0.)])
        ids=m[3]==m[4].index(uz.ART)
        if not np.any(ids):continue
        im=render(m,932,792,[1.,-.7,.26])
        page.paste(im.resize((466,396),Image.Resampling.LANCZOS),(num*480,1996))
        num+=1
        if num==3:break
    page.save('docs/tashkent-mosaics.jpg',quality=94,subsampling=0)

if __name__=='__main__':sheet()
