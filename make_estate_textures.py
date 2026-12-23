"""Offline artwork for apartment courts and Belarusian crossing signs."""
from pathlib import Path
import json,uuid
from PIL import Image,ImageDraw,ImageFont
import numpy as np

root=Path(__file__).parent
def label(d,x,y,width,h,text,fill):
    f=ImageFont.truetype('arialbd.ttf',h)
    f=ImageFont.truetype('arialbd.ttf',min(h,int(h*width/d.textlength(text,font=f))))
    d.text((x,y),text,font=f,anchor='mm',fill=fill)

def borders():
    im=Image.new('RGB',(2048,4096),'#ffffff')
    d=ImageDraw.Draw(im)
    for row,neighbour,line,control in [
        (5,'ЛАТВІЯ','BALTKRIEVIJA  •  LATVIJA','ROBEŽKONTROLE'),
        (6,'ЛІТВА','BALTARUSIJA  •  LIETUVA','PASIENIO KONTROLĖ'),
        (7,'ПОЛЬШЧА','BIAŁORUŚ  •  POLSKA','KONTROLA GRANICZNA'),
        (8,'УКРАІНА','БІЛОРУСЬ  •  УКРАЇНА','ПРИКОРДОННИЙ КОНТРОЛЬ'),
        (14,'РАСІЯ','БЕЛАРУСЬ  •  РОССИЯ','ГОСУДАРСТВЕННАЯ ГРАНИЦА')]:
        for col,top,bottom,colour in [(0,'БЕЛАРУСЬ  •  '+neighbour,line,'#114570'),
            (1,'ДЗЯРЖАЎНАЯ МЯЖА' if row==14 else 'ПАМЕЖНЫ КАНТРОЛЬ',control,'#124943')]:
            x,y=col*1024,row*256
            d.rectangle((x,y,x+1023,y+255),colour)
            d.rounded_rectangle((x+15,y+14,x+1009,y+242),20,outline='white',width=6)
            label(d,x+512,y+69,946,79,top,'white')
            label(d,x+512,y+179,946,76,bottom,'#ffdf93')
    d.rectangle((0,3328,1023,3583),'#101e25')
    d.polygon([(439,3341),(585,3341),(585,3453),(860,3453),(512,3570),(164,3453),(439,3453)],'#40ff99')
    im.save(root/'textures/bne_by_border.color.png')

def atlas(by):
    rng=np.random.default_rng(627)
    im=Image.new('RGBA',(2048,2048),'white')
    # Court, woven fence, footpath and kiosk panels in separate quadrants.
    d=ImageDraw.Draw(im)
    d.rectangle((0,0,1023,1023),'#428477')
    for x in (12,824):
        d.rectangle((x,309,x+188,715),'#b8654c')
        d.rectangle((x,309,x+188,715),outline='#faefce',width=6)
    d.rectangle((12,14,1012,1010),outline='#f8f2dc',width=6)
    d.line((512,14,512,1010),'#fff9df',6)
    for x,y,w,h in [(512,512,78,130),(199,512,57,98),(825,512,57,98)]:
        d.ellipse((x-w,y-h,x+w,y+h),outline='#fff9df',width=6)
    for x in (36,988):
        d.arc((x-232,118,x+232,906),-90 if x==36 else 90,90 if x==36 else 270,'white',6)
    court=im.crop((0,0,1024,1024))
    d.rectangle((1024,0,2047,1023),(0,0,0,0))
    for i in range(-1024,2048,53):
        for direction in (-1,1):
            d.line((1024+i,0,1024+i+direction*1024,1023),'#435958',6)
    # Restore the court where diagonals would run outside the fence tile.
    im.paste(court,(0,0))
    arr=np.array(im)
    path=np.array([156.,131.,100.])+rng.normal(0,15,(1024,1024,1))
    x=np.linspace(-1,1,1024)[None,:,None]
    path-=25*np.abs(x)
    arr[1024:,:1024,:3]=path.clip(0,255)
    edge=np.sin(np.arange(1024)*np.pi/128)*.032
    arr[1024:,:1024,3]=np.clip((.91-abs(x[:,:,0]+edge[:,None])+rng.normal(0,.061,(1024,1024)))*2000,0,255)
    im=Image.fromarray(arr)
    d=ImageDraw.Draw(im)
    names=['ПРАДУКТЫ','КАВА','КВЕТКІ','ПРЭСА'] if by else ['ПРОДУКТЫ','КОФЕ','ЦВЕТЫ','ПРЕССА']
    for i,(text,col) in enumerate(zip(names,['#207867','#803c28','#ae4566','#20588a'])):
        y=1024+128*i
        d.rectangle((1024,y,2047,y+127),col)
        d.rectangle((1034,y+9,2037,y+118),outline='#ffefc1',width=3)
        label(d,1536,y+59,880,94,text,'#fffaf2')
    d.rectangle((1024,1536,2047,1791),'#304853')
    for j in range(3):
        for i in range(25):
            x,y=1036+i*40,1551+j*79
            d.rectangle((x,y+int(rng.integers(0,21)),x+30,y+60),['#ce9a57','#c8544a','#dae0d4','#5a9a80'][int(rng.integers(4))])
        d.rectangle((1024,y+62,2047,y+70),'#bcbab1')
    d.rectangle((1024,1792,2047,2047),'#d7d4c9')
    label(d,1536,1907,960,125,'АДХОДЫ' if by else 'ОТХОДЫ','#264337')
    pixels=np.array(im)
    pixels[:1024,:1024,:3]=(pixels[:1024,:1024,:3]+rng.normal(0,5,(1024,1024,1))).clip(0,255)
    name='bne_by_estate' if by else 'bne_estate'
    Image.fromarray(pixels).save(root/'textures'/(name+'.color.png'))
    base=mats['bne_village_verge']
    stage=dict(base['Stages'][0],baseColorMap=base['Stages'][0]['baseColorMap'].replace(base['name'],name))
    mats[name]=dict(base,name=name,mapTo=name,Stages=[stage],persistentId=str(uuid.uuid5(uuid.NAMESPACE_URL,name)))

if __name__=='__main__':
    path=root/'server/ps_assets/materials.json'
    mats=json.loads(path.read_bytes())
    borders()
    for by in (False,True):atlas(by)
    path.write_bytes((json.dumps(mats,ensure_ascii=False,indent=2)+'\n').encode())
