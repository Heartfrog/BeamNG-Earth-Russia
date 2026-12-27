"""Build the Uzbek highway atlas after pack_uz_highways.py."""
from pathlib import Path
import gzip,json,uuid,copy
from PIL import Image,ImageDraw,ImageFont
NAME='bne_uz_highways'

def build():
    labels=[('QAMCHIQ  /  КАМЧИК',2268)]
    atlas=Image.open('textures/bne_ge_roads.color.png').convert('RGB')
    # Concrete, stone, chevrons, timber and unpainted steel use the shared kit.
    # The lower band carries the road passes, one board per mapped elevation.
    atlas.paste('white',(0,1536,2048,2048))
    em=Image.new('RGB',(512,512),'#006980')
    d=ImageDraw.Draw(em)
    for y in (51,461):
        for x in range(0,512,64):
            d.polygon([(x,y),(x+32,y-27),(x+64,y),(x+32,y+27)],'#ffd476')
    d.polygon([(14,375),(178,142),(227,207),(311,100),(498,375)],'#f6e9d1')
    d.polygon([(14,375),(135,222),(176,260),(202,234),(244,294),(302,195),(343,244),(364,205),(498,375)],'#233f54')
    atlas.paste(em,(1536,1024))
    def text(d,xy,msg,h,w,fill):
        font=ImageFont.truetype('segoeuib.ttf',h)
        font=ImageFont.truetype('segoeuib.ttf',min(h,int(h*w/max(1,font.getlength(msg)))))
        d.text(xy,msg,font=font,fill=fill,anchor='mm')
    for i,(title,h) in enumerate(labels):
        im=Image.new('RGB',(768,192),'#164c88')
        d=ImageDraw.Draw(im)
        d.rounded_rectangle((10,10,757,181),16,outline='#ededdf',width=7)
        d.polygon([(41,138),(112,49),(167,138)],'#edf4ef')
        d.polygon([(41,138),(89,80),(106,103),(127,87),(167,138)],'#397298')
        text(d,(456,60),title,72,548,'white')
        text(d,(456,133),str(h)+' m',64,506,'#fff6cf')
        atlas.paste(im.resize((256,64),Image.Resampling.LANCZOS),(i%8*256,1536+i//8*64))
    assert len(labels)<=60
    for i,(title,bg) in enumerate([('OSHXONA','#8c352e'),('YOQILGʻI','#175d59'),('CHOYXONA','#256090'),('QAMCHIQ','#1c5978')]):
        im=Image.new('RGB',(768,192),bg)
        d=ImageDraw.Draw(im)
        d.rectangle((8,8,759,183),outline='#ffe19a',width=6)
        text(d,(384,90),title,113,704,'white')
        atlas.paste(im.resize((256,64),Image.Resampling.LANCZOS),(1024+i*256,1984))
    atlas.save('textures/'+NAME+'.color.png')
    p=Path('server/ps_assets/materials.json')
    data=json.loads(p.read_bytes())
    material=copy.deepcopy(data['bne_ge_roads'])
    material.update(name=NAME,mapTo=NAME,persistentId=str(uuid.uuid5(uuid.NAMESPACE_URL,NAME)))
    stage=material['Stages'][0]
    stage['baseColorMap']=stage['baseColorMap'].replace('bne_ge_roads',NAME)
    data[NAME]=material
    # Periodic translucent sand tongues. Preserve sand RGB at zero alpha.
    import numpy as np
    rng=np.random.default_rng(380)
    y,x=np.mgrid[:1024,:256]/np.array([1024.,256.])[:,None,None]
    w=.5+.18*np.sin(2*np.pi*(y*3+x*.25))+.09*np.cos(2*np.pi*(y*7+x*.5))
    grain=rng.normal(0.,1.,x.shape)
    ridge=np.sin(2*np.pi*(y*83+x*4+np.sin(y*18.84956)*2))
    a=np.clip((w-abs(x-.5)*1.5+.05*grain+.03*ridge)*2,0,1)
    alpha=a*a*(3-2*a)*np.clip(185+26*grain+18*ridge,0,242)
    col=np.array([194,164,119])+(13*grain+6*ridge)[...,None]
    Image.fromarray(np.clip(np.dstack([col,alpha]),0,255).astype('uint8')).save('textures/bne_uz_sand.color.png')
    m=data['bne_uz_sand']=copy.deepcopy(data['bne_rs_worn'])
    m.update(name='bne_uz_sand',mapTo='bne_uz_sand',persistentId=str(uuid.uuid5(uuid.NAMESPACE_URL,'bne_uz_sand')))
    m['Stages'][0]['baseColorMap']=m['Stages'][0]['baseColorMap'].replace('bne_rs_worn','bne_uz_sand')
    p.write_bytes((json.dumps(data,indent=2,ensure_ascii=False)+'\n').encode())
if __name__=='__main__':build()
