"""Northern Moldova ceramic motifs, weathered industrial glazing and Romanian shops."""
from make_md_homes import ROOT,Image,ImageDraw,ImageFont,Path,json,copy,uuid,np
import math
MAT='bne_md_north'
SIGNS=('ALIMENTARA','PÂINE','FARMACIE','MAGAZIN','LIBRĂRIE','COFETĂRIE','ATELIER','DEPOZIT')
def build():
    atlas=Image.open(ROOT/'bne_md_homes.color.png').convert('RGB')
    def tile(t,img):
        atlas.paste(img.resize((512,512),Image.Resampling.LANCZOS),((4*(t//16)+t%4)*512,t%16//4*512))
    for t,text,c in zip((12,13,16,17,18,19,23,24),SIGNS,
                        ('#8b3521','#905526','#176751','#265372','#813d43','#a33c30','#336562','#3b5263')):
        sign=Image.new('RGB',(992,210),c)
        d=ImageDraw.Draw(sign)
        d.rounded_rectangle((9,9,982,200),9,outline='#f6dca0',width=6)
        font=ImageFont.truetype('arialbd.ttf',124)
        assert d.textlength(text,font=font)<932
        d.text((496,104),text,font=font,fill='#fff7d9',anchor='mm')
        tile(t,sign)
    rng=np.random.default_rng(109)
    glass=Image.new('RGB',(512,512),'#4c504e')
    d=ImageDraw.Draw(glass)
    for j in range(5):
        for i in range(6):
            x,y=i*85,j*102
            d.rectangle((x+4,y+4,x+81,y+98),tuple(np.clip(np.array([98,117,126])+rng.integers(-43,29),0,255)))
            d.line((x+4,y+98,x+81,y+98),'#b1a691',4)
            if rng.random()<.12:d.polygon([(x+4,y+5),(x+68,y+5),(x+34,y+42),(x+4,y+83)],'#363e44')
    tile(25,glass)
    rib=Image.new('RGB',(512,512),'#bcb5ab')
    d=ImageDraw.Draw(rib)
    for x in range(0,512,32):
        d.rectangle((x,0,x+8,512),'#dad7cd')
        d.rectangle((x+8,0,x+14,512),'#827b72')
    for j in range(45):
        x=int(rng.integers(512));d.line((x,512,x,int(rng.integers(347,510))),'#96765e',int(rng.integers(1,5)))
    tile(26,rib)
    for t,palette in [(14,['#eae4cf','#215076','#ba392f','#47764b']),
                      (20,['#fbf2dc','#7e2c2c','#cb5440','#38493a']),
                      (30,['#376779','#d6ab54','#a53826','#ece1b9']),
                      (31,['#983b27','#dfc170','#336974','#f0dfba'])]:
        im=Image.new('RGB',(512,512),palette[0]);d=ImageDraw.Draw(im)
        span=128 if t<30 else 256
        for x in range(span//2,512,span):
            for y in range(span//2,512,span):
                for radius,col in [(span*.49,1),(span*.406,0),(span*.33,3)]:
                    d.polygon([(x-radius,y),(x,y-radius),(x+radius,y),(x,y+radius)],palette[col])
                for j in range(8):
                    a=j*math.pi/4
                    X=x+.21*span*math.cos(a);Y=y+.21*span*math.sin(a)
                    q=.088*span
                    d.polygon([(x,y),(X-q,Y),(X,Y-q),(X+q,Y),(X,Y+q)],palette[2 if j%2 else 1])
                d.ellipse((x-span*.095,y-span*.095,x+span*.095,y+span*.095),palette[0])
        if t<30:
            im=im.crop((0,0,512,128))
            d=ImageDraw.Draw(im)
            for y in (3,122):d.line((0,y,512,y),palette[1],6)
        else:
            d=ImageDraw.Draw(im)
            for x in range(0,512,9):
                d.line((x,0,x,512),'#968572',1);d.line((0,x,512,x),'#968572',1)
        tile(t,im)
    atlas.save(ROOT/(MAT+'.color.png'))
    for file in ['materials','night']:
        path=Path('server/ps_assets')/(file+'.json')
        data=json.loads(path.read_bytes())
        obj=copy.deepcopy(data['bne_md_homes'])
        if file=='materials':
            obj.update(name=MAT,mapTo=MAT,persistentId=str(uuid.uuid5(uuid.NAMESPACE_URL,MAT)))
            st=obj['Stages'][0]
            st['baseColorMap']=st['baseColorMap'].replace('bne_md_homes',MAT)
        data[MAT]=obj
        path.write_bytes((json.dumps(data,indent=2,ensure_ascii=file=='night')+'\n').encode())
if __name__=='__main__':build()
