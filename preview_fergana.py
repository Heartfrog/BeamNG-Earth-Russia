"""Offline model sheet using the add-on's exported meshes and textures."""
from check_fergana import sample,fg,street,b,Job,np,VALLEY
from preview_kgborder import render,Image,ImageDraw,ImageFont
import sughdart,geroadart

def model(cls,w,d,**kw):
    s=sample(cls,w,d,point=VALLEY,**kw)
    assert s.uz_farm
    return b.build([(s,0.,0.)])

def job(kind,x,y,w,i=0):
    return Job(kind,np.array([x,y],float),np.array([1.,0.]),0.,w,seed=i)

def sheet():
    W,H=562,391
    page=Image.new('RGB',(3*W,3*H+142),'#f5f1e6')
    d=ImageDraw.Draw(page)
    def label(x,y,t,size,c):
        d.text((x,y),t,fill=c,font=ImageFont.truetype('segoeuib.ttf',size))
    d.rectangle((0,0,page.width,130),'#103b43')
    label(34,11,'Fargʻona     /     Rural Uzbekistan',49,'#fcf4d9')
    label(37,85,'MAHALLAS     •     MARKET HALLS     •     IRRIGATED FARMS     •     SILK AND TEXTILES',20,'#90d6d3')
    label(1310,52,'REGIONAL SCENERY     /     85',21,'#f4cb7c')
    origin=np.zeros(2)
    stalls=fg.art.mesh(b,[job('stall',i*4.5,0,4,50+i) for i in range(3)],origin)
    cotton=sughdart.mesh(b,[job('cotton',6*i,6*j,6,i) for i in range(2) for j in range(2)],origin)
    channel=geroadart.mesh(b,[job(k,4*i,0,4,11) for i,k in enumerate(('kz_aryk','kz_slab','kz_aryk','kz_grate'))],origin)
    data=[
     ('Connected mahalla gates',b.build(street(n=3)),(.52,-1,.64)),
     ('Neighbourhood mosque',model('mosque',19,14),(.46,-1,.39)),
     ('Covered dehqon bazaar',model('marketplace',26,13),(.38,-1,.34)),
     ('Roadside fruit and vegetables',stalls,(.26,-1,.31)),
     ('Cotton rows',cotton,(.73,-1,.68)),
     ('Canal with driveway and footbridge',channel,(1.,-.32,.46)),
     ('Farm courtyard and silos',model('barn',36,26),(.52,-1,.71)),
     ('Silk works',model('industrial',31,19,product='silk'),(.46,-1,.5)),
     ('Textile factory',model('factory',51,22,industrial='textiles'),(-.57,-1,.47))]
    for i,(title,mesh,view) in enumerate(data):
        x=i%3*W;y=138+i//3*H
        im=render(mesh,2*(W-22),2*(H-65),view)
        page.paste(im.resize((W-22,H-65),Image.Resampling.LANCZOS),(x+11,y+9))
        d.line((x+24,y+H-46,x+W-24,y+H-46),'#c6cebf',2)
        label(x+24,y+H-38,'%02d'%(i+1),19,'#a46a23')
        label(x+68,y+H-40,title,22,'#143941')
    page.save('docs/fergana.jpg',quality=94,subsampling=0)

if __name__=='__main__':sheet()
