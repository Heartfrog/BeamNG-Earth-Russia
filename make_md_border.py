"""Two-sided Moldovan customs signage. Bake Latin Extended and Ukrainian lettering."""
from pathlib import Path
import json
from PIL import Image,ImageDraw,ImageFont
from make_am_border import build

NAME='bne_md_border'
DATA=json.loads(Path(__file__).with_name('server').joinpath('data/md_crossings.json').read_bytes())
PAIRS={s[3]:s[6] for s in DATA if s[2]=='RO'}
HOME='MOLDOVA'
CONTROL='CONTROL DE FRONTIERĂ'
BOARDS={name:('ROMÂNIA',name.upper()+'   •   '+other.upper(),'VAMĂ') for name,other in PAIRS.items()}
BOARDS['UA']=('UCRAINA','МОЛДОВА   •   УКРАЇНА','ПРИКОРДОННИЙ КОНТРОЛЬ')

def board(first,second,control=False,closed=False,rtl=False):
    im=Image.new('RGB',(1024,256),'#113d54' if control else '#143b83')
    d=ImageDraw.Draw(im)
    d.rounded_rectangle((14,14,1009,241),radius=16,outline='#fcfbec',width=5)
    for i,col in enumerate(('#3183e2','#ffd432','#e7353d')):
        d.rectangle((54+306*i,126,359+306*i,131),col)
    for text,cy,col in ((first,73,'white'),(second,181,'#ffe18b')):
        f=ImageFont.truetype('segoeuib.ttf',118,layout_engine=ImageFont.Layout.BASIC)
        for ch in set(text):
            if not ch.isspace() and (not f.getmask(ch).getbbox() or bytes(f.getmask(ch))==bytes(f.getmask(chr(0x10ffff)))):
                raise ValueError('Missing glyph '+ch)
        l,t,r,b=f.getbbox(text)
        mask=Image.new('L',(r-l,b-t))
        ImageDraw.Draw(mask).text((-l,-t),text,font=f,fill=255)
        h=min(82,round(1.25*mask.height*937/mask.width))
        w=min(937,round(mask.width*h/mask.height))
        im.paste(col,(512-w//2,cy-h//2),mask.resize((w,h),Image.Resampling.LANCZOS))
    return im

def motif():
    im=Image.new('RGB',(1024,256),'#f8efdf')
    d=ImageDraw.Draw(im)
    for y in (19,228):
        d.rectangle((0,y,1023,y+8),'#172c4a')
    for x in range(0,1025,128):
        for r,col in ((64,'#1c3765'),(54,'#b42234'),(36,'#fdf6ed'),(20,'#bc2139'),(10,'#e8ac31')):
            d.polygon(((x,128-r),(x+r,128),(x,128+r),(x-r,128)),fill=col)
        for y in (62,194):
            d.polygon(((x+64,y-23),(x+87,y),(x+64,y+23),(x+41,y)),fill='#19436f')
    return im

if __name__=='__main__':
    build(NAME,BOARDS,HOME,CONTROL,restricted=(),renderer=board,
          extras={18:motif(),19:board('VAMĂ','МИТНИЦЯ',True)})
