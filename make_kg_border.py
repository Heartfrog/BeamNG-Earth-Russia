"""Kyrgyz checkpoint artwork. Fonts are needed only when rebuilding the atlas."""
from PIL import Image, ImageDraw
from make_am_border import build
from make_kz_border import board
import math

NAME='bne_kg_border'
HOME='КЫРГЫЗСТАН'
CONTROL='ЧЕК АРА КӨЗӨМӨЛҮ'
BOARDS={
    'KZ':('КАЗАКСТАН','ҚЫРҒЫЗСТАН   •   ҚАЗАҚСТАН','ШЕКАРАЛЫҚ БАҚЫЛАУ'),
    'UZ':('ӨЗБЕКСТАН','QIRG‘IZISTON   •   O‘ZBEKISTON','CHEGARA NAZORATI'),
    'TJ':('ТАЖИКСТАН','ҚИРҒИЗИСТОН   •   ТОҶИКИСТОН','НАЗОРАТИ САРҲАДӢ'),
    'CN':('КЫТАЙ','吉尔吉斯斯坦   •   中国','边防检查')}


def ornament():
    # A circular tündük over the snowline, centred on the booth apron.
    red,gold='#ad182c','#ffd05a'
    im=Image.new('RGB',(1024,256),red)
    d=ImageDraw.Draw(im)
    for flip in (False,True):
        def line(points,colour,width):
            d.line([(1024-x if flip else x,y) for x,y in points],colour,width,joint='curve')
        line([(0,170),(78,87),(135,145),(240,47),(364,161),(406,127)],gold,13)
        line([(0,208),(78,130),(164,208),(279,105),(380,207)],'#e74b3d',12)
        line([(156,122),(196,133),(240,109),(272,121),(301,100)],'#fff5d9',10)
    for y in (15,241):d.line((0,y,1024,y),gold,7)
    for i in range(40):
        a=i*math.pi/20
        def at(r,t):return (512+r*math.cos(t),128+r*math.sin(t))
        d.polygon([at(81,a-.066),at(106,a),at(81,a+.066)],gold)
    d.ellipse((431,47,593,209),gold)
    d.ellipse((442,58,582,198),red)
    for sign in (-1,1):
        for offset in (-15,0,15):
            pts=[(512+t,128+offset+sign*(.55*t+.003*t*t)) for t in range(-68,69)
                 if t*t+(offset+sign*(.55*t+.003*t*t))**2<73**2]
            d.line(pts,gold,8)
    return im


if __name__=='__main__':
    build(NAME,BOARDS,HOME,CONTROL,restricted=(),renderer=board,extras={12:ornament()})
