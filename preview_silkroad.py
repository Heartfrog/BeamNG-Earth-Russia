"""Render actual Silk Road kit exports with vertex colours and albedo."""
from check_silkroad import b,sr,mod,site,scene,np
from preview_kgborder import render,Image,ImageDraw,ImageFont
from check_silkroad import geodesy

def district(y,x,size,keep):
    return [it for it in scene(y,x,size) if keep(it[0].uz_silk)]
def merchant():
    for i in range(20):
        rows=mod('Kokand','house',24,13,2,i)
        if rows[0][0].uz_silk=='merchant':return rows
def sheet():
    W,H=538,368
    page=Image.new('RGB',(3*W,6*H+140),'#f5f1e6')
    d=ImageDraw.Draw(page)
    def label(x,y,t,size,c):
        d.text((x,y),t,fill=c,font=ImageFont.truetype('segoeuib.ttf',size))
    d.rectangle((0,0,page.width,130),'#103b43')
    label(34,12,'Oʻzbekiston    /    Silk Road cities',49,'#fcf4d9')
    label(37,85,'SAMARKAND      •      BUKHARA      •      KHIVA      •      SHAHRISABZ      •      KOKAND',20,'#90d6d3')
    label(1234,51,'REGIONAL SCENERY     /     84',21,'#f4cb7c')
    data=[
     ('Registan Square',district(39.6549,66.9757,135,lambda k:k in ('sher','ulugh','tilla')),(.26,-1,.59)),
     ('Gur-e-Amir Mausoleum','amir',(.56,-1,.46)),
     ('Bibi-Khanym Mosque','bibi',(.61,-1,.51)),
     ('Shah-i-Zinda',district(39.662392,66.98773,37,lambda k:k.startswith('zinda')),(1.,-.34,.52)),
     ('Sher-Dor Madrasa','sher',(.28,-1,.32)),
     ('Tilla-Kari Madrasa','tilla',(.32,-1,.38)),
     ('Kalyan Minaret','kalyan',(.41,-1,.29)),
     ('Toki Zargaron','zargaron',(.5,-1,.51)),
     ('Ark of Bukhara',district(39.777802,64.409456,70,lambda k:k in ('arkwall','ark')),(-1.,-.36,.42)),
     ('Kalta Minor','kalta',(.29,-1,.37)),
     ('Itchan Kala • north gate',district(41.381607,60.36122,65,lambda k:k in ('rampart','north')),(.1,1,.36)),
     ('Caravanserai',mod('Bukhara','caravanserai',47,37),(.36,-1,.66)),
     ('Ak-Saray ruins',district(39.06069,66.82948,50,lambda k:k.startswith('oq')),(.49,-1,.4)),
     ('Khudayar Khan Palace','khudayar',(.32,-1,.34)),
     ('Merchant house',merchant(),(.52,-1,.29)),
     ('Bukhara • traders',mod('Bukhara','retail',27,11,1),(.35,-1,.25)),
     ('Khiva • local mosque',mod('Khiva','mosque',26,22),(.51,-1,.37)),
     ('Samarkand • tiled madrasa',mod('Samarkand','madrasa',40,30),(.49,-1,.49))]
    for i,(title,rows,view) in enumerate(data):
        x=i%3*W;y=138+i//3*H
        if isinstance(rows,str):
            t=np.radians(sr.SITES[rows][3])
            v,w,h=view
            view=(np.cos(t)*v-np.sin(t)*w,np.sin(t)*v+np.cos(t)*w,h)
            rows=site(rows)
        mesh=b.build(rows)
        if i==0:
            frame=geodesy.EnuFrame(39.6549,66.9757)
            jobs=sr.paving(frame,(-135,-135,135,135),[],[],lambda p:np.zeros(len(p)))
            mesh=b._concat([mesh,sr.art.mesh(b,jobs,np.array([-135,-135]))])
        im=render(mesh,2*(W-22),2*(H-65),view)
        page.paste(im.resize((W-22,H-65),Image.Resampling.LANCZOS),(x+11,y+9))
        d.line((x+24,y+H-46,x+W-24,y+H-46),'#c6cebf',2)
        label(x+24,y+H-38,'%02d'%(i+1),19,'#a46a23')
        label(x+68,y+H-40,title,22,'#143941')
    page.save('docs/uzbekistan-silk-road.jpg',quality=94,subsampling=0)

if __name__=='__main__':sheet()
