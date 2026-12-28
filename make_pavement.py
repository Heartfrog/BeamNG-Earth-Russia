"""Deterministic pavement albedos and edge masks. Regenerate offline with NumPy and Pillow."""
import json
import math
from pathlib import Path
import random
import uuid

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent
PREFIX = 'bne_wear_var_rs_'
MATS = ROOT/'server/ps_assets/materials.json'
ASSETS = '/levels/beamng_earth/art/shapes/beamngEarth/'
STYLES = ['new','standard','weathered','repaired','poor','poor2','concrete','slabs','broken','broken2',
          'setts','cobbles','pavers','gravel','earth','worn','blend']


def noise(size, sx, sy=None):
    """Bicubic value noise with periodic edges, including at the mipmap seam."""
    w,h = size
    nx,ny = max(2,round(w/sx)),max(2,round(h/(sy or sx)))
    values = np.pad(rng.standard_normal((ny,nx),dtype=np.float32),2,mode='wrap')
    return np.asarray(Image.fromarray(values).resize(size,Image.Resampling.BICUBIC,
                      box=(2,2,2+nx,2+ny)))


def clamp(x):
    return np.clip(x,0,1)


def stone_grid(im,kind):
    w,h = im.size
    d = ImageDraw.Draw(im)
    rough = kind=='cobbles'
    cols,rows = (21,90) if rough else ((17,136) if kind=='setts' else (20,80))
    for j in range(-1,rows+1):
        for i in range(-1,cols+1):
            x,y = (i+.5*(j%2))*w/cols, j*h/rows
            # Every brick repeats at its wrapped position.
            r = random.Random((j%rows)*cols+(i%cols))
            base = r.choice([112,117,127,135,146,158])
            red = (i+j)%5==0 or (j//4)%5==0
            c = (base+8,base+3,base-4) if kind!='pavers' or not red else (153,99,77)
            rad = r.randint(5,11) if rough else (3 if kind=='setts' else 1)
            drift = 2.5 if rough else .55
            a = x+r.uniform(-drift,drift)
            b = y+r.uniform(-drift,drift)
            rect = (a+1,b+1,a+w/cols-1,b+h/rows-1)
            d.rounded_rectangle(rect,rad,fill=tuple(k+23 for k in c))
            d.rounded_rectangle((rect[0]+1,rect[1]+1,rect[2],rect[3]),rad,fill=c)


def crack(d,a,b,size=1,branch=1,sealed=False):
    """Displace the crack at successively finer scales and branch from its actual vertices."""
    pts = [a,b]
    while len(pts)<256:
        if math.dist(pts[0],pts[1])<5:
            break
        out = []
        for (x,y),(X,Y) in zip(pts,pts[1:]):
            k = rand.uniform(-.17,.17)
            out.extend([(x,y),((x+X)/2-(Y-y)*k,(y+Y)/2+(X-x)*k)])
        pts = out+[pts[-1]]
    dark = (44,43,42) if sealed else (52,49,45)
    d.line(pts,fill=(92,87,81),width=size+2,joint='curve')
    d.line(pts,fill=dark,width=size,joint='curve')
    if branch and len(pts)>6:
        for _ in range(rand.randint(1,3)):
            x,y = rand.choice(pts[2:-2])
            l = min(96,math.dist(a,b)*.42)
            crack(d,(x,y),(x+rand.uniform(-l,l),y+rand.uniform(-l,l)),max(1,size-1),branch-1)


def chip(d,x,y,rx,ry,exposed=False):
    # Crumbled lip, shadow and irregular light aggregate in a shallow spall.
    pts = []
    for i in range(24):
        a = i*math.pi/12
        r = rand.uniform(.68,1.3)
        pts.append((x+math.cos(a)*r*rx,y+math.sin(a)*r*ry))
    d.polygon(pts,(167,157,140) if exposed else (115,108,97))
    d.polygon([(a,b-2) for a,b in pts],(65,62,55))
    d.polygon([(x+.84*(a-x),y+.78*(b-y)) for a,b in pts],(108,101,89) if exposed else (79,74,68))
    for _ in range(int(rx*ry*.18)):
        dx,dy = rand.uniform(-1,1),rand.uniform(-1,1)
        if dx*dx+dy*dy>1:
            continue
        q = rand.randint(50,160)
        i,j = x+rx*dx,y+ry*dy
        d.ellipse((i,j,i+rand.randint(1,4),j+rand.randint(1,4)),(q+8,q+3,q-4))


def repair(d,x,y,w,h):
    corners = [(a+rand.uniform(-3,3),b+rand.uniform(-3,3)) for a,b in
               ((x,y),(x+w,y),(x+w,y+h),(x,y+h))]
    c = rand.randint(57,91)
    d.polygon(corners,(c,c+1,c+1),outline=(44,44,43),width=3)
    if rand.random()<.7:
        d.line((x+6,y+4,x+6,y+h-4),fill=(c+13,c+12,c+11),width=2)


def panels(im,kind):
    w,h = im.size
    d = ImageDraw.Draw(im)
    broken = kind.startswith('broken')
    slab = kind!='concrete'
    step = h//(6 if slab else 4)
    # Two slabs across a typical local road. Keep the end of the texture inside a slab.
    for row in range(-1,h//step):
        y = step//2+row*step
        for side in (0,1):
            x = side*w//2
            var = random.Random((row%(h//step))*2+side+8).randint(-13,12) if slab else 0
            c = (132 if broken else (147 if slab else 163))+var
            d.rectangle((x,y,x+w//2,y+step),(c+4,c+1,c-5))
    for y in range(step//2,h,step):
        gap = 5 if broken else (3 if slab else 2)
        for p,q in ((0,w//2),(w//2,w)):
            Y = y+(rand.randint(-5,5) if broken else 0)
            d.line((p,Y+gap,q,Y+gap),(186,182,168),2)
            d.line((p,Y,q,Y),(71,70,64),gap+2)
            d.line((p,Y,q,Y),(44,44,41),gap)
            if broken:
                for _ in range(rand.randint(2,7)):
                    chip(d,rand.randint(p,q),Y,rand.randint(7,36),rand.randint(4,18),True)
                i = rand.choice([p,q])
                chip(d,i,Y,rand.randint(18,45),rand.randint(20,57),True)
                k = 1 if i==p else -1
                crack(d,(i,Y+rand.randint(40,167)),(i+k*rand.randint(60,190),Y),3,2)
            if slab and rand.random()<.7:
                i = rand.randint(p,q)
                crack(d,(i,Y),(i+rand.uniform(-90,90),Y+rand.randint(48,220)),2)
    d.line((w//2,0,w//2,h),(64,63,57),5 if slab else 2)
    if broken:
        for _ in range(23):
            y = rand.randint(50,h-50)
            chip(d,w//2,y,rand.randint(4,22),rand.randint(8,38),True)
        for _ in range(9):
            x,y = rand.randint(30,w-30),rand.randint(300,h-300)
            crack(d,(x,y),(x+rand.uniform(-170,170),y+rand.uniform(100,260)),rand.randint(1,4),2)
        for _ in range(3):
            repair(d,rand.randint(40,w-160),rand.randint(120,h-270),rand.randint(60,130),rand.randint(42,147))
def tarmac(im,kind):
    w,h = im.size
    d = ImageDraw.Draw(im)
    poor = kind.startswith('poor')
    if poor or kind=='repaired':
        for _ in range(10 if poor else 6):
            x,y = rand.randint(18,w-160),rand.randint(100,h-395)
            repair(d,x,y,rand.randint(55,160),rand.randint(70,320))
        if not poor:
            repair(d,0,h//3,w*.82,53)
            repair(d,w*.72,h//3,41,h*.23)
        for _ in range(14 if poor else 5):
            x,y = rand.randint(15,w-15),rand.randint(210,h-430)
            crack(d,(x,y),(x+rand.randint(-205,205),y+rand.randint(160,380)),rand.randint(2,5),1,True)
    if poor:
        # Interconnected fatigue cracking concentrated in strips under the wheels.
        for k in range(7):
            x,y = rand.choice([110,277,491,654]),rand.randint(140,h-490)
            prev = []
            for j in range(9):
                curr = [(x+32*i+rand.uniform(-15,15),y+j*45+rand.uniform(-20,20)) for i in range(-2,3)]
                for i,p in enumerate(curr):
                    if prev:
                        crack(d,prev[i],p,rand.randint(1,3),0)
                    if i and rand.random()<.72:
                        crack(d,curr[i-1],p,rand.randint(1,2),0)
                prev = curr
            chip(d,x,y+180,rand.randint(14,37),rand.randint(19,52))
        for side in (10,w-10):
            for _ in range(35):
                chip(d,side,rand.randint(70,h-70),rand.randint(8,45),rand.randint(18,59))
    if kind=='weathered':
        for _ in range(9):
            x,y = rand.randint(0,w),rand.randint(160,h-390)
            crack(d,(x,y),(x+rand.randint(-160,160),y+rand.randint(63,258)),1)


def texture(kind):
    w,h = (768,3072) if kind in ('slabs','poor','poor2','broken','broken2','repaired') else (512,2048)
    size = (w,h)
    if kind=='blend':
        t = np.arange(256)/255
        f = np.minimum(1,np.minimum(t,1-t)*4)
        return Image.fromarray((255*f[:,None]*np.minimum(1,2*f)).astype('uint8')).convert('RGB')
    if kind=='worn':
        size = (64,1024)
        stamp = Image.new('RGB',size,(200,199,182))
        stamp.putalpha(Image.fromarray((clamp(.52+.34*noise(size,4,13)+.31*noise(size,1))*235).astype('uint8')))
        return stamp
    base = {'new':(57,60,64),'standard':(95,96,96),'weathered':(128,126,120),
            'repaired':(111,110,107),'poor':(119,115,108),'poor2':(103,102,99),
            'gravel':(154,140,119),'earth':(128,102,75)}
    im = Image.new('RGB',size,base.get(kind,(74,70,65)))
    granular = kind in ('gravel','earth')
    stones = kind in ('pavers','cobbles','setts')
    if kind in ('concrete','slabs','broken','broken2'):
        panels(im,kind)
    elif stones:
        stone_grid(im,kind)
    elif not granular:
        tarmac(im,kind)
    a = np.asarray(im).astype(np.float32)
    x = np.arange(w,dtype=np.float32)/w
    broad,fine = noise(size,w/5),noise(size,9)
    grit = rng.standard_normal((h,w),dtype=np.float32)
    gr = 8 if kind=='new' else 13
    shade = broad*(3.5 if kind=='new' else 7)+fine*4+noise(size,2)*5+grit*gr
    if granular:
        bend = noise(size,w*2,236)*.018
        path = np.abs(x-.5+bend)
        rut = np.exp(-((path-.158)/.064)**2)
        shade += 11*noise(size,4,110)*rut - 23*rut + 7*noise(size,44)
        shade += 9*clamp((path-.31)*7)
        if kind=='gravel':
            rock = noise(size,2.7)
            shade += 24*rock+clamp((rock-1.2)*2)*23
        else:
            grass = clamp((.07-path)*13+noise(size,12)*.26+broad*.32-.25)
            grass *= clamp(.52+.43*noise(size,1,4))
            a += grass[:,:,None]*np.array([-64,10,-41],np.float32)
    elif not stones:
        tracks = sum(np.exp(-((x-u)/.049)**2) for u in (.125,.375,.625,.875))
        shade += (noise(size,3,h/13)*3.3-6)*tracks
        if kind.startswith(('poor','broken')):
            dust = clamp((.14-np.minimum(x,1-x)+.036*fine)*8)
            a += dust[:,:,None]*np.array([12,6,-3],np.float32)
            shade += dust*noise(size,3)*14
    a += shade[:,:,None]
    # Small cross-section of the repeat is blended for continuous sampling on long roads.
    for k in range(12):
        b = (a[k]+a[-1-k])*.5
        weight = k/12.
        a[k] = weight*a[k]+(1-weight)*b
        a[-1-k] = weight*a[-1-k]+(1-weight)*b
    out = Image.fromarray(np.clip(a,0,255).astype('uint8'))
    if not stones:
        fade = np.minimum(x,1-x)
        ragged = kind.startswith(('poor','broken')) or granular
        opacity = clamp(fade*28-.18 + (.48*fine if ragged else np.zeros((h,1),np.float32)))
        opacity[:,[0,-1]] = 0
        out.putalpha(Image.fromarray((opacity*255).astype('uint8')))
    # Keep the original drawing coordinates and random sequence. Only the
    # export grid changes, so the terrain's normalized chip centres still match.
    if size==(768,3072):
        out = out.resize((1024,4096),Image.Resampling.LANCZOS)
    return out


def fresh_paint(mats):
    # Built-in line decals and the resurfacing ribbon can blend in either order.
    # The ribbon geometry already provides the silhouette, including each dash.
    name='bne_rs_fresh_white'
    grain=np.random.default_rng(105).normal(230,6,(512,128))
    albedo=np.clip(grain[:,:,None]+np.array([2,1,-4]),180,250).astype('uint8')
    Image.fromarray(albedo).save(ROOT/f'textures/{name}.color.png')
    stage=dict(baseColorMap=ASSETS+name+'.color.png',baseColorFactor=[1,1,1,1],
               roughnessFactor=.82,metallicFactor=0)
    mats[name]=dict(name=name,mapTo=name,version=1.5,persistentId=str(uuid.uuid5(uuid.NAMESPACE_URL,name)),
                    Stages=[stage],translucent=False,castShadows=False,**{'class':'Material'})


def generate():
    global rand,rng
    mats = json.loads(MATS.read_bytes())
    for i,kind in enumerate(STYLES):
        rand = random.Random(5700+i)
        rng = np.random.default_rng(5700+i)
        name = PREFIX+kind if kind not in ('blend','worn') else 'bne_rs_'+kind
        texture(kind).save(ROOT/f'textures/{name}.color.png',compress_level=4)
        opacity = {'new':.52,'standard':.42,'weathered':.32,'repaired':.56,'gravel':.83,'earth':.8,
                   'worn':1.,'blend':1.}.get(kind,.86)
        stage = dict(baseColorMap=ASSETS+name+'.color.png',baseColorFactor=[1,1,1,opacity],
                     roughnessFactor=.94,metallicFactor=0)
        if kind not in ('blend','worn'):
            stage.update(opacityDetailMap=ASSETS+'bne_rs_blend.color.png',opacityDetailMapUseUV=1,
                         detailOpacityMapStrength=1,detailScale=[1,1])
        mats[name] = dict(name=name,mapTo=name,version=1.5,persistentId=str(uuid.uuid5(uuid.NAMESPACE_URL,name)),
                          Stages=[stage],translucent=True,translucentZWrite=False,castShadows=False,
                          translucentRecvShadows=True,**{'class':'Material'})
        print(kind,flush=True)
    fresh_paint(mats)
    MATS.write_bytes((json.dumps(mats,indent=2,ensure_ascii=False)+'\n').encode())


if __name__=='__main__':
    generate()
