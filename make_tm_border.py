"""Bake bilingual Turkmen checkpoint boards and a carpet band for the booths."""
from PIL import Image,ImageDraw
from make_tj_border import board
from make_am_border import build

NAME='bne_tm_border'
HOME='TÜRKMENISTAN'
CONTROL='SERHET GÖZEGÇILIGI'
BOARDS={
    'KZ':('GAZAGYSTAN','ТҮРІКМЕНСТАН   •   ҚАЗАҚСТАН','ШЕКАРАЛЫҚ БАҚЫЛАУ'),
    'UZ':('ÖZBEGISTAN','TURKMANISTON   •   OʻZBEKISTON','CHEGARA NAZORATI'),
    'AF':('OWGANYSTAN','ترکمنستان   •   افغانستان','کنترول سرحدی'),
    'IR':('EÝRAN','ترکمنستان   •   ایران','کنترل مرزی')}


def ornament():
    green,red,cream,gold,ink='#006747','#a21e32','#fff3ce','#e8b359','#431727'
    im=Image.new('RGB',(1024,256),green)
    d=ImageDraw.Draw(im)
    for y,h,c in [(18,220,gold),(25,206,ink),(32,192,red)]:
        d.rectangle((0,y,1023,y+h-1),c)
    for x in range(112,1024,200):
        for r,c in [(86,ink),(78,cream),(69,red),(51,gold),(43,green),(24,cream),(14,red)]:
            h=r//2
            d.polygon([(x+a,128+b) for a,b in ((-h,-r),(h,-r),(r,-h),(r,h),
                       (h,r),(-h,r),(-r,h),(-r,-h))],c)
        for k in (-1,1):
            for j in (-1,1):
                a,b=x+k*94,128+j*62
                d.polygon([(a,b-22),(a+16,b),(a,b+22),(a-16,b)],gold)
    return im


if __name__=='__main__':
    build(NAME,BOARDS,HOME,CONTROL,restricted=(),renderer=board,extras={12:ornament()})
