"""Fired brick, glazed mosaics, walnut doors and Tajik signboards."""
import copy,json,math,uuid
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageOps
from make_tj_homes import masonry,ornament,rosette,COLORS

NAME='bne_tj_sughd'
SIGNS=('ЧОЙХОНА','БОЗОР','МАТОЪ','НОНВОЙХОНА','МЕВА','САБЗАВОТ','ДӮКОН','ҲУНАРҲО','ПАНҶШАНБЕ','ЗАРГАРӢ')
GOLD='#e6bb67'
def panel(i):
    im=Image.new('RGB',(512,512),'#63321e' if i==5 else '#20556a')
    d=ImageDraw.Draw(im)
    for x in range(0,512,128):
        d.rectangle((x,15,x+124,510),outline='#411f16',width=14)
        for y in range(30,470,148):
            if i==5:
                d.rectangle((x+17,y,x+108,y+130),outline='#d08b45',width=5)
                rosette(d,x+63,y+64,43,8,('#55301e','#eca459','#b97538','#8d4727'))
            else:
                d.rectangle((x+13,y,x+106,y+133),fill='#243f4d',outline='#bf7e40',width=6)
                d.line((x+16,y+4,x+106,y+131),'#b57a47',6)
                d.line((x+106,y+4,x+16,y+131),'#b57a47',6)
    return im

def tile(i):
    if i==0:return masonry(41,17,50)
    if i==7:return Image.new('RGB',(512,512),'white')
    if i in (4,5):return panel(i)
    if 8<=i<=17:
        bg=['#0c574d','#9a3528','#185486','#824726','#2f6840','#a63521'][i%6]
        im=Image.new('RGB',(1024,192),bg);d=ImageDraw.Draw(im)
        d.rectangle((14,9,1010,183),outline=GOLD,width=7)
        d.text((512,89),SIGNS[i-8],font=ImageFont.truetype('segoeuib.ttf',122),anchor='mm',fill='#fff4ce')
        return im.resize((512,512))
    if i in (1,2,3,18):
        col=('#0b4867','#f4faf2','#1dc0bc','#0d2971') if i!=3 else ('#783a20','#fbe0a1','#a4562c','#dda455')
        im=Image.new('RGB',(512,512),col[0]);d=ImageDraw.Draw(im)
        if i==18:return ornament(2)
        for x in range(0,513,128):
            for y in range(0,513,128):
                d.polygon([(x-64,y),(x,y+64),(x+64,y),(x,y-64)],col[3],outline=col[2],width=5)
                rosette(d,x,y,54,8,col)
                rosette(d,x+64,y+64,39,6,col)
        if i==2:return im.crop((0,192,512,320)).resize((512,512))
        return im
    if i in (6,19,20,21):
        im=tile(1) if i==6 else Image.new('RGB',(512,512),'#f7dfb5' if i!=21 else '#bd4938')
        d=ImageDraw.Draw(im)
        for r,c in ((218,GOLD),(203,'#fff6df'),(190,'#11415e'),(180,'#152c36')):
            pts=[(256+r*math.cos(j*math.pi/36),255-r*(math.sin(j*math.pi/36)**1.9)) for j in range(37)]
            if i!=21:pts=[(x,255-r*(1-abs(x-256)/r)**.63*1.18) for x,_ in pts]
            d.polygon(pts+[(256-r,520),(256+r,520)],c)
        for x in range(102,420,44):d.line((x,256,x,512),'#ae8a55',6)
        if i==19:im.paste(panel(5).resize((346,299)),(83,213))
        if i in (6,20):rosette(d,256,166,82,12,COLORS[2])
        if i==21:
            for j in range(9):
                t=math.pi*j/8
                d.line((256,255,256+176*math.cos(t),255-176*math.sin(t)),GOLD,7)
            d.line((72,255,439,255),'#f0dcc0',12)
        return im
    return tile(7)

def build():
    atlas=Image.new('RGB',(4096,2048))
    for i in range(22):atlas.paste(tile(i),((i%4+4*(i//16))*512,(i%16//4)*512))
    atlas.save('textures/'+NAME+'.color.png')
    p=Path('server/ps_assets/materials.json')
    data=json.loads(p.read_bytes())
    obj=copy.deepcopy(data['bne_tj_city'])
    obj.update(name=NAME,mapTo=NAME,persistentId=str(uuid.uuid5(uuid.NAMESPACE_URL,NAME)))
    st=obj['Stages'][0];st['baseColorMap']=st['baseColorMap'].replace('bne_tj_city',NAME)
    data[NAME]=obj
    p.write_bytes((json.dumps(data,indent=2,ensure_ascii=False)+'\n').encode())
if __name__=='__main__':build()
