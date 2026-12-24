"""Rebuild the tintable residential atlas. Run from the project root on Windows."""
import copy,json,uuid
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
NAME='bne_am_homes'

def build():
    rng=np.random.default_rng(2084)
    atlas=Image.new('RGB',(2048,2048),'white')
    for i in range(16):
        im=Image.new('RGB',(512,512),'#343738')
        d=ImageDraw.Draw(im)
        if i<4:
            # Thin recessed joints and mineral flecks. The stone hue comes from vertex color.
            h=(64,128,32,64)[i]
            for j in range(512//h):
                y=j*h
                for x in range(-64*(j%2),512,128):
                    v=int(rng.integers(205 if i!=3 else 156,250))
                    d.rectangle((x,y,x+127,y+h-1),'#8f8783')
                    d.rectangle((x+2,y+2,x+127,y+h-1),(v,v,v))
                    d.line((x+2,y+2,x+126,y+2),'#fff9ef',2)
            a=np.array(im,dtype=float)
            for n,k in [(16,6),(100,7),(512,10)]:
                a+=np.asarray(Image.fromarray(rng.normal(0,k,(n,n)).astype('f')).resize(im.size))[:,:,None]
            a[rng.random((512,512))<.023]*=.72
            im=Image.fromarray(np.clip(a,0,255).astype('uint8'))
        elif i in (4,5,6,8,9):
            frame=['#d5cfbe','#925b40','#e4e2d8','#333333','#53616a','#bbbdb7'][i-4]
            n=4 if i>=8 else 3 if i==5 else 2
            d.rectangle((9,10,503,505),frame)
            for j in range(n):
                x=17+int(480*j/n);X=8+int(480*(j+1)/n)
                for y in range(22,484):
                    k=round(44*(1-y/484))+j*7
                    d.line((x,y,X,y),(35+k,50+k,64+k))
                if (i+j)%3==0:
                    d.polygon([(x,25),(X-10,25),(x+19,323),(x+39,480),(x,480)],'#aaa39a')
                if i in (5,9):d.rectangle((x,143,X,155),frame)
                if i==8:d.rectangle((x,363,X,371),frame)
            d.rectangle((2,490,510,506),'#e4ded1')
        elif i==7:continue
        elif i==10:
            d.rectangle((15,12,497,504),'#6b3926')
            for x in (35,265):
                d.rectangle((x,32,x+211,277),'#344651',outline='#bb8458',width=11)
                d.rectangle((x,302,x+211,482),outline='#9e6442',width=12)
            d.rectangle((236,283,246,343),'#f3c46d')
        elif i==11:
            d.rectangle((0,0,512,512),'#d5d1cd')
            for x in range(0,512,21):
                d.rectangle((x,0,x+6,512),'#a5a1a0')
                d.line((x+7,0,x+7,512),'white',3)
        elif i in (12,13):
            d.rectangle((0,0,512,512),('#963928','#14635b')[i-12])
            f=ImageFont.truetype('segoeuib.ttf',66)
            d.text((256,246),('ՀԱՑԱՏՈՒՆ','ՄԱՐԿԵՏ')[i-12],anchor='mm',font=f,fill='#fff1cb')
            im=im.crop((0,180,512,320)).resize(im.size)
        elif i==14:
            d.rectangle((0,0,512,512),'#ded7c5')
            for x in range(0,512,128):
                d.polygon([(x,252),(x+64,21),(x+128,252),(x+64,483)],'#838582')
                d.polygon([(x+20,252),(x+64,93),(x+108,252),(x+64,411)],'#c3bca8')
        else:
            d.rectangle((0,0,512,512),'#dfded6')
            for x in range(49,201,10):d.line((x,77,x,427),'#858781',4)
            for r in range(130,0,-10):d.ellipse((352-r,256-r,352+r,256+r),fill='#606266',outline='#323841',width=4)
        atlas.paste(im,(512*(i%4),512*(i//4)))
    atlas.save('textures/'+NAME+'.color.png')
    path=Path('server/ps_assets/materials.json')
    data=json.loads(path.read_bytes())
    obj=copy.deepcopy(data['bne_ge_homes'])
    obj.update(name=NAME,mapTo=NAME,persistentId=str(uuid.uuid5(uuid.NAMESPACE_URL,NAME)))
    obj['Stages'][0]['baseColorMap']=obj['Stages'][0]['baseColorMap'].replace('bne_ge_homes',NAME)
    data[NAME]=obj
    path.write_bytes((json.dumps(data,indent=2,ensure_ascii=False)+'\n').encode())
if __name__=='__main__':build()
