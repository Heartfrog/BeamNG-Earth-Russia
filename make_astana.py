"""Build a shared 2K atlas for Astana glass, marble and Kazakh signs."""
import json,uuid,copy,random
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont

NAME='bne_kz_astana'
def build():
    atlas=Image.open('textures/bne_kz_homes.color.png').convert('RGB')
    rng=random.Random(1898)
    def cell(i,base):
        im=Image.new('RGB',(512,512),base)
        return im,ImageDraw.Draw(im)
    def save(i,im):
        atlas.paste(im,((i%4)*512,(i//4)*512))
    for i,rows in [(2,1),(3,4),(6,8)]:
        im,d=cell(i,'#253445')
        for row in range(rows):
            y=row*512//rows;h=512//rows
            for col in range(6):
                x=col*85
                shift=rng.randrange(-16,20)
                for j in range(int(h*.84)):
                    v=135+shift+int(80*j/h)
                    d.line((x+3,y+j,x+84,y+j),(v-14,v+1,v+14))
                d.rectangle((x,y,x+2,y+h),fill='#cdd9dd')
            d.line((0,y+h-4,511,y+h-4),fill='#dde3e4',width=4)
        save(i,im)
    for i in (8,9):
        im,d=cell(i,'#998e7e' if i==8 else '#312b25')
        if i==8:
            for y in range(0,512,64):
                for x in range(-64 if y%128 else 0,512,128):
                    v=rng.randint(211,237)
                    d.rectangle((x+2,y+2,x+127,y+63),fill=(v,v-6,v-17))
        else:
            for x in range(0,512,32):
                d.rectangle((x,0,x+26,511),fill='#c6a982')
                d.rectangle((x+4,0,x+6,511),fill='#f3dbb8')
            for y in (12,470):d.rectangle((0,y,511,y+29),fill='#efd4b3')
        save(i,im)
    for i,label,bg in [(12,'САУДА','#314f4a'),(13,'ОЙЫН','#702e24'),(15,'ОРТАЛЫҚ','#41334e')]:
        im=Image.new('RGB',(768,164),bg);d=ImageDraw.Draw(im)
        d.rectangle((9,9,758,154),outline='#e1bc7a',width=5)
        d.text((384,72),label,anchor='mm',font=ImageFont.truetype('segoeuib.ttf',93),fill='#ffedc6')
        save(i,im.resize((512,512)))
    # A continuous sky gradient with a dark horizon for the spherical shells.
    for i,grid in [(0,False),(1,True)]:
        im,d=cell(i,'white')
        for y in range(512):
            v=round(248-115*y/512+60*max(0,1-abs(y-310)/65))
            d.line((0,y,511,y),(v,v,min(255,v+5)))
        if grid:
            for p in range(0,513,128):
                d.line((p,0,p,511),'#516071',width=5)
                d.line((0,p,511,p),'#617083',width=4)
        save(i,im)
    atlas.save('textures/'+NAME+'.color.png')
    path=Path('server/ps_assets/materials.json')
    data=json.loads(path.read_bytes())
    obj=copy.deepcopy(data['bne_kz_homes'])
    obj.update(name=NAME,mapTo=NAME,persistentId=str(uuid.uuid5(uuid.NAMESPACE_URL,NAME)))
    obj['Stages'][0]['baseColorMap']=obj['Stages'][0]['baseColorMap'].replace('bne_kz_homes',NAME)
    obj['Stages'][0].update(roughnessFactor=.27,metallicFactor=.32)
    data[NAME]=obj
    path.write_bytes((json.dumps(data,indent=2,ensure_ascii=False)+'\n').encode())
if __name__=='__main__':build()
