"""Offline render of the northern Tajik meshes and their packed atlas."""
from check_sughd import b,sg,scene,sample,np,village
from preview_kgborder import render,Image,ImageDraw,ImageFont
from geroadart import Job

def model(key):
    angle=0;view=(.48,.4)
    if key in sg.SITES:
        angle=sg.SITES[key][3]
        m=b.build(scene(key))
        view={'panj':(.3,.26),'sheikh':(.47,.57),'kok':(.57,.55),'citadel':(.3,.39),'mug':(.42,.32)}.get(key,view)
    elif key=='gate':m=village()[0]
    elif key=='aisle':
        jobs=[Job('aisle',np.array([0.,i*9.]),np.array([1.,0.]),0.,15.,seed=136+i) for i in range(2)]
        m=sg.art.mesh(b,jobs,np.zeros(2))
    else:
        s=sample(key,19 if key=='teahouse' else 31,10,2 if key=='shop' else 1)
        m=b.build([(s,0.,0.)])
    t=np.radians(angle)
    return m,[np.cos(t)*view[0]+np.sin(t),np.sin(t)*view[0]-np.cos(t),view[1]]

def sheet():
    rows=[('panj','Panjshanbe Bazaar'),('sheikh','Sheikh Muslihiddin Mosque'),('tomb','Muslihiddin Mausoleum'),
          ('citadel','Khujand Fortress'),('mug','Mug Teppa'),('kok','Kok Gumbaz'),
          ('school','Sheikh Muslihiddin Madrasa'),('mosque','Glazed village mosque'),('teahouse','Choykhona'),
          ('shop','Merchant street'),('aisle','Covered produce stalls'),('gate','Village courtyard')]
    W,H=485,334
    page=Image.new('RGB',(3*W,4*H+116),'#f1f1eb')
    d=ImageDraw.Draw(page)
    def label(x,y,title,pt,c):
        d.text((x,y),title,font=ImageFont.truetype('segoeuib.ttf',pt),fill=c)
    d.rectangle((0,0,page.width,111),'#153f58')
    label(28,10,'Khujand   /   Хуҷанд',47,'#fff1d8')
    label(31,74,'NORTHERN TAJIKISTAN     •     BAZAARS, FORTRESSES AND VILLAGES',18,'#a0dfdc')
    label(1165,48,'BEAMNG.EARTH    /    74',20,'#ffd893')
    for i,(key,title) in enumerate(rows):
        x=i%3*W;y=116+i//3*H
        m,f=model(key)
        im=render(m,2*(W-22),2*(H-65),f)
        page.paste(im.resize((W-22,H-65),Image.Resampling.LANCZOS),(x+11,y+9))
        d.line((x+24,y+H-46,x+W-24,y+H-46),'#c6cebf',2)
        label(x+24,y+H-38,'%02d'%(i+1),19,'#a46a23')
        label(x+68,y+H-40,title,20,'#15383c')
    page.save('docs/sughd.jpg',quality=94,subsampling=0)

if __name__=='__main__':sheet()
