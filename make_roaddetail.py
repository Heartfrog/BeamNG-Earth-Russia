"""Procedural RGBA atlas, highway joint, missing paint and local survey inputs."""
from make_pavement import ROOT, MATS, ASSETS, clamp
from PIL import Image, ImageDraw, ImageFont
import numpy as np
import json, uuid, csv, random, math

N = 384
rng = np.random.default_rng(5901)
r = random.Random(5901)


def rough(im,amount=12,wear=.18):
    a = np.asarray(im,dtype=float).copy()
    grain = rng.normal(size=a.shape[:2])
    a[:,:,:3] += grain[:,:,None]*amount
    a[:,:,3] *= clamp(1+grain*wear)
    return Image.fromarray(a.clip(0,255).astype('uint8'))


def tile(k):
    im = Image.new('RGBA',(N,N))
    d = ImageDraw.Draw(im)
    white = (233,230,211,236)
    if k in (0,1,6):
        # Cut asphalt with a darker bitumen perimeter and a ragged seam.
        y = 0 if k==6 else 34
        pts = [(x,y+r.randint(0,9)) for x in range(12,373,6)]
        pts += [(x,352+r.randint(-6,7)) for x in range(372,11,-6)]
        # A cast cover sits directly in the street. Fade a narrow, irregular
        # collar into the host material instead of stamping a rectangular cut.
        if k==0:
            yy,xx = np.indices((N,N))-192
            angle = np.arctan2(yy,xx)
            radius = np.hypot(xx,yy)+2*np.sin(7*angle)+np.cos(19*angle)
            opacity = np.rint(93*clamp((119-radius)/23)**2).astype('uint8')
            im = Image.new('RGBA',(N,N),(100,98,94,0))
            im.putalpha(Image.fromarray(opacity))
            d = ImageDraw.Draw(im)
            for rad,col in [(95,'#626260'),(91,'#888882'),(82,'#393a3b'),(78,'#595a59')]:
                d.ellipse((192-rad,192-rad,192+rad,192+rad),col)
            for x in range(-65,66,13):
                h = int(math.sqrt(69**2-x*x))
                d.line((192+x,192-h,192+x,192+h),'#303131',5)
                d.line((192+x,192-h,192+x,192+h),'#818079',2)
            for j in range(16):
                t = math.pi*j/8
                x,y = 192+86*math.sin(t),192+86*math.cos(t)
                d.ellipse((x-2,y-2,x+2,y+2),'#202120')
        else:
            # Utility cuts keep a faint asphalt seam, with no heavy frame.
            d.polygon(pts,(77,76,74,150 if k!=6 else 112))
            d.line(pts+[pts[0]],(67,65,62,130),3)
            for base in ([85,277] if k==1 else [190]):
                path = [(x,base+int(6*math.sin(x/26))+r.randint(-4,4)) for x in range(6,379,5)]
                d.line(path,(28,26,24,218),5)
                d.line(path,(90,83,79,140),2)
    if k==2:
        for mid in (60,324):
            for x in range(mid-25,mid+25):
                for y in range(1,382,3):
                    a = (1-abs(x-mid)/26)*math.sin(math.pi*y/384)
                    d.line((x,y,x,y+2),(25,21,19,int(a*r.uniform(60,165))),1)
    if k==3:
        for _ in range(2200):
            x,y = r.randrange(107,279),r.randrange(10,360)
            d.rectangle((x,y,x+r.randrange(3,21),y+r.randrange(1,12)),(194,187,159,r.randrange(9,74)))
    if k==4:
        for _ in range(11500):
            x,y = r.triangular(10,374,325),r.randrange(5,378)
            size = r.randint(1,6)
            v = r.randint(68,199)
            d.ellipse((x,y,x+size*2,y+size//2),(v,v-6,v-18,int(200*math.sin(math.pi*y/N))))
    if k==5:
        for y in range(5,380,16):
            d.rounded_rectangle((31,y,353,y+8),4,(29,26,24,175))
            d.line((43,y+8,341,y+8),(186,176,165,139),3)
    if k in (7,8):
        col = (136,133,121,244) if k==7 else (54,53,49,244)
        d.rectangle((0,0,383,383),col)
        for x in range(1,384,64):
            d.line((x,0,x,384),'#343434',3)
            for y in (12,140,238,365):
                d.ellipse((x+7,y-3,x+13,y+3),'#181817')
        if k==8:
            for x in range(0,384,9):
                d.line((x,0,x,384),'#242423',2)
        for y in (6,111,272,378):
            d.line((0,y,383,y),'#292927',8)
            d.line((0,y+2,383,y+2),'#827d70',2)
    if k==9:
        for y in range(2):
            for x in range(y,16,2):
                d.rectangle((x*24,y*191,x*24+23,190+y*191),white)
    if k==10:
        for x in range(0,384,48):
            d.polygon([(x,372),(x+46,372),(x+23,14)],white)
    if k>=11:
        d.ellipse((11,11,373,373),fill=(207,51,35,225))
        d.ellipse((41,41,343,343),fill=(231,227,208,240))
        font = ImageFont.truetype('arialbd.ttf',195)
        d.text((191,179),str((k-9)*10),font=font,fill=(31,32,30,255),anchor='mm')
    return rough(im,10 if k>=9 else 17,.19)


def generate():
    survey = [[a['iso'],float(a['latitude']),float(a['longitude']),int(a['radius_m']),
               int(a['smoothness_known']),int(a['bad_or_worse'])]
              for a in csv.DictReader((ROOT/'docs/road-samples.csv').open(encoding='utf8'))
              if int(a['smoothness_known'])>=20 and a['setting']!='corridor']
    (ROOT/'server/data/roadcondition.json').write_bytes((json.dumps(survey,indent=2)+'\n').encode())
    atlas = Image.new('RGBA',(N*4,N*4))
    for k in range(16):
        atlas.paste(tile(k),(k%4*N,k//4*N))
    # Generate cells on the original design grid, then export a power-of-two
    # sheet. The renderer addresses each cell by normalized coordinates.
    atlas = atlas.resize((2048,2048),Image.Resampling.LANCZOS)
    # Keep transparent texels near asphalt grey through mip generation.
    # Filtering toward transparent black would draw a halo at a distance.
    pixels = np.array(atlas)
    empty = pixels[:,:,3]==0
    pixels[empty,:3] = [103,103,100]
    atlas = Image.fromarray(pixels)
    joint = Image.new('RGBA',(1024,128),(59,57,54,218))
    d = ImageDraw.Draw(joint)
    for y in (12,42,83,114):
        d.line((0,y,1024,y),(30,29,27,252),6)
        d.line((0,y+3,1024,y+3),(145,137,120,236),2)
    d.rectangle((0,51,1024,77),(24,25,26,255))
    for x in range(6,1024,19):
        d.rectangle((x,51,x+7,68),'#6e6c66')
        d.rectangle((x+9,61,x+16,77),'#605d57')
    worn = Image.new('RGBA',(64,1024),(203,199,178,138))
    d = ImageDraw.Draw(worn)
    for _ in range(56):
        x,y = r.randrange(-50,62),r.randrange(-40,1024)
        d.ellipse((x,y,x+r.randrange(12,95),y+r.randrange(16,136)),(189,178,151,r.randrange(0,41)))
    mats = json.loads(MATS.read_bytes())
    for key,im in [('bne_rd_details',atlas),('bne_rd_joint',rough(joint)),('bne_rd_flaked',rough(worn,18,.65))]:
        im.save(ROOT/('textures/'+key+'.color.png'))
        mat = json.loads(json.dumps(mats['bne_rs_worn']))
        mat.update(name=key,mapTo=key,persistentId=str(uuid.uuid5(uuid.NAMESPACE_URL,key)))
        mat['Stages'][0].update(baseColorMap=ASSETS+key+'.color.png',baseColorFactor=[1,1,1,1])
        # BeamNG's road decals sample opacity from a separate linear data map.
        mask = key+'_o.data.png'
        im.getchannel('A').convert('RGB').save(ROOT/'textures'/mask)
        mat['Stages'][0]['opacityMap'] = ASSETS+mask
        mats[key] = mat
    MATS.write_bytes((json.dumps(mats,indent=2,ensure_ascii=False)+'\n').encode())


if __name__=='__main__':
    generate()
