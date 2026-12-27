"""Build original Tashkent end-wall mosaics and the shared city atlas, offline."""
import json, uuid, math, copy
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import numpy as np

MAT='bne_uz_tashkent'
ART='bne_uz_mosaics'
PALETTES=[
'102b49 117985 74c5bc f6e8c4 dc9939 b54933','40283e a44339 dd8b53 ffefc2 62c0bc 176b74',
'163454 2167a3 84c7d3 fbf1d2 f4bd43 bd5033','223c3e 228573 8ec48e fcf2ce e5903e 983634',
'442442 88547f e1897c ffeacd ecb552 2c9190','173451 006571 29abc0 fbf6dc e9a034 dc523d',
'402b26 995335 eea844 fef1d8 a6cfc9 286777','2b344c 526295 84bdce f8ecd8 efb56e b74947']

def mosaic(i):
    # Each cell has an independent composition, symmetric border and hand-set ceramic colour jitter.
    rng=np.random.default_rng(83201+i)
    c=['#'+v for v in PALETTES[(i*3+2*(i//5))%8].split()]
    theme=i%5
    style=i//5
    im=Image.new('RGB',(512,768),c[0])
    d=ImageDraw.Draw(im)
    def star(x,y,r,n,k,f=.55,a=0):
        p=[(x+r*(1 if j%2==0 else f)*math.cos(t+a),y+r*(1 if j%2==0 else f)*math.sin(t+a))
           for j,t in enumerate(np.arange(n*2)*math.pi/n)]
        d.polygon(p,c[k],outline=c[0],width=3)
    def disc(x,y,r,k):
        d.ellipse((x-r,y-r,x+r,y+r),c[k],outline=c[0],width=3)
    def poly(points,k):d.polygon(points,c[k],outline=c[0],width=3)
    def diamond(x,y,w,h,k):poly([(x-w,y),(x,y-h),(x+w,y),(x,y+h)],k)
    def flower(x,y,r,n):
        for k in [4,1,3,2,5]:
            star(x,y,r,n,k,.62,math.pi/n if k%2 else 0)
            r*=.77
        disc(x,y,r*.62,4)
    def arc(x,y,w,h,k):
        d.rectangle((x-w,y,x+w,y+h),c[k])
        d.pieslice((x-w,y-w*1.44,x+w,y+w*1.44),180,360,c[k])
    if theme==0:
        n=int(rng.choice([6,8,10,12]))
        for j in range(-1,4):
            for x in (60,452):flower(x,j*234+42,114,n)
        for y in (115,653):flower(256,y,int(rng.integers(123,166)),n)
        if style%3==1:
            for j in range(6):diamond(256,384,226-j*25,263-j*30,(3,2,0,1,4,0)[j])
            flower(256,384,108,8)
        else:flower(256,384,int(rng.integers(191,236)),n)
    if theme==1:
        disc(256,210,162,1)
        star(256,210,158,12,4,.8)
        for side in [-1,1]:
            for j in range(3):
                x=256+side*(96 if j!=1 else 139)
                y=590-j*170+int(rng.integers(-26,26))
                d.line([(256,710),(x-side*53,y+85),(x,y)],c[4],12)
                poly([(x,y+60),(x-side*60,y+10),(x-side*82,y-66),(x-side*10,y-4)],2)
                poly([(x,y+60),(x+side*53,y+38),(x+side*66,y-30),(x+side*8,y+4)],1)
                r=int(rng.integers(27,43))
                for a,b in ((-1,0),(1,0),(0,-1)):disc(x+a*r*.8,y+b*r,r,3)
                star(x,y+28,24,5,5)
        if style%3==0:
            for j in range(3):
                h=j*143+220
                diamond(256,h,82,108,5)
                for x,y in [(-32,0),(32,0),(0,-36)]:disc(x+256,h+y,36,3)
                star(256,h+22,28,6,4)
        else:flower(256,121,66,8+style%3)
        diamond(256,648,61,88,4)
        diamond(256,648,35,63,1)
    if theme==2:
        disc(256,231,175,1)
        disc(256,230,136,4)
        for side in [-1,1]:
            for j in range(5):
                x=256+side*(j*39+15)
                y=605+int(rng.integers(-92,68))
                poly([(256,313),(x+side*33,y),(x,y+57),(x-side*32,y)],1+j%3)
                disc(x,y,19,5);disc(x,y,10,4)
            for j in range(4):
                h=110+style%4*45+j*61+int(rng.integers(-27,28))
                poly([(256,326),(256+side*208,h-60),(256+side*177,h+46),(256,431)],(2,3,1,2)[j])
        poly([(190,337),(248,160),(275,160),(316,335),(256,494)],3)
        poly([(266,125),(333,162),(261,170)],5);disc(254,147,42,3);disc(265,139,9,0)
        star(256,337,48,6+style%5,5)
        if style%3==1:
            for side in (-1,1):
                flower(256+side*119,167,69,8)
                flower(256+side*140,592,56,6)
        if style%2:im=im.transpose(Image.Transpose.FLIP_LEFT_RIGHT);d=ImageDraw.Draw(im)
    if theme==3:
        n=int(rng.choice([3,4,5]))
        period=int(rng.integers(135,232))
        for x in range(n+1):
            for y in range(-period,950,period):
                a=x*512/n;b=y+(x%2)*period/2
                for j in range(5):
                    diamond(a,b,512/n*(.65-.13*j),period*(.61-.12*j),(1,3,5,4,0)[j])
        for y in range(40,728,8):
            a=int(rng.integers(-5,6))
            im.paste(im.crop((5,y,507,y+8)),(5+a,y))
    if theme==4:
        disc(256,237,int(rng.integers(128,193)),4)
        for j in range(4):
            y=302+73*j
            poly([(12,y+45),(128,y-64),(234,y+29),(366,y-91),(501,y),(502,727),(8,727)],(3,2,1,5)[j])
        for x in [99,413]:
            h=int(rng.integers(177,343))
            poly([(x-33,635),(x-17,h),(x+17,h),(x+33,635)],3)
            for y in range(h,610,45):d.rectangle((x-17,y,x+17,y+12),c[1])
            d.rectangle((x-27,h-33,x+27,h),c[0]);arc(x,h-31,28,8,2)
        y=int(rng.integers(306,401))
        if style%3==1:
            for x in (186,326):
                arc(x,y,61,131,2)
                star(x,y-84,25,6,3)
        else:arc(256,y,89,162,2)
        for j in range(-3,4):d.line([(256,y-116),(256+24*j,y+6)],c[1],5)
        d.rectangle((135,y,377,625),c[3],c[0],5)
        d.rectangle((153,y+17,359,625),c[1],c[4],6)
        if style%3==2:
            for x in (197,256,315):arc(x,y+119,24,214,0)
        else:arc(256,y+132,61,222,0)
        for x in (117,395):flower(x,630,66,8)
        flower(256,641,87,10)
    d.rectangle((15,15,496,752),outline=c[0],width=44)
    d.rectangle((21,21,490,746),outline=c[4],width=32)
    d.rectangle((28,28,483,739),outline=c[0],width=18)
    d.rectangle((54,54,457,713),outline=c[3],width=5)
    for y in range(55,720,32):
        for x in (36,475):diamond(x,y,11,16,3 if (y//32+i)%2 else 2)
    for x in range(58,469,33):
        for y in (36,731):diamond(x,y,16,10,3)
    p=np.asarray(im.resize((512,512),Image.Resampling.LANCZOS)).astype(np.int16)
    p+=np.repeat(np.repeat(rng.integers(-10,10,(128,128,1),dtype=np.int16),4,axis=0),4,axis=1)
    p[::4]=p[::4]*9//10;p[:,::4]=p[:,::4]*9//10
    return Image.fromarray(np.clip(p,0,255).astype('uint8'))

def build():
    atlas=Image.new('RGB',(4096,4096))
    for i in range(64):atlas.paste(mosaic(i),(i%8*512,i//8*512))
    atlas.save('textures/'+ART+'.color.png')
    city=Image.open('textures/bne_tj_city.color.png').convert('RGB')
    for t in (6,9,10,11,12,13,14,15):
        im=Image.new('RGB',(512,512),'#113a52')
        d=ImageDraw.Draw(im)
        if t in (6,9,10):
            for x in range(0,540,64):
                for y in range(0,540,64):
                    if t==6:
                        d.rectangle((x,y,x+62,y+62),'#405465',outline='#c3b7a3',width=4)
                        d.ellipse((x+5,y+5,x+59,y+59),'#263c4c','#f8ebce',9)
                        d.line((x+32,y+14,x+32,y+50),'#c1cac7',3)
                    elif t==9:
                        d.polygon([(x-32,y),(x,y-32),(x+32,y),(x,y+32)],'#355973','#f5e5c1',8)
                        d.rectangle((x+22,y+22,x+42,y+42),'#232e37','#deb771',4)
                    else:
                        d.rectangle((x,y,x+63,y+63),'#138e9d',outline='#165574',width=3)
                        d.polygon([(x+32,y+3),(x+62,y+32),(x+32,y+62),(x+2,y+32)],'#176489','#e1c783',4)
                        d.ellipse((x+24,y+24,x+40,y+40),'#d6eae2')
        elif t==14:im=mosaic(0)
        else:
            txt={11:'OʻZBEKISTON',12:'MEHMONXONA',13:'SAVDO MARKAZI',15:'M'}[t]
            im=Image.new('RGB',(1024,128) if t!=15 else (512,512),'#194053' if t!=15 else '#1955a0')
            d=ImageDraw.Draw(im)
            d.rectangle((5,5,im.width-6,im.height-6),outline='#f4d291',width=5)
            d.text((im.width/2,im.height/2-6),txt,font=ImageFont.truetype('segoeuib.ttf',356 if t==15 else 98),anchor='mm',fill='#fff6dc')
            im=im.resize((512,512))
        city.paste(im,(t%4*512,t//4*512))
    city.save('textures/'+MAT+'.color.png')
    path=Path('server/ps_assets/materials.json')
    data=json.loads(path.read_bytes())
    for name in (MAT,ART):
        obj=copy.deepcopy(data['bne_tj_city'])
        obj.update(name=name,mapTo=name,persistentId=str(uuid.uuid5(uuid.NAMESPACE_URL,name)))
        stage=obj['Stages'][0]
        stage['baseColorMap']=stage['baseColorMap'].replace('bne_tj_city',name)
        data[name]=obj
    path.write_bytes((json.dumps(data,indent=2,ensure_ascii=False)+'\n').encode())

if __name__=='__main__':build()
