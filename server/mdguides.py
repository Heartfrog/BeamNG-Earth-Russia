"""Moldovan directions and local sign artwork. Regional language uses the existing Dniester boundary."""
import gzip,hashlib,json,re,zipfile
from functools import lru_cache
from pathlib import Path
import numpy as np
import georgia,kzguides,moldova,dniester
from tjguides import nearby
from mdrefs import upper,route,routes,shield,street,number,RO,RU
ROOT=Path(__file__).parent/'data'

def interior(frame,box):
    if frame is None:return False
    x,y,X,Y=box
    lat,lon,_=frame.enu_to_geodetic((x+X)/2,(y+Y)/2,0.)
    if not (45.35<lat<48.6 and 26.5<lon<30.3):return False
    a,b=np.array([(i,j) for i in (x,(x+X)/2,X) for j in (y,(y+Y)/2,Y)]).T
    return moldova.inside(*frame.enu_to_geodetic(a,b,0.)[:2])

@lru_cache(None)
def data(layer='guides'):
    return json.loads(gzip.decompress((ROOT/('md_'+layer+'.bin')).read_bytes()))

@lru_cache(1)
def address_book():return zipfile.ZipFile(ROOT/'md_addresses.bin')

@lru_cache(24)
def address_cell(key):
    try:return json.loads(address_book().read(key))
    except KeyError:return ()

def addresses(frame,box):
    x,y,X,Y=box
    a,b,_=frame.enu_to_geodetic(np.array([x-115,X+115]),np.array([y-115,Y+115]),0.)
    for i in range(int(min(a)*100),int(max(a)*100)+1):
        for j in range(int(min(b)*100),int(max(b)*100)+1):
            for row in address_cell(f'{i}:{j}'):
                if min(b)<=row[0]<=max(b) and min(a)<=row[1]<=max(a):yield row

@lru_cache(1)
def names():
    aliases={};east={}
    for y,x,n,ru,en,cls,pop in sorted(data()['towns'],key=lambda r:(r[5]!='village',r[5]=='city',r[6])):
        if ru:east[n]=ru
        for alias in (ru,en,n,n.translate(str.maketrans('ĂÂÎȘȚ','AAIST')),ru.replace('Ё','Е')):
            if alias:aliases[alias]=n
    east.update({'GARA':'ВОКЗАЛ','AUTOGARĂ':'АВТОВОКЗАЛ','STADION':'СТАДИОН','SPITAL':'БОЛЬНИЦА',
                 'PORT':'ПОРТ','AEROPORT':'АЭРОПОРТ'})
    # Never strip diacritics from an explicitly mapped destination.
    aliases.update({row[2]:row[2] for row in data()['towns']})
    return aliases,east

def town(s):
    for name in re.split('[|;/]',upper(s)):
        v=names()[0].get(name.strip())
        if v:return v
    return ''

def local(name,east):
    return names()[1].get(name,name) if east else name

def profile(p,y,x):
    if not dniester.inside(float(y),float(x)):return p
    return p._replace(airport='АЭРОПОРТ',style=dict(p.style,east=True))

def pair(g,x,y,name,w,h,color='white',english=''):
    georgia.text(g,(x,y-3),name,w,int(h*.68),color)

# New keys prevent an existing DDS from masking changes to the plate artwork.
SHIELD_REV=3

@lru_cache(48)
def _masks(series,W,H):
    """Antialiased outline and field. Coordinates trace the left half of each shield."""
    from PIL import Image,ImageDraw
    scale=4
    X,Y=scale*W-1,scale*H-1
    mask=Image.new('L',(X+1,Y+1))
    g=ImageDraw.Draw(mask)
    stroke=round(Y*{'M':.036,'R':.066,'E':.085}[series])
    if series=='E':
        g.rounded_rectangle((0,0,X,Y),round(.126*Y),255)
        inner=mask.copy()
        ImageDraw.Draw(inner).rounded_rectangle((0,0,X,Y),round(.126*Y),outline=0,width=stroke)
    else:
        def curve(b,c,d):
            a=path[-1]
            for i in range(1,25):
                t=i/24
                u=1-t
                path.append(tuple(u**3*a[j]+3*u*u*t*b[j]+3*u*t*t*c[j]+t**3*d[j] for j in (0,1)))
        if series=='M':
            path=[(.5,.127)]
            curve((.39,.127),(.282,.083),(.20,0))
            path.append((0,.205))
            curve((.074,.29),(.08,.402),(.024,.52))
            curve((-.066,.70),(.108,.932),(.294,.926))
            curve((.398,.924),(.462,.95),(.50,1))
        else:
            path=[(.5,0),(0,0),(0,.69)]
            curve((0,.777),(.038,.835),(.103,.862))
            path.append((.5,1))
        points=[(round(x*X),round(y*Y)) for x,y in path+[(1-x,y) for x,y in path[-2:0:-1]]]
        g.polygon(points,255)
        inner=mask.copy()
        # The line is centred on the silhouette. Clip its outer half to the mask.
        ImageDraw.Draw(inner).line(points+[points[0],points[1]],0,2*stroke,joint='curve')
    return tuple(im.resize((W,H),Image.Resampling.LANCZOS) for im in (mask,inner))

