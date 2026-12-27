"""Build the Tajik highway atlas after pack_tj_highways.py."""
from pathlib import Path
import gzip,json,uuid,copy
from PIL import Image,ImageDraw,ImageFont
NAME='bne_tj_highways'

def build():
    labels=json.loads(gzip.decompress(Path('server/data/tj_highways.bin').read_bytes()))['passes']
    atlas=Image.open('textures/bne_ge_roads.color.png').convert('RGB')
    # Concrete, stone, chevrons, timber and unpainted steel use the shared kit.
    # The lower band carries the road passes, one board per mapped elevation.
    atlas.paste('white',(0,1536,2048,2048))
    sign=Image.new('RGB',(512,512),'#c52a24')
    d=ImageDraw.Draw(sign)
    d.polygon([(256,60),(463,457),(49,457)],'#f7f3e9')
    # Cattle silhouette, two horns, neck, hocks and tail.
    ink='#18191a'
    d.polygon([(158,294),(189,273),(313,268),(351,287),(353,327),(331,353),(192,348),(160,322)],ink)
    d.polygon([(168,301),(140,291),(139,268),(123,251),(126,284),(105,278),(132,301),(107,332),(126,346),(162,329),(179,331)],ink)
    for x,dx in [(184,-16),(204,15),(310,-12),(333,17)]:
        d.line([(x,332),(x+dx,367),(x+dx-6,403)],ink,12)
    d.line([(340,287),(363,298),(377,362)],ink,7)
    d.ellipse((370,353,384,375),ink)
    atlas.paste(sign,(1024,1024))
    em=Image.new('RGB',(512,512),'#154453')
    d=ImageDraw.Draw(em)
    for i,col in enumerate(('#c83438','#fdfaf0','#30854c')):d.rectangle((0,405+i*34,512,438+i*34),col)
    for y in (51,):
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
        text(d,(456,133),str(h)+' м',64,506,'#fff6cf')
        atlas.paste(im.resize((256,64),Image.Resampling.LANCZOS),(i%8*256,1536+i//8*64))
    assert len(labels)<=56
    for i,(title,bg) in enumerate([('НАҚБИ ШАҲРИСТОН','#165479'),('НАҚБИ ИСТИҚЛОЛ','#165479'),('НАҚБИ ДӮСТӢ','#165479'),('РОҲИ ПУЛАКӢ','#145447'),('ГАЛЕРЕЯ','#165479'),('РОҲИ КӮҲӢ','#165479'),('БАРОМАД','#145447'),('ПАРДОХТ','#145447')]):
        im=Image.new('RGB',(768,192),bg)
        d=ImageDraw.Draw(im)
        d.rectangle((8,8,759,183),outline='#ffe19a',width=6)
        text(d,(384,90),title,113,704,'white')
        atlas.paste(im.resize((256,64),Image.Resampling.LANCZOS),(i*256,1984))
    atlas.save('textures/'+NAME+'.color.png')
    p=Path('server/ps_assets/materials.json')
    data=json.loads(p.read_bytes())
    material=copy.deepcopy(data['bne_ge_roads'])
    material.update(name=NAME,mapTo=NAME,persistentId=str(uuid.uuid5(uuid.NAMESPACE_URL,NAME)))
    stage=material['Stages'][0]
    stage['baseColorMap']=stage['baseColorMap'].replace('bne_ge_roads',NAME)
    data[NAME]=material
    p.write_bytes((json.dumps(data,indent=2,ensure_ascii=False)+'\n').encode())
if __name__=='__main__':build()
