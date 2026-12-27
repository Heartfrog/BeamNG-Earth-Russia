"""Bake the Silk Road atlas. Original ornament drawn from geometric primitives."""
from PIL import Image,ImageDraw,ImageFont
import numpy as np
import math,copy,json,uuid
from pathlib import Path

MAT='bne_uz_silk'
ink='#102f58';sea='#0b918e';ivory='#fff1c7';sky='#6bd9cb';gold='#e2a33c'
def star(d,x,y,r,n,colors):
    for j,c in enumerate(colors):
        pts=[(x+r*math.cos(a)*(1 if i%2==0 else .63),y+r*math.sin(a)*(1 if i%2==0 else .63))
            for i,a in enumerate(np.arange(n*2)*math.pi/n+j*.19)]
        d.polygon(pts,c,outline=ink,width=2)
        r*=.68

def arch(d,x,b,w,h,c):
    y=b-h*.63
    outline=[(x-w,b),(x-w,y)]
    for u in np.linspace(-1,1,50):
        outline.append((x+u*w,y-h*.37*max(0,1-abs(u)**1.2)**.55))
    d.polygon(outline+[(x+w,y),(x+w,b)],c)

def tile(i):
    rng=np.random.default_rng(i+841)
    im=Image.new('RGB',(512,512),'white')
    d=ImageDraw.Draw(im)
    if i==0:
        for j,y in enumerate(range(0,512,16)):
            for x in range(-24*(j%2),512,48):
                grey=int(rng.integers(215,255))
                d.rectangle((x,y,x+47,y+15),(grey,grey,grey),outline='#b8aa97')
    if i in (1,2,3,6,8,9,10,11,12):
        colors=[sea,ivory,ink,gold,sky] if i%2 else [ink,sky,ivory,sea,gold]
        d.rectangle((0,0,512,512),colors[0])
        size=64 if i in (1,3,9) else 128
        for j in range(-1,10):
            for l in range(-1,10):
                x=j*size;y=l*size
                if x>600 or y>600:continue
                d.polygon([(x-size*.49,y),(x,y-size*.49),(x+size*.49,y),(x,y+size*.49)],outline=ivory,width=4)
                star(d,x,y,size*.4,8,colors[1:])
                star(d,x+size/2,y+size/2,size*.34,6,colors[-2:]+[ivory])
        if i in (2,3):
            for j,c in enumerate([gold,ink,ivory,sea,ink]):
                for y in [10+j*12,502-j*12]:d.line((0,y,512,y),c,width=11)
        if i in (6,8,9):
            for k,c in enumerate([ivory,ink,sky,gold,ink]):
                d.rectangle((k*9,k*9,511-k*9,511-k*9),outline=c,width=8)
            for j,c in enumerate([ivory,ink,sky,ink,'#213143','#101f30']):arch(d,256,477,199-j*13,414-j*15,c)
            if i==6:
                arch(d,256,477,89,216,gold);arch(d,256,477,81,207,'#734524')
                for x in (214,298):star(d,x,399,38,8,[gold,'#512a1d',ivory])
            if i==9:
                for x in (102,410):
                    star(d,x,106,62,14,[gold,ivory,sea])
                    d.ellipse((x-22,84,x+22,128),gold)
        if i in (10,11,12):
            star(d,256,256,253,[8,12,10][i-10],[ivory,ink,gold,sea,sky,ink,ivory])
    if i in (4,5):
        d.rectangle((0,0,512,512),'#3a2118')
        for x in range(18,491,40):
            d.rectangle((x,24,x+38,482),rng.choice(['#995834','#87502d','#a86a37']),outline='#573219',width=3)
        for x in (32,256,480):d.rectangle((x-11,18,x+11,495),'#542e19')
        for y in (37,247,474):d.rectangle((12,y-16,500,y+16),'#66351f')
        for x in (144,368):
            for y in (146,354):
                if i==4:
                    d.rectangle((x-93,y-84,x+93,y+84),'#243640')
                    for j in range(-80,90,28):d.line((x+j,y-84,x+j,y+84),'#b27c46',8)
                    for j in range(-80,90,38):d.line((x-95,y+j,x+95,y+j),'#ac7a43',7)
                else:star(d,x,y,92,8,['#daa659','#61371d','#b27939','#542910'])
    if i==13:
        for y in range(0,512,32):
            d.rectangle((0,y,511,y+30),'#b46f37' if y%64 else '#fce7b8')
    if i in (14,15):
        d.rectangle((0,0,512,512),'#b89969')
        for j in range(4):
            x=64+128*j
            for k,c in enumerate(['#eed8aa','#715239','#271e1d']):arch(d,x,479,63-k*9,449-k*20,c)
            if i==15:d.rectangle((x-37,243,x+37,480),'#8b5530')
        d.rectangle((0,9,512,34),'#faf0c8')
    p=np.asarray(im).astype('int16')
    if i!=7:
        p+=rng.integers(-6,7,(128,128,1),dtype=np.int16).repeat(4,0).repeat(4,1)
    return Image.fromarray(np.clip(p,0,255).astype('uint8'))

def build():
    im=Image.new('RGB',(2048,2048))
    for i in range(16):im.paste(tile(i),(i%4*512,i//4*512))
    im.save('textures/'+MAT+'.color.png')
    path=Path('server/ps_assets/materials.json')
    data=json.loads(path.read_bytes())
    obj=copy.deepcopy(data['bne_uz_tashkent'])
    obj.update(name=MAT,mapTo=MAT,persistentId=str(uuid.uuid5(uuid.NAMESPACE_URL,MAT)))
    stage=obj['Stages'][0]
    stage['baseColorMap']=stage['baseColorMap'].replace('bne_uz_tashkent',MAT)
    data[MAT]=obj
    path.write_bytes((json.dumps(data,indent=2,ensure_ascii=False)+'\n').encode())

if __name__=='__main__':build()