def plate(g,cx,cy,w,h,code,style):
    color=tuple(style['plates'][shield(code)[1]][1])
    series=code[0]
    if series not in 'MRE':
        # Keep the established G and L treatments and their longer decimal labels.
        points=[(cx+round(w*x),cy+round(h*y)) for x,y in
                ((-.95,-.94),(.95,-.94),(1,-.83),(.9,.52),(.71,.81),(0,1),(-.71,.81),(-.9,.52),(-1,-.83))]
        g.polygon(points,color);g.line(points+[points[0]],'white',5,joint='curve')
        georgia.text(g,(cx,cy-h*.13),code,w*1.64,int(h*1.36))
        return
    # Fit the whole silhouette instead of stretching it to fill the label column.
    ratio,centre,cap,span={'M':(1.215,.53,.34,.685),'R':(1.39,.415,.406,.72),
                           'E':(1.94,.50,.48,.80)}[series]
    W=min(2*w,round(2*h*ratio))
    H=min(2*h,round(W/ratio))
    origin=(cx-W//2,cy-H//2)
    outer,inner=_masks(series,W,H)
    g.bitmap(origin,outer,fill='white')
    g.bitmap(origin,inner,fill=color)
    # Condense the ink to its safe width before reducing the cap height.
    # Decimal branches such as R34.1 must remain legible at distance.
    letters=_digits(code,round(W*span),round(H*cap))
    g.bitmap((cx-letters.width//2,round(origin[1]+H*centre-letters.height/2)),letters,fill='white')

@lru_cache(192)
def _digits(code,width,height):
    from PIL import Image,ImageDraw
    size=144
    w=round(georgia.font(size).getlength(code))+24
    ink=Image.new('L',(w,2*size))
    georgia.text(ImageDraw.Draw(ink),(w//2,size),code,w,size)
    ink=ink.crop(ink.getbbox())
    h=min(height,round(1.5*width*ink.height/ink.width))
    w=min(width,round(h*ink.width/ink.height))
    return ink.resize((w,h),Image.Resampling.LANCZOS)

def route_column(g,y,refs,style):
    """Return the first free x position for the town name."""
    if not refs:return 154
    if len(refs)==1:
        code=refs[0][1]
        plate(g,255,y,96,82 if code[0] in 'MR' else 46,code,style)
        return 370
    # On shared alignments the European route sits left of the national marker.
    # Two E numbers share the left column, leaving the M or R shield full height.
    ordered=sorted((code for mark,code in refs),key=lambda code:code[0]!='E')
    for i,code in enumerate(ordered[:-1]):
        plate(g,222,y+(i*78-39 if len(ordered)>2 else 0),70,36,code,style)
    code=ordered[-1]
    plate(g,385,y,79,66 if code[0] in 'MR' else 41,code,style)
    return 482

def distance(lat,lon,refs,name):
    return kzguides.route_distance(data('paths')['cells'],lat,lon,refs,name).replace(' км',' km') if refs else ''

def measured(frame,point,content):
    lat,lon,_=frame.enu_to_geodetic(*point,0.)
    return [(turn,marks,[(n,en,distance(lat,lon,[m[2] for m in marks],n)) for n,en,_ in dests])
            for turn,marks,dests in content]

def facilities(frame,box):
    x,y,X,Y=box
    for la,lo,k in nearby(frame,box,data()['services']):
        p=np.array(frame.geodetic_to_enu(la,lo,0.)[:2])
        if x-155<p[0]<X+155 and y-155<p[1]<Y+155:yield p,k

def wine_face(out,vfs,name):
    from PIL import Image,ImageDraw
    import imagery
    key='bne_dir_md_wine_'+hashlib.sha1(name.encode()).hexdigest()[:14]
    path=Path(out)/(key+'.dds')
    if not path.exists():
        im=Image.new('RGB',(1024,512),'#774326')
        g=ImageDraw.Draw(im)
        g.rounded_rectangle((10,10,1013,501),24,outline='white',width=10)
        for j in range(4):
            for i in range(4-j):
                x=93+j*32+i*64;y=204+j*56
                g.ellipse((x-28,y-28,x+28,y+28),'white')
        g.line([(188,177),(189,131),(221,85)],'white',14)
        g.polygon([(185,149),(130,149),(85,95),(146,99)],'white')
        g.polygon([(210,159),(251,111),(303,111),(263,151)],'white')
        pair(g,647,246,name,654,182)
        imagery.write_dds(str(path),np.asarray(im))
    return key,vfs+'/'+path.name,3.28,1.64

def add(frame,box,elev,pav,put,out,vfs,profile):
    import kgguides
    east=profile.style.get('east')
    cat=data()
    # Use the same localized name for a monument on approach and on a diagram.
    sites=[];wines=set()
    y0,x0,_=frame.enu_to_geodetic((box[0]+box[2])/2,(box[1]+box[3])/2,0.)
    for y,x,ro,ru,wine in cat['sites']:
        if abs(y-y0)>.016 or abs(x-x0)>.026:continue
        name=ru if east and ru else ro
        if wine:wines.add(name)
        sites.append((y,x,name,''))
    def face(out,vfs,n,ru,kind):
        if n in wines:return wine_face(out,vfs,n)
        return kzguides.face(out,vfs,n,cc='md',label=pair)
    kzguides.add(frame,box,elev,pav,put,out,vfs,cc='MD',catalogue=dict(cat,sites=sites),make_face=face,profile=profile)
    kgguides.terminals(frame,box,pav,put,out,vfs,cat['terminals'],profile)
