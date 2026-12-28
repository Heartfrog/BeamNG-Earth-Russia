"""Illustrated vegetation placements, atlas details and actual sunflower mesh geometry."""
from check_mdland import *
from check_estates import b
from geroadart import Job
from PIL import Image,ImageDraw,ImageFont
W,H=684,330
sheet=Image.new('RGB',(W*2+100,4*(H+86)+157),'#f6f5ed')
d=ImageDraw.Draw(sheet)
rand=np.random.default_rng(117)
def text(x,y,msg,size,bold=True):
    d.text((x,y),msg,'#153934' if bold else '#476259',font=ImageFont.truetype('segoeuib.ttf' if bold else 'segoeui.ttf',size))
text(34,15,'MOLDOVA    /    Regional landscapes',41)
text(36,74,'Illustrated planting tests, land cover and sunflower geometry    •    v117',23,False)
def atlas(pt,scale):
    h,w=np.mgrid[:H,:W]
    y=pt[0]+(H/2-h)*scale/111195
    x=pt[1]+(w-W/2)*scale/(111195*np.cos(np.radians(pt[0])))
    f=m.flags(y,x)
    base=m.paint(np.full_like(y,s.GRASS,'B'),dict(lat=y,lon=x))
    pixels=np.full((H,W,3),[157.,165.,99.])
    for k,col in [(s.ROCK,[219,204,174]),(s.GRASS,[153,172,96]),(s.FOREST,[62,106,56]),
                  (s.DRYGRASS,[201,166,97]),(s.LAWN,[149,182,86]),(s.CROP,[186,169,79])]:
        pixels[base==k]=col
    pixels[m.has(f,m.SUN)]=[229,184,39]
    pixels[m.has(f,m.FRUIT)]=[117,151,67]
    pixels[m.has(f,m.VINE)]=[154,159,73]
    pixels[m.has(f,m.WATER)]=[79,143,149]
    noise=m.patches(y,x)
    shade=1+noise*.061+rand.normal(0,.032,noise.shape)
    shade[m.has(f,m.FIELD|m.VINE)]*=1+.065*np.sin((h+w*.41)*1.23)[m.has(f,m.FIELD|m.VINE)]
    return Image.fromarray(np.clip(pixels*shade[:,:,None],0,255).astype('B'))

def placement(pt):
    img=atlas(pt,.254)
    pen=ImageDraw.Draw(img,'RGBA')
    out=build(pt,160,'grass')
    for k in np.argsort(-out.lat):
        g=out.group[k]
        x=(out.lon[k]-pt[1])*76000/.254+W/2
        y=(pt[0]-out.lat[k])*111195/.254+H/2
        if g in (v.G_VINE,v.G_VINE_ROW):
            angle=np.deg2rad(out.yaw[k])
            u=np.array([np.cos(angle),-np.sin(angle)])
            half=(v.VINE_ALONG_M if g==v.G_VINE else v.VINE_SEG_M)/.508
            for i in ((-1,0,1) if g==v.G_VINE else (0,)):
                a=np.array([x,y])+u[::-1]*[-1,1]*i*v.VINE_ROW_M/.254
                pen.line([tuple(a-half*u),tuple(a+half*u)],'#465a29',6)
                pen.line([tuple(a-half*u-1),tuple(a+half*u-1)],'#849840',3)
            continue
        if out.kind[k]!=v.KIND_TREE:continue
        height=float(out.height[k])
        r=min(18,max(5,height*1.29))
        top=y-height*2.45
        pen.ellipse((x-.8*r,y-.46*r,x+1.6*r,y+.6*r),'#29341868')
        pen.line((x,y,x,top),'#714b30',3)
        col=('#324e29','#4d712f','#64913d') if g==v.G_OAK_WEST else ('#446328','#71903b','#95ae4f')
        for j in range(8):
            a=x+rand.uniform(-.48,.48)*r
            b=top+rand.uniform(-.51,.51)*r
            z=r*rand.uniform(.42,.71)
            pen.ellipse((a-z,b-z,a+z,b+z),col[0])
            pen.ellipse((a-z,b-z,a+.65*z,b+.56*z),col[1+j%2])
    return img

def sun():
    jobs=[Job('crop',np.array([i*6.,0.]),np.array([1.,0.]),0.,6.,seed=103) for i in range(-1,2)]
    p,u,t,mid,n,c=mdsun.mesh(b,jobs,np.zeros(2))
    # Orthographic face preview from exported vertices.
    pos=p@np.array([[.965,.26,0],[.095,-.35,-.89],[.239,-.894,.36]]).T
    q=pos[:,:2]*82+[W/2,211]
    img=Image.new('RGB',(W,H),'#b8aa62')
    pen=ImageDraw.Draw(img)
    for k in np.argsort(pos[t,2].mean(1)):
        ids=t[k]
        a,b0,c0=q[ids]
        if np.linalg.det(np.vstack((b0-a,c0-a)))>=0:continue
        pen.polygon(list(map(tuple,q[ids])),tuple(c[ids[0],:3]))
    return img

for i,(pt,title,caption) in enumerate([
 (PARK,'Chișinău   /   Park canopy','Mixed mature trees and lawns'),
 (NORTH,'Northern Moldova   /   Fruit orchards','Low crowns in aligned rows'),
 (CODRII,'Codrii   /   Oak woodland','Dense oak and deciduous canopy'),
 (CENTRAL,'Central Moldova   /   Vineyards','Grape rows on mapped vineyard plots'),
 (CLIFF,'Dniester Valley   /   Limestone','River bends, pale rock and wooded banks'),
 (PRUT,'Prut Valley   /   Floodplain','Riverside greenery and cultivated land'),
 (SUN,'Southern Moldova   /   Sunflowers','Near-detail mesh with raised flower heads'),
 (GAG,'Gagauzia   /   Open steppe','Dry grass, field boundaries and shelterbelts')]):
    x=34+(W+32)*(i%2);y=122+(H+86)*(i//2)
    img=placement(pt) if i<4 else sun() if i==6 else atlas(pt,6.8)
    sheet.paste(img,(x,y))
    text(x,y+H+4,title,24)
    text(x,y+H+37,caption,20,False)
text(34,sheet.height-34,'Map data © OpenStreetMap contributors, ODbL     •     Offline illustrations on level terrain',18,False)
sheet.save('docs/md-land.jpg',quality=93)
