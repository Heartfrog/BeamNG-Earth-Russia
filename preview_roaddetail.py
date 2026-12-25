"""Generate a labelled material preview with illustrative UV placement."""
from PIL import Image,ImageDraw,ImageFont
from make_pavement import ROOT,PREFIX

tex = ROOT/'textures'
def load(name):
    return Image.open(tex/(name+'.color.png')).convert('RGBA')


sheet = Image.new('RGB',(1440,1040),'#f2f1eb')
d = ImageDraw.Draw(sheet)
atlas = load('bne_rd_details')
base = load(PREFIX+'standard')


def text(x,y,s,n=23,colour='#162f34',bold=True):
    d.text((x,y),s,font=ImageFont.truetype('arialbd.ttf' if bold else 'arial.ttf',n),fill=colour)


def place(im,k,x,y,w,h):
    if isinstance(k,int):
        side = atlas.width//4
        a,b = k%4*side,k//4*side
        part = atlas.crop((a,b,a+side,b+side))
    else:
        part = load(k)
    im.alpha_composite(part.resize((w,h),Image.Resampling.LANCZOS),(x,y))


text(42,24,'Road details',44)
text(44,85,'Generated materials shown on sample pavement',23,bold=False)
text(1161,41,'BEAMNG.EARTH   /   59',20,'#16746a')
names = ['Utility cover and repair','Sealed asphalt patch','Braking wear','Old and flaking paint',
         'Loose gravel at the edge','Shoulder rumble strip','Resurfacing seam','Bridge expansion joint',
         'Concrete rail crossing','Rubber rail crossing','Painted hump','Mapped speed limit']
for i,title in enumerate(names):
    x = 44+342*(i%4)
    y = 141+294*(i//4)
    top = 61+i*103
    im = base.crop((61,top,387,top+229))
    pad = ImageDraw.Draw(im)
    if i==0:
        place(im,0,53,6,220,220)
    elif i==1:
        place(im,1,45,-8,240,246)
    elif i==2:
        place(im,2,42,-120,242,430)
        pad.rectangle((0,12,325,23),'#dedccc')
    elif i==3:
        place(im,3,72,-14,65,272)
        place(im,'bne_rd_flaked',190,-23,24,280)
    elif i in (4,5):
        pad.rectangle((188,0,200,228),'#e0dece')
        place(im,i,214,-50,111,332 if i==4 else 590)
    elif i==6:
        place(im,6,-13,-9,352,211)
    elif i==7:
        place(im,'bne_rd_joint',-60,68,490,90)
    elif i in (8,9):
        place(im,i-1,-16,15,358,202)
        for t in (73,158):
            pad.rectangle((0,t-4,325,t+4),'#322e2b')
            pad.rectangle((0,t-2,325,t+1),'#aeaaa2')
    elif i==10:
        for t in (37,151):
            place(im,9,0,t,326,42)
    else:
        place(im,13,95,9,136,211)
    sheet.paste(im,(x,y))
    text(x,y+240,title,21)
sheet.save(ROOT/'docs/road-details.jpg',quality=91)
