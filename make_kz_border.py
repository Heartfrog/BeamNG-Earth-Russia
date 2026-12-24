"""Bake Kazakh border signs. Only regeneration needs Segoe UI Bold and Microsoft YaHei Bold."""
from PIL import Image,ImageDraw,ImageFont
from make_am_border import build
import math

NAME='bne_kz_border'
HOME='ҚАЗАҚСТАН'
CONTROL='ШЕКАРАЛЫҚ БАҚЫЛАУ'
BOARDS={
    'RU':('РЕСЕЙ','КАЗАХСТАН   •   РОССИЯ','ПОГРАНИЧНЫЙ КОНТРОЛЬ'),
    'CN':('ҚЫТАЙ','哈萨克斯坦   •   中国','边防检查'),
    'KG':('ҚЫРҒЫЗСТАН','КАЗАКСТАН   •   КЫРГЫЗСТАН','ЧЕК АРА КӨЗӨМӨЛҮ'),
    'UZ':('ӨЗБЕКСТАН','QOZOG‘ISTON   •   O‘ZBEKISTON','CHEGARA NAZORATI'),
    'TM':('ТҮРІКМЕНСТАН','GAZAGYSTAN   •   TÜRKMENISTAN','SERHET GÖZEGÇILIGI')}
GOLD='#ffce54'

def ornament():
    im=Image.new('RGB',(1024,256),'#008bb2')
    d=ImageDraw.Draw(im)
    for y in (24,232):d.line((0,y,1024,y),GOLD,8)
    for x in range(128,1024,256):
        for h in (-1,1):
            for v in (-1,1):
                points=[(x,128)]
                for i in range(65):
                    t=-2.32+i*.1
                    r=51-i*.58
                    points.append((x+h*(69+r*math.cos(t)),128+v*(46-r*math.sin(t))))
                d.line(points,GOLD,13,joint='curve')
    return im

def board(first,second,control,closed,rtl):
    im=Image.new('RGB',(1024,256),'#005665' if control else '#0b3960')
    d=ImageDraw.Draw(im)
    d.rounded_rectangle((14,14,1009,241),radius=17,outline='#fffaf0',width=5)
    d.line((58,129,966,129),'#43879b',3)
    for text,cy,col in [(first,74,'white'),(second,182,'#ffdf92')]:
        font='msyhbd.ttc' if any('\u4e00'<=c<='\u9fff' for c in text) else 'segoeuib.ttf'
        f=ImageFont.truetype(font,110,layout_engine=ImageFont.Layout.BASIC)
        missing=bytes(f.getmask('\U0010ffff'))
        for c in set(text):
            if not c.isspace() and bytes(f.getmask(c))==missing:
                raise ValueError(f'{font} missing {c}')
        l,t,r,b=f.getbbox(text)
        mask=Image.new('L',(r-l,b-t))
        ImageDraw.Draw(mask).text((-l,-t),text,font=f,fill=255)
        H=min(78,round(1.34*mask.height*932/mask.width))
        W=min(932,round(mask.width*H/mask.height))
        mask=mask.resize((W,H),Image.Resampling.LANCZOS)
        im.paste(col,(512-W//2,cy-H//2),mask)
    return im

if __name__=='__main__':
    build(NAME,BOARDS,HOME,CONTROL,restricted=(),renderer=board,extras={12:ornament()})
