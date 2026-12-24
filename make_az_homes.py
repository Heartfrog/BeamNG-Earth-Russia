"""Build Azerbaijani masonry, storefronts and ironwork on the common residential UV layout."""
from pathlib import Path
import copy,json,uuid,math
from PIL import Image,ImageDraw,ImageFont
NAME='bne_az_homes'

def build():
    root=Path('textures')
    atlas=Image.open(root/'bne_am_homes.color.png').convert('RGB')
    # Replace both text cells in full. The other shared cells are unlettered.
    for i,(label,bg) in enumerate([('ÇÖRƏK','#793a28'),('MARKET','#196857')]):
        sign=Image.new('RGB',(512,144),bg)
        d=ImageDraw.Draw(sign)
        d.rectangle((12,7,499,136),outline='#ffde9f',width=4)
        d.text((256,66),label,font=ImageFont.truetype('segoeuib.ttf',86),anchor='mm',fill='#fff5da')
        atlas.paste(sign.resize((512,512)),(i*512,1536))
    tile=Image.new('RGB',(512,512),'#eee9da')
    d=ImageDraw.Draw(tile)
    for x in (128,384):
        for y in (128,384):
            for r,col in ((131,'#807871'),(117,'#eeeade'),(95,'#b5aca0'),(66,'#fbf5e7'),(39,'#aca795')):
                d.polygon([(x+r*(.65 if i%2 else 1)*math.cos(i*math.pi/8),
                            y+r*(.65 if i%2 else 1)*math.sin(i*math.pi/8)) for i in range(16)],col)
    atlas.paste(tile,(1024,1536))
    atlas.save(root/(NAME+'.color.png'))
    path=Path('server/ps_assets/materials.json')
    data=json.loads(path.read_bytes())
    obj=copy.deepcopy(data['bne_am_homes'])
    obj.update(name=NAME,mapTo=NAME,persistentId=str(uuid.uuid5(uuid.NAMESPACE_URL,NAME)))
    obj['Stages'][0]['baseColorMap']=obj['Stages'][0]['baseColorMap'].replace('bne_am_homes',NAME)
    data[NAME]=obj
    path.write_bytes((json.dumps(data,indent=2,ensure_ascii=False)+'\n').encode())
if __name__=='__main__':build()
