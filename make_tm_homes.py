"""Bake 32 original stepped carpet compositions and matching metalwork for Turkmen homes."""
from pathlib import Path
import copy,json,uuid
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from make_tj_homes import masonry

ROOT=Path('textures')
MAT='bne_tm_homes'
ART='bne_tm_gols'
SIGNS=('DÜKAN','ÇÖREK','DERMANHANA','NAHARHANA','ÇAÝHANA','BAZAR')
PALETTES=[
    ('#9c2229','#501327','#fff0c7','#e6ac4d','#174d3d'),
    ('#712033','#331428','#f7e6ba','#d59941','#2f6652'),
    ('#1a5846','#112f31','#f6e3b3','#e6ad4d','#a22b2d'),
    ('#efdab0','#4b1921','#fff9dc','#c58b30','#236046')]
def medallion(d,x,y,r,i,pal):
    field,dark,cream,gold,leaf=pal
    # Nested polygonal guls. Mirror the stepped hooks across each quadrant.
    def poly(u,colour):
        a=u*(.4 if i%2 else .59)
        verts=[(-a,-u),(a,-u),(u,-a),(u,a),(a,u),(-a,u),(-u,a),(-u,-a)]
        if i%4==2:verts=[(0,-u),(u,0),(0,u),(-u,0)]
        if i%4==3:
            verts=[(-a,-u),(a,-u),(a,-a),(u,-a),(u,a),(a,a),(a,u),(-a,u),(-a,a),(-u,a),(-u,-a),(-a,-a)]
        d.polygon([(x+dx,y+dy) for dx,dy in verts],colour)
    for scale,c in ((1,dark),(.95,gold),(.88,dark),(.79,cream),(.72,leaf if i%3 else field)):
        poly(r*scale,c)
    for sx in (-1,1):
        for sy in (-1,1):
            def line(points,col,w):
                d.line([(x+sx*r*a,y+sy*r*b) for a,b in points],col,max(1,round(w*r)),joint='curve')
            c=cream if sx*sy>0 else gold
            if i%4==2:
                line([(.09,.48),(.09,.19),(.35,.19),(.35,.10)],c,.065)
            elif i%4==3:
                line([(.1,.6),(.1,.29),(.29,.29),(.29,.1),(.6,.1)],c,.066)
            else:
                line([(.13,.61),(.13,.19),(.51,.19),(.51,.39),(.32,.39),(.32,.30)],c,.071)
                line([(.25,.52),(.4,.52)],c,.053)
            if i%2==0:line([(.02,.82),(.02,.98)],dark,.038)
    for z,c in ((.285,dark),(.216,cream),(.134,gold if i%2 else field),(.055,dark)):
        v=z*r
        d.polygon([(x-v,y),(x,y-v),(x+v,y),(x,y+v)],c)

def carpet(seed):
    pal=PALETTES[seed%4]
    field,dark,cream,gold,leaf=pal
    layout=seed//4
    im=Image.new('RGB',(512,1024),field)
    d=ImageDraw.Draw(im)
    for inset,col,w in ((2,dark,52),(10,gold,4),(39,cream,3),(46,leaf,6),(55,gold,3)):
        d.rectangle((inset,inset,511-inset,1023-inset),outline=col,width=w)
    for x in range(32,493,32):
        for y in (26,997):medallion(d,x,y,12,layout,pal)
    for y in range(60,980,32):
        for x in (26,485):medallion(d,x,y,12,layout,pal)
    cols=1 if layout in (0,1,5,6) else 2
    rows=(3,2,5,4,6,3,2,5)[layout]
    step=888/rows
    radius=min(step*.436,172/cols)
    for j in range(rows):
        for col in range(cols):
            x=256+(col-(cols-1)/2)*188
            y=68+(j+.5)*step
            medallion(d,x,y,radius,layout+(j%2 if layout>3 else 0),pal)
    for j in range(1,rows):
        y=68+j*step
        for x in ((111,401) if cols==1 else (256,)):
            medallion(d,x,y,32 if cols==1 else 23,layout+2,(field,dark,gold,cream,field))
    # Restrained weave visible at street distance without noisy mipmaps.
    a=np.array(im,dtype=float)
    a[::5]*=.94;a[:,::5]*=.97
    return Image.fromarray(a.astype('B'))

