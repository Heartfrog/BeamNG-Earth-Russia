"""Generate Tajik checkpoint panels. All scripts are baked for clients without system fonts."""
import math
from PIL import Image,ImageDraw,ImageFont
from make_am_border import build,persian

NAME='bne_tj_border'
HOME='ТОҶИКИСТОН'
CONTROL='НАЗОРАТИ САРҲАДӢ'
BOARDS={
    'UZ':('ӮЗБЕКИСТОН','TOJIKISTON   •   O‘ZBEKISTON','CHEGARA NAZORATI'),
    'KG':('ҚИРҒИЗИСТОН','ТАЖИКСТАН   •   КЫРГЫЗСТАН','ЧЕК АРА КӨЗӨМӨЛҮ'),
    'CN':('ЧИН','塔吉克斯坦   •   中国','边防检查'),
    'AF':('АФҒОНИСТОН','تاجیکستان   •   افغانستان','کنترول سرحدی')}


def board(first,second,control,closed,rtl):
    im=Image.new('RGB',(1024,256),'#105146' if control else '#123850')
    d=ImageDraw.Draw(im)
    d.rounded_rectangle((15,15,1008,240),radius=14,outline='#f6f1dd',width=5)
    d.line((60,128,964,128),'#619489',3)
    for text,cy,col in [(first,73,'white'),(second,182,'#ffdf92')]:
        face='segoeuib.ttf'
        if any('\u0600'<=c<='\u06ff' for c in text):
            # Convert the logical Dari line once, including the order of the country names.
            text=persian(text)
            face='arialbd.ttf'
        elif any('\u4e00'<=c<='\u9fff' for c in text):face='msyhbd.ttc'
        f=ImageFont.truetype(face,118,layout_engine=ImageFont.Layout.BASIC)
        missing=bytes(f.getmask('\U0010ffff'))
        for c in set(text):
            if not c.isspace() and (not f.getmask(c).getbbox() or bytes(f.getmask(c))==missing):
                raise ValueError(f'{face} missing {c}')
        l,t,r,b=f.getbbox(text)
        mask=Image.new('L',(r-l,b-t))
        ImageDraw.Draw(mask).text((-l,-t),text,font=f,fill=255)
        h=min(81,round(1.28*mask.height*927/mask.width))
        w=min(927,round(mask.width*h/mask.height))
        im.paste(col,(512-w//2,cy-h//2),mask.resize((w,h),Image.Resampling.LANCZOS))
    return im


def ornament():
    gold='#f1bc3c'
    im=Image.new('RGB',(1024,256),'#fffcf2')
    d=ImageDraw.Draw(im)
    for x,X in ((0,369),(655,1024)):
        d.rectangle((x,0,X,76),'#be2334')
        d.rectangle((x,180,X,256),'#13784e')
        for cx in range(x+48,X,92):
            for h,c in ((42,gold),(24,'#fffcf2'),(12,'#13784e')):
                d.polygon([(cx-h,128),(cx,128-h),(cx+h,128),(cx,128+h)],fill=c)
    for i in range(-3,4):
        a=i*math.pi/7
        x,y=512+122*math.sin(a),145-116*math.cos(a)
        d.polygon([(x+r*math.sin(t*math.pi/5),y-r*math.cos(t*math.pi/5))
                   for t,r in enumerate([17,7]*5)],gold)
    d.polygon([(426,118),(471,154),(512,91),(553,154),(598,118),(574,188),(450,188)],gold)
    for x,y in ((427,119),(512,91),(597,119)):d.ellipse((x-10,y-10,x+10,y+10),gold)
    for y in (199,219):d.rounded_rectangle((438,y,586,y+11),5,gold)
    return im

if __name__=='__main__':
    build(NAME,BOARDS,HOME,CONTROL,restricted=(),renderer=board,extras={12:ornament()})
