"""Bake Kyrgyz shop lettering, felt ornament and wall finishes for the residential kit."""
from pathlib import Path
import copy,json,uuid,math
from PIL import Image,ImageDraw,ImageFont
import numpy as np

NAME='bne_kg_homes'
SIGNS=('ДҮКӨН','АШКАНА')

def ornament():
    # Paired curled horns set around a diamond, with a cream stepped border.
    tile=Image.new('RGB',(1024,1024),'#902c29')
    d=ImageDraw.Draw(tile)
    gold='#e8b75c'
    ivory='#ffefc9'
    for pad in (28,78):
        d.rectangle((pad,pad,1023-pad,1023-pad),outline=gold,width=12)
    for i in range(10):
        x=99+i*92
        for y in (54,970):
            d.polygon([(x-33,y),(x,y-18),(x+33,y),(x,y+18)],ivory)
            d.polygon([(y,x-33),(y-18,x),(y,x+33),(y+18,x)],ivory)
    for sx in (-1,1):
        for sy in (-1,1):
            pts=[(512,512+sy*157),(512+sx*94,512+sy*251)]
            for i in range(120):
                t=math.pi-i*.067
                r=150-i*1.1
                pts.append((512+sx*(244+r*math.cos(t)),512+sy*(251+r*math.sin(t))))
            d.line(pts,fill=ivory,width=48,joint='curve')
    for r,col in [(178,gold),(135,'#173e46'),(86,ivory),(52,'#a53331')]:
        d.polygon([(512-r,512),(512,512-r),(512+r,512),(512,512+r)],col)
    return tile.resize((512,512),Image.Resampling.LANCZOS)

def build():
    root=Path('textures')
    # Shared unlettered masonry, glazing and corrugated sheet cells.
    sheet=Image.open(root/'bne_kz_homes.color.png').convert('RGB')
    atlas=Image.new('RGB',(2048,2048))
    atlas.paste(sheet.crop((0,0,2048,1536)))
    atlas.paste(sheet.crop((1536,1536,2048,2048)),(1536,1536))
    motif=ornament()
    atlas.paste(motif,(1024,1536))
    for i,(label,bg) in enumerate(zip(SIGNS,('#16615f','#923c2c'))):
        sign=Image.new('RGB',(512,136),bg)
        d=ImageDraw.Draw(sign)
        d.rectangle((12,6,499,129),outline='#ffda99',width=4)
        d.text((256,64),label,font=ImageFont.truetype('segoeuib.ttf',80),anchor='mm',fill='#fff4dd')
        atlas.paste(sign.resize((512,512)),(i*512,1536))
    # Lime render, fine sand and darker dust at the foundation.
    rng=np.random.default_rng(271)
    grain=sum(np.asarray(Image.fromarray(rng.normal(0,1,(n,n)).astype('f')).resize((512,512)))*strength
              for n,strength in ((9,3),(67,4),(512,6)))
    plaster=np.clip(248+grain-np.maximum(0,np.arange(512)[:,None]-420)*.26,0,255).astype('uint8')
    atlas.paste(Image.fromarray(plaster).convert('RGB'),(1536,512))
    atlas.save(root/(NAME+'.color.png'))
    path=Path('server/ps_assets/materials.json')
    data=json.loads(path.read_bytes())
    obj=copy.deepcopy(data['bne_kz_homes'])
    obj.update(name=NAME,mapTo=NAME,persistentId=str(uuid.uuid5(uuid.NAMESPACE_URL,NAME)))
    stage=obj['Stages'][0]
    stage['baseColorMap']=stage['baseColorMap'].replace('bne_kz_homes',NAME)
    data[NAME]=obj
    path.write_bytes((json.dumps(data,indent=2,ensure_ascii=False)+'\n').encode())

if __name__=='__main__':build()