def gate(i):
    pal=PALETTES[2]
    field=('#184637','#176456','#114739','#245943')[i]
    im=Image.new('RGB',(512,512),field)
    d=ImageDraw.Draw(im)
    for x in range(12,512,24):
        d.line((x,0,x,512),'#0e322d',4)
        d.line((x+4,0,x+4,512),'#45816a',2)
    for j,c,w in ((12,'#0b2d26',19),(32,'#ddb551',6),(52,'#b58a3e',3)):
        d.rectangle((j,j,511-j,511-j),outline=c,width=w)
    for x in (89,423):
        for y in (89,423):medallion(d,x,y,33,i+1,pal)
    for y in (117,395):
        for x in range(160,380,48):
            d.polygon([(x-18,y),(x,y-31),(x+18,y),(x,y+31)],'#d0a346')
    medallion(d,256,256,124,i,pal)
    return im

def build():
    # Share the unlabelled architectural tiles, keeping the night window layout identical.
    atlas=Image.open(ROOT/'bne_tj_homes.color.png').convert('RGB')
    def tile(t,img):
        atlas.paste(img.resize((512,512),Image.Resampling.LANCZOS),((4*(t//16)+t%4)*512,t%16//4*512))
    art=Image.new('RGB',(4096,4096))
    for i in range(32):art.paste(carpet(i),((i%8)*512,(i//8)*1024))
    art.save(ROOT/(ART+'.color.png'))
    for i,t in enumerate((14,20,21,22)):
        emblem=Image.new('RGB',(512,512),PALETTES[i][0])
        medallion(ImageDraw.Draw(emblem),256,256,246,i,PALETTES[i])
        tile(t,emblem)
        tile(23+i,gate(i))
    frieze=Image.new('RGB',(1024,96),'#174e3d')
    d=ImageDraw.Draw(frieze)
    for j in range(12):medallion(d,(j+.5)*1024/12,48,40,j%2,PALETTES[2])
    for y in (3,91):d.line((0,y,1024,y),'#d4a64c',5)
    tile(31,frieze)
    screen=Image.new('RGB',(512,512),'#404749')
    d=ImageDraw.Draw(screen)
    for y in range(0,513,128):
        for x in range(0,513,128):
            for r,c in ((92,'#a79879'),(85,'#fbf1d8'),(62,'#514f48'),(53,'#343943')):
                d.polygon([(x-r,y),(x,y-r),(x+r,y),(x,y+r)],c)
            d.rectangle((x-11,y-11,x+11,y+11),'#ddd2b6')
    tile(30,screen)
    tile(29,masonry(937,25,65))
    # Fine grey veins on the light architectural stone.
    y,x=np.mgrid[:512,:512]
    vein=np.sin(x*.031+y*.056+np.sin(y*.041+x*.024)*.8+np.cos(x*.071)*.1)
    value=249-10*(abs(vein)<.092)-5*vein**2
    value[::170]-=26;value[:,::255]-=22
    tile(1,Image.fromarray(np.stack((value,value,value-3),axis=-1).astype('B')))
    for i,(t,label) in enumerate(zip((12,13,16,17,18,19),SIGNS)):
        sign=Image.new('RGB',(768,180),('#115446','#8d3927','#087852','#91253a','#245a79','#176348')[i])
        d=ImageDraw.Draw(sign)
        d.rounded_rectangle((9,9,758,170),14,outline='#ffdda0',width=5)
        f=ImageFont.truetype('segoeuib.ttf',92)
        assert all(bytes(f.getmask(c))!=bytes(f.getmask(chr(0x10ffff))) for c in label)
        if i==2:
            d.rectangle((37,77,122,103),'white');d.rectangle((66,48,92,132),'white')
        d.text((434 if i==2 else 384,84),label,font=f,fill='white',anchor='mm')
        tile(t,sign)
    atlas.save(ROOT/(MAT+'.color.png'))
    base=Path('server/ps_assets')
    path=base/'materials.json'
    data=json.loads(path.read_bytes())
    for key,source in ((MAT,'bne_uz_homes'),(ART,'bne_uz_mosaics')):
        obj=copy.deepcopy(data[source])
        obj.update(name=key,mapTo=key,persistentId=str(uuid.uuid5(uuid.NAMESPACE_URL,key)))
        st=obj['Stages'][0]
        st['baseColorMap']=st['baseColorMap'].replace(source,key)
        data[key]=obj
    path.write_bytes((json.dumps(data,indent=2,ensure_ascii=False)+'\n').encode())
    path=base/'night.json'
    data=json.loads(path.read_bytes())
    data[MAT]=data['bne_uz_homes']
    path.write_bytes((json.dumps(data,indent=2)+'\n').encode())

if __name__=='__main__':build()
