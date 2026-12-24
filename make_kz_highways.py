"""Original texture sheet for rural highway structures and service boards."""
from pathlib import Path
import json,uuid
import numpy as np
from PIL import Image,ImageDraw,ImageFont
atlas=Image.new('RGB',(2048,2048),'white')
rng=np.random.default_rng(47)
def text(x,y,label,size,color,width=444):
    f=ImageFont.truetype('segoeuib.ttf',size)
    f=ImageFont.truetype('segoeuib.ttf',min(size,int(size*width/f.getlength(label))))
    d.text((x,y),label,font=f,fill=color,anchor='mm')
for i in range(16):
    im=Image.new('RGB',(512,512),'white');d=ImageDraw.Draw(im)
    if i in (0,1,2,3,6):
        y,x=np.mgrid[:512,:512]
        grey=210+rng.normal(0,8,x.shape)
        if i in (0,3):
            for n,v in ((12,14),(50,8),(150,6)):
                grey+=np.array(Image.fromarray(rng.normal(0,v,(n,n)).astype('f')).resize((512,512),Image.Resampling.BICUBIC))
            grey-=np.exp(-y/75)*rng.uniform(8,55,512)
            grey-=np.exp((y-512)/50)*65
            if i==3:
                paint=np.where((x//256)==0,1.12,.24)
                grey*=np.where((grey<165)|(y>413),1,paint)
        if i==1:grey+=24*np.sin(x*np.pi/16)-32*(x%32<3)
        if i==2:grey+=rng.normal(0,13,512)[:,None]-77*(y%64<4)
        if i==6:grey=np.where((y%44<4)|((x+56*(y//44%2))%112<4),152,grey)
        im=Image.fromarray(np.uint8(np.clip(grey,0,255))).convert('RGB')
    if i in (4,5):
        d.rectangle((0,0,511,511),'#dad9c9')
        for x in ([24,264] if i==4 else [38]):
            X=x+(218 if i==4 else 436)
            for y in range(28,480 if i==4 else 344):
                d.line((x,y,X,y),fill=(85-y//11,118-y//8,143-y//8))
            d.rectangle((x,142,X,151),'#c9c6b9')
            d.rectangle((x,152,X,166),'#1d3646')
        if i==5:d.rectangle((389,278,413,375),'#383b3e')
    if i in (8,9,10):
        for j in range(i-7):
            cy=256+(j-(i-8)/2)*133
            d.polygon([(0,cy+28),(512,cy-114),(512,cy-28),(0,cy+114)],'#c32526')
    if i==11:
        d.rounded_rectangle((21,21,491,491),22,'#095596')
        text(254,164,'P',302,'white')
        d.rectangle((78,316,296,402),'white')
        d.polygon([(313,402),(313,327),(369,327),(422,367),(422,402)],'white')
        for x in (124,239,364):d.ellipse((x-20,411,x+20,451),'white')
    if i>=12:
        name,sub,bg=[('АСХАНА','КАФЕ','#97422a'),('ҚОНАҚҮЙ','МОТЕЛЬ','#18455e'),('ЖАНАРМАЙ','АЗС','#086362'),('ДЕМАЛЫС','ОТДЫХ','#24528b')][i-12]
        d.rectangle((0,0,511,511),bg)
        d.rectangle((13,23,499,489),outline='#f7dea7',width=7)
        # Lettering is compressed here for the wide fascia UV.
        for string,top,h in [(name,68,190),(sub,291,142)]:
            line=Image.new('RGB',(1700,292),bg)
            g=ImageDraw.Draw(line);font=ImageFont.truetype('segoeuib.ttf',230)
            g.text((850,132),string,'white',font=font,anchor='mm')
            line=line.crop((850-int(font.getlength(string)/2)-4,0,850+int(font.getlength(string)/2)+4,292))
            w=min(443,int(line.width*h/780))
            im.paste(line.resize((w,h),Image.Resampling.LANCZOS),((512-w)//2,top))
    atlas.paste(im,(i%4*512,i//4*512))
name='bne_kz_highways'
atlas.save('textures/'+name+'.color.png')
p=Path('server/ps_assets/materials.json')
m=json.loads(p.read_bytes())
m[name]=json.loads(json.dumps(m['bne_az_industry']).replace('bne_az_industry',name))
m[name]['persistentId']=str(uuid.uuid5(uuid.NAMESPACE_URL,name))
p.write_bytes((json.dumps(m,ensure_ascii=False,indent=2)+'\n').encode())
