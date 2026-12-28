"""Illustrated previews from the TM atlas, terrain sampler and native placement fixtures."""
import check_tmland as q
from check_tmland import np,t,v,cell,geodesy,s
from PIL import Image,ImageDraw,ImageFont
W,H=534,290
sheet=Image.new('RGB',(W*3+136,1680),'#f5f3e9')
draw=ImageDraw.Draw(sheet)
rng=np.random.default_rng(103)
def text(x,y,msg,size,color='#173e36',bold=True):
    draw.text((x,y),msg,color,font=ImageFont.truetype('segoeuib.ttf' if bold else 'segoeui.ttf',size))
def terrain(pt,h,w=W,height=H,scale=2.2):
    a,b=pt
    y,x=np.meshgrid(a+(height/2-np.arange(height))*scale/111195,
                    b+(np.arange(w)-w/2)*scale/(111195*np.cos(np.radians(a))),indexing='ij')
    frame=geodesy.EnuFrame(a,b)
    noise=t.patches(y,x)
    base=np.full_like(y,s.DRYGRASS,'B')
    out=t.paint(base,dict(lat=y,lon=x,u=frame.geodetic_to_enu(y,x,h)[2]),frame)
    palette={s.GRASS:[130,159,78],s.DRYGRASS:[194,164,100],s.DUSTY:[210,175,129],
             s.ROCK:[139,113,87],s.LOOSE:[180,153,129],s.SAND:[234,208,152],s.LAWN:[150,182,95],s.CROP:[158,170,85]}
    rgb=np.zeros((height,w,3))
    for k,c in palette.items():rgb[out==k]=c
    f=t.flags(y,x)
    rgb[t.has(f,t.CHANNEL)]=[54,123,136]
    dy,dx=np.gradient(noise)
    shade=1+.75*dx-1.2*dy+.05*noise+rng.normal(0,.032,noise.shape)
    img=Image.fromarray(np.clip(rgb*shade[:,:,None],0,255).astype('B'))
    return img
def plant(d,x,y,z,g,scale=1):
    if g in (v.G_DESERT_SHRUB,v.G_SHRUB,v.G_ROCK,v.G_DESERT_ROCK):
        d.ellipse((x-4,y-2,x+4,y+2),'#89823e' if g in (v.G_DESERT_SHRUB,v.G_SHRUB) else '#9e805b')
        return
    high=max(7,z*3.16)*scale
    R=(5 if g==v.G_POPLAR else min(12,max(4,z*1.01)))*scale
    top=y-high
    d.ellipse((x-R*.43,y-2,x+high*.43,y+R*.57),'#51552c77')
    d.line((x,y,x,top+R*.44),'#69492f',2)
    if g in (v.G_JUNIPER,v.G_CONIFER):
        d.polygon([(x,top),(x-R,y-4),(x+R,y-4)],'#224d3f')
        d.polygon([(x,top),(x-R,y-4),(x,y-7)],'#517856')
    elif g==v.G_PALM:
        for a in np.arange(7)*np.pi*2/7:
            X,Y=np.cos(a)*R*1.63,np.sin(a)*R*1.14
            d.polygon([(x,top),(x+.52*X-.25*Y,top+.5*Y-3),(x+X,top+Y+3),(x+.5*X+.22*Y,top+.5*Y+1)],'#226541')
    else:
        d.ellipse((x-R,top,x+R,y-high*.15),'#315632')
        d.ellipse((x-R,top,x+R*.51,y-high*.33),'#508047' if g==v.G_POPLAR else '#689047')
        d.ellipse((x-R*.66,top,x,top+high*.45),'#9bb960')
def layout(pt,h,land,c):
    p=q.build(pt,h,land)
    chm=cell(pt,land).layers['canopy']
    img=Image.new('RGB',(W,H),c)
    d=ImageDraw.Draw(img,'RGBA')
    if pt in (q.AMU,q.NORTH):
        y,x=geodesy.EnuFrame(*pt).enu_to_geodetic(*np.meshgrid((np.arange(W)-W/2)*.378,(H/2-np.arange(H))*.684),0.)[:2]
        mask=t.has(t.flags(y,x),t.CHANNEL)
        img.paste((69,130,137),(0,0,W,H),Image.fromarray(mask))
    if pt==q.HILLS:
        for j in range(180):
            x=rng.integers(W);y=rng.integers(H)
            d.polygon([(x-7,y),(x,y-4),(x+8,y+2)],'#96836470')
    r,col=t.pixels(chm,*v._to3857(p.lon,p.lat))
    for y,x,z,g in sorted(zip(r,col,p.height,p.group)):
        plant(d,x*W/256,y*H/256,z,g)
    return img
def cotton():
    img=Image.new('RGB',(W,H),'#b19658')
    d=ImageDraw.Draw(img,'RGBA')
    for y in range(-8,H+40,12):
        d.line((0,y,W,y-39),'#4e6d32',10)
        d.line((0,y-3,W,y-42),'#859946',5)
        for x in range(1,W,8):
            a=x+rng.uniform(-3,3);b=y-x*39/W+rng.uniform(-4,2)
            d.ellipse((a-2,b-2,a+2,b+1),'#fffae1')
    return img
def panel(n,pic,title,caption):
    x=44+n%3*(W+24);y=480+n//3*(H+94)
    sheet.paste(pic,(x,y))
    text(x,y+H+7,title,26)
    text(x,y+H+44,caption,19,'#475a4b',False)
text(43,21,'TÜRKMENISTAN    /    LANDSCAPES                                      103',21,'#4a7156')
text(40,51,'Green banks through the Karakum',48)
text(43,119,'Karakum Canal      37.805756, 62.856733       •       The blue trace follows the mapped channel. Planting stays on the banks.',21,'#455b48',False)
sheet.paste(terrain(q.CANAL,210,sheet.width-88,284,1.62),(44,165))
panel(0,layout(q.PARK,225,'grass','#afbf73'),'Ashgabat','Ornamental trees on park lawns')
panel(1,layout(q.MARY,220,'grass','#bfa764'),'Mary Oasis','Orchard rows inside the mapped parcel')
panel(2,cotton(),'Cotton fields','Illustration of the five-row cotton modules')
panel(3,layout(q.AMU,170,'bare','#b4b968'),'Amu Darya Valley','Mixed riverside trees and tall poplars')
panel(4,terrain(q.NORTH,110,scale=3.4),'Daşoguz','Irrigated strips in dry farmland')
panel(5,terrain(q.DESERT,215),'Karakum','Exposed sand, gravel and dry ground')
panel(6,layout(q.HILLS,1560,'grass','#b2a369'),'Kopet Dag','Juniper stands and seasonal grass')
panel(7,layout(q.COAST,16,'grass','#acc176'),'Awaza','Coastal park trees and ornamental palms')
panel(8,terrain(q.WEST,1040),'Balkan Mountains','Rocky slopes with loose stone')
text(43,1630,'Offline terrain and planting illustrations with simulated elevations and land cover. Map data © OpenStreetMap contributors, ODbL 1.0.',18,'#566659',False)
sheet.save('docs/tm-land.jpg',quality=94,subsampling=0)
