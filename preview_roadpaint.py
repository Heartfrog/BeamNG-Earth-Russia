"""Draw a plan view of the synthetic road tile and the generated paint assets."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from check_roadpaint import build,geodesy,np,bus_layer,MOS
import stoppaint

W,H = 1560,1180
paper = '#f6f5ef'
ink = '#1c343b'
image = Image.new('RGB',(W,H),paper)
d = ImageDraw.Draw(image)


def label(x,y,text,size,colour=ink,bold=False):
    font = ImageFont.truetype('arialbd.ttf' if bold else 'arial.ttf',size)
    d.text((x,y),text,font=font,fill=colour)


def tex(key):
    return Image.open(Path('textures')/(key+'.color.png')).convert('RGBA')


def asphalt(w,h):
    noise = np.random.default_rng(551).normal(0,4,(h,w,1))
    return Image.fromarray(np.clip(noise+np.array([74,80,83]),0,255).astype('uint8'))


def road():
    y,x = 55.7412305,37.6509022
    fr = geodesy.EnuFrame(y-128/111200,x-221/(111200*np.cos(np.radians(y))))
    tags = {'turn:lanes:forward':'through;right','cycleway:right':'lane','parking:left':'lane','parking:left:orientation':'parallel'}
    chunks,_,_,near = build(fr,tags)
    scale = 32
    half = round(near[0][1].width/2*scale)
    band = asphalt(1464,half*2)
    draw = ImageDraw.Draw(band)
    def xy(pt):
        return round((pt[0]-200)*scale),half-round((pt[1]-128)*scale)
    for ch in chunks:
        m = ch['m']
        if m=='line_white':
            draw.line([xy(pt) for pt in ch['n']],fill='#ecebe3',width=round(scale*ch['w']))
        if m=='bne_rp_yellow':
            x0,_ = xy(ch['n'][0])
            strip = tex(m).resize((scale*3,scale))
            for j in range(11):
                band.paste(strip,(x0-scale*3//2,round(j*2*half/11)))
        if m in ('bne_rp_cycle','bne_rp_arrows'):
            points = [xy(pt) for pt in ch['poly']]
            left,top = np.min(points,axis=0).tolist()
            w,h = np.ptp(points,axis=0).tolist()
            art = tex(m)
            if m=='bne_rp_arrows':
                i = int(ch['uvq'][0][0]*4)
                art = art.crop((i*256,0,(i+1)*256,512))
            art = art.transpose(Image.Transpose.ROTATE_270).resize((w,h),Image.Resampling.LANCZOS)
            band.paste(art,(left,top),art)
    image.paste(band,(48,148))


def stop():
    label(48,511,'Bus stop zigzag',32,bold=True)
    label(1081,520,'Russia    /    Marking 1.17.1',24)
    chunks,park,_,network = build(MOS,{})
    stoppaint.place(MOS,(0,0,256,256),network,chunks,park,[],[bus_layer(MOS,[(128,121.3)])])
    zig = next(ch for ch in chunks if ch['m']=='line_yellow')
    band = asphalt(1464,180)
    draw = ImageDraw.Draw(band)
    path = [(round(732+70*(x-128)),round(180-70*(y-122.7))) for x,y,z in zig['n']]
    draw.line(path,fill='#f0c356',width=round(70*zig['w']),joint='curve')
    image.paste(band,(48,566))
    d.rectangle((48,746,1511,756),fill='#a7abac')


def details():
    image.paste(asphalt(390,244),(48,847))
    image.paste(asphalt(300,244),(460,847))
    image.paste(asphalt(732,244),(782,847))
    for j in range(6):
        image.paste(tex('bne_rp_red').resize((228,65)).transpose(Image.Transpose.ROTATE_90),(48+j*65,855))
    stencil = tex('bne_rp_cycle').resize((112,224))
    image.paste(stencil,(554,857),stencil)
    for j in range(4):
        art = tex('bne_rp_arrows').crop((j*256,0,(j+1)*256,512)).resize((110,220))
        image.paste(art,(818+183*j,859),art)
    for x,title in [(48,'Red and white crossing'),(460,'Cycle lane stencil'),(782,'Shared lane directions')]:
        label(x,1108,title,24,bold=True)


if __name__=='__main__':
    label(48,23,'Regional road markings',48,bold=True)
    label(49,89,'Overhead test tile    /    Curbside bays, yellow and white crossing, lane arrows and a cycle lane',25)
    label(1262,43,'BEAMNG.EARTH    /    56',20,'#147165',True)
    road()
    stop()
    label(48,776,'Paint details',32,bold=True)
    label(924,787,'Generated geometry and textures, shown outside the game',21)
    details()
    image.save('docs/road-paint.png')
