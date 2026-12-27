"""Render terrain masks and canopy plots from controlled vegetation fixtures."""
import check_uzland as q
from check_uzland import t,v,s,geodesy,np,cell,fergana
from PIL import Image,ImageDraw,ImageFont
W,H=558,296
sheet=Image.new('RGB',(3*W+126,3*(H+98)+183),'#f7f4ea')
draw=ImageDraw.Draw(sheet)
def text(x,y,msg,sz,color='#233a2e',bold=True):
    draw.text((x,y),msg,color,ImageFont.truetype('segoeuib.ttf' if bold else 'segoeui.ttf',sz))
text(43,25,'UZBEKISTAN     /     REGIONAL SCENERY',19,'#557455')
text(42,49,'From irrigated gardens to the high ridges',46)
text(1495,57,'FIELD STUDIES     91',23,'#557455')
def panel(n,pic,title,caption):
    x=43+n%3*(W+20)
    y=135+n//3*(H+98)
    sheet.paste(pic,(x,y))
    text(x,y+H+9,title,26)
    text(x,y+H+46,caption,20,'#455145',False)

rng=np.random.default_rng(91)
def terrain(pt,h):
    a,b=pt
    lat,lon=np.mgrid[a+.004:a-.004:296j,b-.009:b+.009:558j]
    frame=geodesy.EnuFrame(a,b)
    noise=t.patches(lat,lon)
    base=np.full_like(lat,s.DRYGRASS,'B')
    out=t.paint(base,dict(lat=lat,lon=lon,u=frame.geodetic_to_enu(lat,lon,h)[2]),frame)
    palette={s.GRASS:[121,151,76],s.DRYGRASS:[191,168,107],s.DUSTY:[207,173,134],
             s.ROCK:[138,116,92],s.LOOSE:[169,150,132],s.SAND:[235,209,153],s.LAWN:[156,181,95]}
    rgb=np.zeros((H,W,3))
    for k,c in palette.items():rgb[out==k]=c
    rgb[t.mapped('channel',lat,lon)]=[56,117,128]
    dy,dx=np.gradient(noise)
    shade=1+.67*dx-1.25*dy+.047*noise+rng.normal(0,.032,noise.shape)
    return Image.fromarray(np.clip(rgb*shade[:,:,None],0,255).astype('B'))

def layout(pt,h,land,color):
    cd=cell(pt,land)
    chm=cd.layers['canopy']
    img=Image.new('RGB',(W,H),color)
    d=ImageDraw.Draw(img)
    groups=[]
    if pt in (q.VALLEY,q.SOUTH):
        road=np.zeros_like(chm.data,bool)
        if pt==q.VALLEY:
            road[120:138]=True
            seg=[(np.array([[1.,129.,251.,129.],[2.,129.,251.,129.]]),np.array([9.,9.]))]
            line=t.groves(cd.bounds,chm,road,q.cover('crop'),(),lambda y,x:np.full(len(y),h),seg,road)
            groups.append(line)
            d.rectangle((0,140,W,H),'#b0a357')
            for j in range(182,H,9):d.line((0,j,W,j),'#8f9249',3)
            d.rectangle((0,127,W,171),'#dac291')
            d.rectangle((0,132,W,166),'#777571')
            for x in range(0,W,40):d.line((x,149,x+20,149),'#e6dcbd',2)
        lu=cd.layers['land_use']
        lu.attrs['class']=np.array(['orchard'])
        orchard=v.orchard_items(lu,chm,v._dilate(road,23),cd.bounds)
        fergana.orchards(orchard,lu,v._empty())
        if pt==q.VALLEY:orchard=orchard.take(t.pixels(chm,*v._to3857(orchard.lon,orchard.lat))[0]<112)
        groups.append(orchard)
    else:groups=[q.build(pt,h,land)]
    items=[]
    for p in groups:
        r,c=t.pixels(chm,*v._to3857(p.lon,p.lat))
        for row,col,height,g in zip(r,c,p.height,p.group):
            items.append((148+(row-129)*1.94,279+(col-128)*2.66,float(height),int(g)))
    for y,x,z,g in sorted(items):
        if g in (v.G_VINE_ROW,v.G_VINE):
            d.line((x-7,y+2,x+7,y+2),'#88713e',4)
            d.line((x-7,y-1,x+7,y-1),'#49612b',4)
            d.line((x-7,y-3,x+7,y-3),'#829543',2)
            continue
        if g in (v.G_DESERT_SHRUB,v.G_ROCK,v.G_DESERT_ROCK):
            d.ellipse((x-3,y-2,x+4,y+2),'#80763b' if g==v.G_DESERT_SHRUB else '#927550')
            continue
        pop=g==v.G_POPLAR
        pine=g==v.G_JUNIPER
        R=6 if pop else min(14,max(4,z*1.15))
        high=max(10,z*3.25)
        d.ellipse((x-R*.55,y-1,x+high*.53,y+R*.68),'#7c8047')
        d.line((x,y,x,y-high*.65),'#604e2d',2)
        top=y-high
        if pine:
            d.polygon([(x,top),(x-R,y-4),(x+R,y-4)],'#234f41')
            d.polygon([(x,top),(x-R,y-5),(x,y-7)],'#518161')
        else:
            d.ellipse((x-R,top,x+R,y-high*.17),'#365235')
            d.ellipse((x-R,top,x+R*.47,y-high*.32),'#538143' if pop else '#688542')
            d.ellipse((x-R*.7,top,x,top+high*.42),'#91ac57')
    return img

panel(0,layout(q.PARK,460,'grass','#adc56b'),'Tashkent','Mature broadleaf trees on a park lawn')
panel(1,layout(q.VALLEY,440,'crop','#c6b272'),'Fergana Valley','Fruit trees and roadside poplars')
panel(2,layout(q.GRAPES,830,'crop','#c4ac69'),'Samarkand region','Vine rows within a mapped vineyard')
panel(3,terrain(q.BUKHARA,210),'Bukhara','Irrigated strips between sandy patches')
panel(4,terrain(q.KHOREZM,110),'Khorezm','Cultivated banks along irrigation canals')
panel(5,terrain(q.DELTA,95),'Karakalpakstan','Green corridors in the Amu Darya delta')
panel(6,terrain(q.DESERT,230),'Kyzylkum','Dunes, exposed stone and dusty ground')
panel(7,layout(q.EAST,2300,'tree','#9aaa60'),'Eastern mountains','Junipers and mixed woodland at 2,300 m')
panel(8,layout(q.SOUTH,410,'crop','#c8a66d'),'Southern Uzbekistan','Orchard planting in an irrigated valley')
text(43,sheet.height-47,'Offline test plots with simulated ground cover and elevation. Blue traces mapped waterways. Map data © OpenStreetMap contributors, ODbL 1.0.',18,'#637260',False)
sheet.save('docs/uz-land.jpg',quality=94,subsampling=0)
