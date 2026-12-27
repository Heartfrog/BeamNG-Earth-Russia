"""Bake Uzbek apartment mosaics, courtyard gates and shopfronts into one shared atlas."""
import copy,json,math,uuid
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import numpy as np
from make_tj_homes import masonry,rosette,gate

NAME='bne_uz_homes'
SIGNS=('DOʻKON','NONVOYXONA','DORIXONA','OSHXONA','CHOYXONA','BOZOR')
PALETTES=(('#0c5063','#f7e7bf','#edb447','#2ab1a0'),('#26466b','#fff1d9','#dc6741','#6eb3bc'),
          ('#842d3b','#ffe5a0','#f18435','#256677'),('#103865','#d9ecdc','#e4a93a','#2ca6af'))


def mural(i):
    pal=PALETTES[i]
    dark,pale,gold,blue=pal
    im=Image.new('RGB',(512,512),dark)
    d=ImageDraw.Draw(im)
    def disk(x,y,r,color):
        d.ellipse((x-r,y-r,x+r,y+r),color)
    def diamond(x,y,w,h,color):
        d.polygon([(x-w,y),(x,y-h),(x+w,y),(x,y+h)],color)
    if i==0: # cotton branch and sunrise
        for r,c in [(145,blue),(127,dark),(115,pale),(105,gold)]:
            disk(256,169,r,c)
        for j in range(6):
            pts=[(x,246+j*34+45*math.sin(x/102+j*.55)) for x in range(512)]
            d.polygon([(0,512),*pts,(512,512)],(dark,blue,pale)[j%3])
        for x,y,t in [(150,310,-1),(345,254,1),(218,177,-1)]:
            d.line([(258,498),(260,375),(x,y+30)],dark,20)
            d.polygon([(x,y+63),(x-96,y-17),(x,y+13),(x+92,y-23)],dark)
            for a,b in [(-37,0),(40,-6),(0,-28),(3,12)]:
                disk(x+a,y+b,36,dark)
                disk(x+a,y+b,30,pale)
            diamond(x,y+49,23,19,gold)
    elif i==1: # tiled skyline
        for j in range(16):
            v=math.pi*j/16
            d.polygon([(261,202),(261+560*math.cos(v),202-560*math.sin(v)),
                       (261+560*math.cos(v+.099),202-560*math.sin(v+.099))],blue)
        disk(261,202,84,gold)
        for x,y,r,c in [(142,293,77,pale),(390,296,93,dark),(240,349,126,blue)]:
            d.rectangle((x-r,y,x+r,512),c)
            disk(x,y,r,c)
            d.polygon([(x,y-r-45),(x-r*.7,y-r*.62),(x+r*.7,y-r*.62)],c)
            for j in (-1,0,1):d.rounded_rectangle((x+j*r*.59-r*.18,y,x+j*r*.59+r*.18,514),15,dark if c==blue else blue)
        for x,y in [(93,128),(423,89)]:
            d.polygon([(x-19,y),(x+19,y),(x+39,503),(x-39,503)],pale)
            d.rectangle((x-28,y,x+28,y+32),gold)
            d.polygon([(x-32,y),(x,y-41),(x+32,y)],dark)
            for j in range(y+68,500,52):d.rectangle((x-25,j,x+25,j+12),gold)
    elif i==2: # woven ikat
        for x in range(25,560,116):
            for y in range(-120,724,218):
                for r,c in ((111,pale),(88,blue),(68,dark),(40,gold),(21,pale)):
                    diamond(x,y+((x//116)%2)*109,r*.52,r,c)
        arr=np.asarray(im)
        im=Image.fromarray(np.take_along_axis(arr,(np.arange(512)[:,None]+np.random.default_rng(11).integers(-9,10,512))[:,:,None]%512,axis=0))
        d=ImageDraw.Draw(im)
    else:
        for x in range(0,550,128):
            for y in range(0,550,128):
                rosette(d,x,y,78,8,pal)
        for y in (143,369):rosette(d,256,y,128,12,pal)
    for r,c,w in [(3,pale,8),(14,blue,13),(27,gold,6)]:
        d.rectangle((r,r,511-r,511-r),outline=c,width=w)
    for x in range(22,505,26):
        for y in (18,494):diamond(x,y,9,6,pale)
    # Small individual ceramic tesserae with a recessed grout line.
    rng=np.random.default_rng(814+i)
    light=rng.normal(.98,.061,(64,64)).repeat(8,0).repeat(8,1)
    light[::8]*=.76
    light[:,::8]*=.76
    return Image.fromarray(np.clip(np.asarray(im)*light[:,:,None],0,255).astype('B'))


def build():
    root=Path('textures')
    atlas=Image.open(root/'bne_tj_homes.color.png').convert('RGB')
    def paste(t,im):
        atlas.paste(im.resize((512,512),Image.Resampling.LANCZOS),((4*(t//16)+t%4)*512,(t%16//4)*512))
    for i,t in enumerate((14,20,21,22)):
        paste(t,mural(i))
        panel=gate(i)
        d=ImageDraw.Draw(panel)
        for x in (60,452):
            for y in range(66,476,47):
                d.polygon([(x-13,y),(x,y-21),(x+13,y),(x,y+21)],'#e2ae56' if i>=2 else '#bb7642')
        if i==3:
            d.arc((57,56,455,410),180,360,'#ebbf69',10)
            d.arc((57,103,455,457),0,180,'#ebbf69',10)
        paste(23+i,panel)
    for i,(label,bg) in enumerate(zip(SIGNS,['#21558a','#a04e29','#12794e','#882134','#126271','#af4325'])):
        im=Image.new('RGB',(640,152),bg)
        d=ImageDraw.Draw(im)
        f=ImageFont.truetype('segoeuib.ttf',82)
        assert all(bytes(f.getmask(c))!=bytes(f.getmask(chr(0x10ffff))) for c in label)
        d.rounded_rectangle((8,8,631,143),11,outline='#ffd993',width=5)
        if i==2:
            d.rectangle((44,62,130,88),'white')
            d.rectangle((74,33,100,117),'white')
        d.text((374 if i==2 else 320,72),label,font=f,fill='white',anchor='mm')
        paste((12,13,16,17,18,19)[i],im)
    paste(29,masonry(821,22,59))
    # Pierced eight-pointed sun screens.
    screen=Image.new('RGB',(512,512),'#48505a')
    d=ImageDraw.Draw(screen)
    for x in range(0,513,128):
        for y in range(0,513,128):
            for r,c in [(89,'#ab9980'),(81,'#fff2cd'),(58,'#47515c')]:
                pts=[(x+(r if j%2==0 else .65*r)*math.cos(j*math.pi/8),
                      y+(r if j%2==0 else .65*r)*math.sin(j*math.pi/8)) for j in range(16)]
                d.polygon(pts,c)
            d.ellipse((x-13,y-13,x+13,y+13),'#ffe7c2')
    paste(30,screen)
    atlas.save(root/(NAME+'.color.png'))
    path=Path('server/ps_assets/materials.json')
    data=json.loads(path.read_bytes())
    obj=copy.deepcopy(data['bne_tj_homes'])
    obj.update(name=NAME,mapTo=NAME,persistentId=str(uuid.uuid5(uuid.NAMESPACE_URL,NAME)))
    stage=obj['Stages'][0]
    stage['baseColorMap']=stage['baseColorMap'].replace('bne_tj_homes',NAME)
    data[NAME]=obj
    path.write_bytes((json.dumps(data,indent=2,ensure_ascii=False)+'\n').encode())

if __name__=='__main__':build()
