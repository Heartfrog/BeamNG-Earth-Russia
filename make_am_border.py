"""Bake the paired checkpoint signs. Only the texture generator needs fonts."""
from pathlib import Path
import json,uuid,copy,unicodedata
from PIL import Image,ImageDraw,ImageFont

NAME='bne_am_border'
BOARDS={
 'GE':('ՎՐԱՍՏԱՆ','სომხეთი   •   საქართველო','სასაზღვრო კონტროლი'),
 'IR':('ԻՐԱՆ','ارمنستان   •   ایران','کنترل مرزی'),
 'TR':('ԹՈՒՐՔԻԱ','ERMENİSTAN   •   TÜRKİYE','SINIR KAPALI'),
 'AZ':('ԱԴՐԲԵՋԱՆ','ERMƏNİSTAN   •   AZƏRBAYCAN','SƏRHƏD BAĞLIDIR')}

def persian(text):
    """Join the two unvocalized Persian captions on Pillow builds without RAQM."""
    forms={}
    for i in range(0xfb50,0xff00):
        entry=unicodedata.decomposition(chr(i)).split()
        if len(entry)==2 and entry[0] in ('<isolated>','<initial>','<final>','<medial>'):
            forms.setdefault(chr(int(entry[1],16)),{})[entry[0][1:-1]]=chr(i)
    out=[]
    for i,c in enumerate(text):
        if not c.isalpha():
            out.append(c)
            continue
        before=i>0 and 'initial' in forms.get(text[i-1],{}) and 'final' in forms[c]
        after=i+1<len(text) and 'initial' in forms[c] and 'final' in forms.get(text[i+1],{})
        out.append(forms[c][('isolated','final','initial','medial')[int(before)+2*int(after)]])
    return ''.join(out[::-1])

def board(first,second,control,closed,rtl):
    bg=('#89292e' if closed else '#095753') if control else '#143764'
    im=Image.new('RGB',(1024,256),bg)
    d=ImageDraw.Draw(im)
    d.rounded_rectangle((14,14,1009,241),14,outline='#fffaf0',width=5)
    for y,text,color in [(73,first,'white'),(182,second,'#ffdf9c')]:
        arabic=rtl and y==182
        if arabic:text=persian(text)
        font=ImageFont.truetype('arialbd.ttf' if arabic else 'segoeuib.ttf',108,layout_engine=ImageFont.Layout.BASIC)
        a,b,c,e=font.getbbox(text)
        mask=Image.new('L',(c-a,e-b))
        ImageDraw.Draw(mask).text((-a,-b),text,font=font,fill=255)
        h=min(80,round(mask.height*1.35*930/mask.width))
        w=min(930,round(h*mask.width/mask.height))
        im.paste(color,(512-w//2,y-h//2,512-w//2+w,y-h//2+h),mask.resize((w,h),Image.Resampling.LANCZOS))
    return im

def build(NAME=NAME,BOARDS=BOARDS,home='ՀԱՅԱՍՏԱՆ',control='ՍԱՀՄԱՆԱՅԻՆ ՀՍԿՈՂՈՒԹՅՈՒՆ',
          stop='ՍԱՀՄԱՆԸ ՓԱԿ Է',restricted=('TR','AZ'),renderer=board,extras=None):
    atlas=Image.new('RGB',(2048,4096),'white')
    for i,(cc,(neighbour,other,label)) in enumerate(BOARDS.items(),1):
        closed=cc in restricted
        atlas.paste(renderer(home+'   •   '+neighbour,other,False,closed,cc=='IR'),(0,i*256))
        atlas.paste(renderer(stop if closed else control,label,True,closed,cc=='IR'),(1024,i*256))
    for tile,im in (extras or {}).items():
        atlas.paste(im,((tile%2)*1024,tile//2*256))
    for tile in (26,27):
        icon=Image.new('RGB',(1024,256),'#10212a')
        d=ImageDraw.Draw(icon)
        if tile==26:
            d.polygon([(445,31),(579,31),(579,130),(796,130),(512,228),(228,130),(445,130)],'#5bffbb')
        else:
            for x,X in [(218,806),(806,218)]:d.line((x,42,X,214),'#ff5140',46)
        atlas.paste(icon,((tile%2)*1024,3328))
    atlas.save('textures/'+NAME+'.color.png')
    path=Path('server/ps_assets/materials.json')
    data=json.loads(path.read_bytes())
    obj=copy.deepcopy(data['bne_border'])
    obj.update(name=NAME,mapTo=NAME,persistentId=str(uuid.uuid5(uuid.NAMESPACE_URL,NAME)))
    obj['Stages'][0]['baseColorMap']=obj['Stages'][0]['baseColorMap'].replace('bne_border',NAME)
    data[NAME]=obj
    path.write_bytes((json.dumps(data,indent=2,ensure_ascii=False)+'\n').encode())
if __name__=='__main__':build()
