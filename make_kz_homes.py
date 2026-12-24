"""Build Kazakh masonry, storefronts and ironwork on the common residential UV layout."""
from pathlib import Path
import copy,json,uuid,math
from PIL import Image,ImageDraw,ImageFont
NAME='bne_kz_homes'

def build():
    root=Path('textures')
    atlas=Image.open(root/'bne_am_homes.color.png').convert('RGB')
    # Replace both text cells in full. The other shared cells are unlettered.
    for i,(label,bg) in enumerate([('ДҮКЕН','#793a28'),('АСХАНА','#196857')]):
        sign=Image.new('RGB',(512,144),bg)
        d=ImageDraw.Draw(sign)
        d.rectangle((12,7,499,136),outline='#ffde9f',width=4)
        d.text((256,66),label,font=ImageFont.truetype('segoeuib.ttf',86),anchor='mm',fill='#fff5da')
        atlas.paste(sign.resize((512,512)),(i*512,1536))
    # Mirrored ram horns, with a central lozenge and a stepped border.
    tile=Image.new('RGB',(512,512),'#106779')
    d=ImageDraw.Draw(tile)
    gold='#ffdb82'
    for pad in (12,26):d.rectangle((pad,pad,511-pad,511-pad),outline=gold,width=6)
    for sx in (-1,1):
        for sy in (-1,1):
            pts=[(256,256+sy*186),(256+sx*66,256+sy*186)]
            for i in range(96):
                t=math.pi*.5-i*.059
                r=79-i*.63
                pts.append((256+sx*(106+r*math.cos(t)),256+sy*(107+r*math.sin(t))))
            d.line(pts,fill=gold,width=22,joint='curve')
    for r,col in ((62,gold),(36,'#106779'),(15,gold)):
        d.polygon([(256-r,256),(256,256-r),(256+r,256),(256,256+r)],col)
    atlas.paste(tile,(1024,1536))
    # Chipped lime plaster exposing staggered red brick.
    import numpy as np
    rng=np.random.default_rng(431)
    y,x=np.mgrid[:512,:512]
    noise=sum(np.asarray(Image.fromarray(rng.normal(0,1,(n,n)).astype('f')).resize((512,512)))*scale
              for n,scale in [(9,26),(32,13),(91,7),(512,4)])
    mask=noise+np.maximum(0,y-355)*.42+np.maximum(0,120-x)*.32
    brick=np.asarray(atlas.crop((1024,0,1536,512)))*[.86,.45,.3]
    paint=np.where((mask>50)[:,:,None],brick,np.where((mask>40)[:,:,None],164,232)-noise[:,:,None]*.45)
    atlas.paste(Image.fromarray(np.clip(paint,0,255).astype('uint8')),(1536,1536))
    timber=Image.new('RGB',(512,512),'#e3caa6')
    d=ImageDraw.Draw(timber)
    for y in range(0,512,32):
        d.line((0,y,512,y),fill='#6a5242',width=5)
        d.line((0,y+4,512,y+4),fill='#fff7db',width=3)
    atlas.paste(timber,(0,0))
    panel=Image.new('RGB',(512,512),'#f6f5f1')
    d=ImageDraw.Draw(panel)
    d.rectangle((12,12,499,499),outline='#aca8a2',width=9)
    d.rectangle((20,20,491,491),outline='#dfdbd3',width=5)
    atlas.paste(panel,(1536,0))
    atlas.save(root/(NAME+'.color.png'))
    path=Path('server/ps_assets/materials.json')
    data=json.loads(path.read_bytes())
    obj=copy.deepcopy(data['bne_am_homes'])
    obj.update(name=NAME,mapTo=NAME,persistentId=str(uuid.uuid5(uuid.NAMESPACE_URL,NAME)))
    obj['Stages'][0]['baseColorMap']=obj['Stages'][0]['baseColorMap'].replace('bne_am_homes',NAME)
    data[NAME]=obj
    path.write_bytes((json.dumps(data,indent=2,ensure_ascii=False)+'\n').encode())
if __name__=='__main__':build()
