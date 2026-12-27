"""Bake two-sided Uzbek checkpoint lettering, including joined right-to-left Dari."""
from math import sin,cos,pi
from PIL import Image,ImageDraw
from make_tj_border import board
from make_am_border import build

NAME='bne_uz_border'
HOME='OʻZBEKISTON'
CONTROL='CHEGARA NAZORATI'
BOARDS={
    'KZ':('QOZOGʻISTON','ӨЗБЕКСТАН   •   ҚАЗАҚСТАН','ШЕКАРАЛЫҚ БАҚЫЛАУ'),
    'KG':('QIRGʻIZISTON','ӨЗБЕКСТАН   •   КЫРГЫЗСТАН','ЧЕК АРА КӨЗӨМӨЛҮ'),
    'TJ':('TOJIKISTON','ӮЗБЕКИСТОН   •   ТОҶИКИСТОН','НАЗОРАТИ САРҲАДӢ'),
    'AF':('AFGʻONISTON','ازبکستان   •   افغانستان','کنترول سرحدی'),
    'TM':('TURKMANISTON','ÖZBEGISTAN   •   TÜRKMENISTAN','SERHET GÖZEGÇILIGI')}

def ornament():
    im=Image.new('RGB',(1024,256),'#faf9ed')
    d=ImageDraw.Draw(im)
    blue,green,red,gold='#039cc7','#1e9962','#cd3044','#edbf56'
    for y,h,c in [(0,55,blue),(55,7,red),(194,7,red),(201,55,green)]:
        d.rectangle((0,y,1024,y+h),c)
    for x in range(32,1024,160):
        for radius,color in [(64,'#113967'),(55,blue),(43,'#faf9ed'),(34,green),(18,gold)]:
            d.polygon([(x+radius*cos(a*pi/8)*(1 if a%2==0 else .66),
                        128+radius*sin(a*pi/8)*(1 if a%2==0 else .66)) for a in range(16)],color)
        d.polygon([(x+80,101),(x+102,128),(x+80,155),(x+58,128)],gold)
    return im

if __name__=='__main__':
    build(NAME,BOARDS,HOME,CONTROL,restricted=(),renderer=board,extras={12:ornament()})
