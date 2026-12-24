"""Build Georgian canopy and control boards in the checkpoint UV layout."""
import copy,json,uuid
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont

# Order matches ruborder.GE_ROWS. Each pair is readable from either approach.
BOARDS={
 'RU':('რუსეთი','ГРУЗИЯ   •   РОССИЯ','ПОГРАНИЧНЫЙ КОНТРОЛЬ'),
 'AM':('სომხეთი','ՎՐԱՍՏԱՆ   •   ՀԱՅԱՍՏԱՆ','ՍԱՀՄԱՆԱՅԻՆ ՀՍԿՈՂՈՒԹՅՈՒՆ'),
 'AZ':('აზერბაიჯანი','GÜRCÜSTAN   •   AZƏRBAYCAN','SƏRHƏD NƏZARƏTİ'),
 'TR':('თურქეთი','GÜRCİSTAN   •   TÜRKİYE','SINIR KONTROLÜ')}
NAME='bne_ge_border'

def board(first,second,control):
    bg='#075059' if control else '#103958'
    im=Image.new('RGB',(1024,256),bg)
    d=ImageDraw.Draw(im)
    d.rounded_rectangle((16,14,1007,241),16,outline='#f9faf5',width=5)
    for text,y,color in [(first,73,'#ffffff'),(second,182,'#ffda89')]:
        font=ImageFont.truetype('segoeuib.ttf',105)
        a,b,c,e=font.getbbox(text)
        mask=Image.new('L',(c-a,e-b))
        ImageDraw.Draw(mask).text((-a,-b),text,font=font,fill=255)
        h=min(75,round(mask.height*1.32*925/mask.width))
        w=min(925,round(h*mask.width/mask.height))
        im.paste(color,(512-w//2,y-h//2,512-w//2+w,y-h//2+h),mask.resize((w,h),Image.Resampling.LANCZOS))
    return im

def build():
    root=Path('textures')
    atlas=Image.new('RGB',(2048,4096),'white')
    with Image.open(root/'bne_border.color.png') as base:
        atlas.paste(base.crop((0,3328,1024,3584)),(0,3328))
    for i,(ka,other,control) in enumerate(BOARDS.values(),1):
        atlas.paste(board('საქართველო   •   '+ka,other,False),(0,i*256))
        atlas.paste(board('სასაზღვრო კონტროლი',control,True),(1024,i*256))
    atlas.save(root/(NAME+'.color.png'))
    path=Path('server/ps_assets/materials.json')
    data=json.loads(path.read_bytes())
    obj=copy.deepcopy(data['bne_border'])
    obj.update(name=NAME,mapTo=NAME,persistentId=str(uuid.uuid5(uuid.NAMESPACE_URL,NAME)))
    stage=obj['Stages'][0]
    stage['baseColorMap']=stage['baseColorMap'].replace('bne_border',NAME)
    data[NAME]=obj
    path.write_bytes((json.dumps(data,indent=2,ensure_ascii=False)+'\n').encode())
if __name__=='__main__':build()
