"""Build an offline 32-cell Tajik residential atlas. Segoe UI Bold is only used here."""
import copy,json,math,uuid
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont

NAME='bne_tj_homes'
SIGNS=('МАҒОЗА','НОНВОЙХОНА','ДОРУХОНА','ОШХОНА','ЧОЙХОНА','ҚАННОДӢ')
COLORS=(('#872530','#fff0bf','#e8a536','#247067'),('#115556','#fff0c1','#d59942','#ba3634'),
        ('#184263','#ffc766','#68bfc6','#fff3db'),('#793442','#efe1b9','#58ac95','#e07638'))

def rosette(d,x,y,r,n,palette):
    bg,light,gold,accent=palette
    for radius,col in [(r,gold),(.94*r,bg)]:
        d.ellipse((x-radius,y-radius,x+radius,y+radius),fill=col)
    def at(t,rad):return (x+math.cos(t)*rad*r,y+math.sin(t)*rad*r)
    for i in range(n):
        a=i*math.tau/n
        for w,l,c in [(2.98,.89,light),(1.96,.79,accent if i%2 else gold)]:
            d.polygon([at(a,.14),at(a-w/n,.52),at(a,l),at(a+w/n,.52)],c)
    for radius,col in [(.26,gold),(.185,accent),(.088,light)]:
        d.ellipse((x-radius*r,y-radius*r,x+radius*r,y+radius*r),fill=col)


def ornament(i):
    pal=COLORS[i]
    im=Image.new('RGB',(512,512),pal[0])
    d=ImageDraw.Draw(im)
    for r,c in [(12,pal[2]),(32,pal[1])]:d.rectangle((r,r,511-r,511-r),outline=c,width=7)
    for x in range(53,463,34):
        for y in (22,490):
            d.ellipse((x-5,y-5,x+5,y+5),pal[3])
            d.ellipse((y-5,x-5,y+5,x+5),pal[3])
    for x in (96,416):
        for y in (96,416):rosette(d,x,y,54,8,pal)
    rosette(d,256,256,171,(12,8,16,10)[i],pal)
    return im


def gate(i):
    wood=i<2
    bg=('#763d22','#482519','#193d41','#253347')[i]
    high=('#df9d58','#c5854f','#f9ca77','#e3d7af')[i]
    low='#321d18' if wood else '#0d1c28'
    im=Image.new('RGB',(512,512),bg)
    d=ImageDraw.Draw(im)
    for x in range(22,502,39 if wood else 54):
        d.line((x,0,x,512),low,5)
        d.line((x+5,0,x+5,512),high,2)
    for p in (20,42,56):
        d.rectangle((p,p,511-p,511-p),outline=low,width=11)
        d.rectangle((p+3,p+3,514-p,514-p),outline=high,width=4)
    for x in (93,419):
        for y in (95,417):
            rosette(d,x,y,31,8,(bg,high,high,low))
            if not wood:
                d.arc((x-48,y-48,x+48,y+48),0,315,high,width=6)
    for offset,c in ((4,low),(0,high)):
        for r in (150,177):
            points=[(256+math.cos(t*math.pi/4)*r+offset,256+math.sin(t*math.pi/4)*r+offset) for t in range(9)]
            d.line(points,c,6)
    rosette(d,256,256,127,8+i*2,(bg,high,high,low))
    return im


def masonry(seed,step,length):
    rng=np.random.default_rng(seed)
    im=Image.new('L',(512,512),169)
    d=ImageDraw.Draw(im)
    for row,y in enumerate(range(0,512,step)):
        x=-length*(row%2)/2
        while x<512:
            w=length+rng.integers(-length//4,length//4)
            d.rounded_rectangle((x,y,x+w-3,y+step-3),6,fill=int(rng.integers(202,250)))
            x+=w
    grains=np.asarray(im)+rng.normal(0,6,(512,512))
    return Image.fromarray(np.clip(grains,0,255).astype('uint8')).convert('RGB')


def build():
    root=Path('textures')
    atlas=Image.new('RGB',(4096,2048),'white')
    atlas.paste(Image.open(root/'bne_kg_homes.color.png'),(0,0))
    def paste(i,cell):
        atlas.paste(cell,((4*(i//16)+i%4)*512,i%16//4*512))
    for i,(label,bg) in enumerate(zip(SIGNS,['#194c79','#a04327','#076a58','#782530','#15545c','#a43958'])):
        im=Image.new('RGB',(512,128),bg)
        d=ImageDraw.Draw(im)
        d.rounded_rectangle((10,6,501,121),8,outline='#ffe6a3',width=4)
        for size in range(83,38,-1):
            font=ImageFont.truetype('segoeuib.ttf',size)
            if font.getlength(label)<460:break
        for ch in label+'ҒӢҚӮҲҶ':
            assert bytes(font.getmask(ch))!=bytes(font.getmask(chr(0x10ffff))),ch
        d.text((256,60),label,font=font,fill='#fff6d7',anchor='mm')
        paste((12,13,16,17,18,19)[i],im.resize((512,512)))
    for i,tile in enumerate((14,20,21,22)):
        paste(tile,ornament(i))
        paste(23+i,gate(i))
    paste(27,masonry(11,42,108))
    paste(28,masonry(45,65,122))
    paste(29,masonry(62,24,63))
    # A pierced floral concrete panel and a carved veranda frieze.
    lattice=Image.new('RGB',(512,512),'#38424a')
    d=ImageDraw.Draw(lattice)
    for x in range(0,513,128):
        for y in range(0,513,128):
            for r,c in ((79,'#91836f'),(72,'#fff3db'),(48,'#40434a')):
                d.polygon([(x-r,y),(x,y+r),(x+r,y),(x,y-r)],c)
            d.ellipse((x-20,y-20,x+20,y+20),'#ffefcc')
    paste(30,lattice)
    trim=Image.new('RGB',(512,96),'#583324')
    d=ImageDraw.Draw(trim)
    for i in range(6):rosette(d,46+i*84,48,39,8,COLORS[1])
    paste(31,trim.resize((512,512)))
    atlas.save(root/(NAME+'.color.png'))
    path=Path('server/ps_assets/materials.json')
    data=json.loads(path.read_bytes())
    obj=copy.deepcopy(data['bne_kg_homes'])
    obj.update(name=NAME,mapTo=NAME,persistentId=str(uuid.uuid5(uuid.NAMESPACE_URL,NAME)))
    stage=obj['Stages'][0]
    stage['baseColorMap']=stage['baseColorMap'].replace('bne_kg_homes',NAME)
    data[NAME]=obj
    path.write_bytes((json.dumps(data,indent=2,ensure_ascii=False)+'\n').encode())


if __name__=='__main__':build()
