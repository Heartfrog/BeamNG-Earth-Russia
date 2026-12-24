"""Carved tuff, floral cross stones, narrow windows and knotwork friezes."""
import math,copy,json,uuid
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFilter
NAME='bne_am_culture'
STONES=(4,5,6,8,9,10)

def relief(i):
    im=Image.new('L',(512,512),82)
    d=ImageDraw.Draw(im)
    def flower(x,y,r,n):
        for R,c in ((r,210),(r*.92,60),(r*.84,128)):
            d.ellipse((x-R,y-R,x+R,y+R),c)
        for j in range(n):
            def pt(a,s):
                t=(j+a)*math.tau/n
                return x+r*s*math.cos(t),y+r*s*math.sin(t)
            d.polygon([pt(.1,.17),pt(.1,.54),pt(.52,.83),pt(.88,.5)],224)
            d.polygon([pt(.1,.17),pt(.52,.83),pt(.88,.5)],161)
        d.ellipse((x-r*.21,y-r*.21,x+r*.21,y+r*.21),225)
    if i==15:flower(256,256,244,16)
    elif i==14:
        for x in (64,192,320,448):
            for y in (128,384):flower(x,y,62,8)
        for y in (25,238,276,490):d.line((0,y,512,y),210,14)
    else:
        k=STONES.index(i)
        for x,c in ((12,206),(24,55),(33,200),(78,194),(89,58)):
            d.rectangle((x,9+x//3,512-x,503-x//3),outline=c,width=7)
        for x in (55,457):
            for j in range(16):
                y=32+28*j
                d.line([(x,y),(x+20,y+14),(x,y+28),(x-20,y+14),(x,y)],222,5)
        d.arc((104,44,408,205),180,360,198,9)
        for x in (142,370):
            for y in (119,218,291):flower(x,y,29,6+2*(k%3))
        flower(256,391,84,8+k*2)
        for x,X in ((213,116),(299,396)):
            d.arc((min(x,X),247,max(x,X),343),0,180,209,9)
        for width,c in ((48,45),(37,231),(21,132),(9,212)):
            d.line([(256,72),(256,315)],c,width)
            d.line([(126,167),(386,167)],c,width)
        for x,y,dx,dy in ((256,76,1,0),(128,167,0,1),(384,167,0,1),(256,310,1,0)):
            d.line((x-40*dx,y-20*dy,x+40*dx,y+20*dy),227,13)
            for sign in (-1,1):flower(x+sign*38*dx,y+sign*20*dy,15,6)
        flower(256,167,30,8)
    a=np.array(im.filter(ImageFilter.GaussianBlur(1.3)),float)
    dy,dx=np.gradient(a)
    noise=np.random.default_rng(i).normal(0,6,a.shape)
    return Image.fromarray(np.clip(95+.67*a+2*dx+3*dy+noise,38,255).astype('uint8')).convert('RGB')

def build():
    root=Path('textures')
    atlas=Image.open(root/'bne_am_homes.color.png').convert('RGB')
    for i in STONES+(14,15):
        atlas.paste(relief(i),((i%4)*512,(i//4)*512))
    # Overlapping slate courses, with staggered joints and narrow shadow lines.
    slate=Image.new('RGB',(512,512),'#8e8984')
    d=ImageDraw.Draw(slate)
    for j in range(13):
        for l in range(-1,9):
            x=l*67+32*(j%2)
            v=210+(j*13+l*19)%35
            d.rectangle((x,40*j,x+64,40*j+36),(v,v,v))
            d.line((x,40*j+35,x+64,40*j+35),'#fffdf9',2)
    atlas.paste(slate,(1536,1024))
    for i in (12,13):
        im=Image.new('RGB',(512,512),'#282627')
        d=ImageDraw.Draw(im)
        if i==12:
            for x in range(40,500,108):d.line((x,0,x,512),'#655b50',13)
            for y in (130,265,400):d.line((0,y,512,y),'#594d43',6)
        else:
            for x in (12,262):
                d.rectangle((x,8,x+238,504),'#543424',outline='#94643e',width=14)
                for y in (32,262):
                    d.rectangle((x+22,y,x+216,y+205),outline='#a2734e',width=8)
                    d.polygon([(x+120,y+15),(x+192,y+99),(x+120,y+185),(x+44,y+99)],'#70462d')
                d.ellipse((x+91,230,x+145,274),outline='#dbb86d',width=8)
        atlas.paste(im,((i%4)*512,1536))
    atlas.save(root/(NAME+'.color.png'))
    path=Path('server/ps_assets/materials.json')
    data=json.loads(path.read_bytes())
    obj=copy.deepcopy(data['bne_am_homes'])
    obj.update(name=NAME,mapTo=NAME,persistentId=str(uuid.uuid5(uuid.NAMESPACE_URL,NAME)))
    obj['Stages'][0]['baseColorMap']=obj['Stages'][0]['baseColorMap'].replace('bne_am_homes',NAME)
    data[NAME]=obj
    path.write_bytes((json.dumps(data,indent=2,ensure_ascii=False)+'\n').encode())

if __name__=='__main__':build()
