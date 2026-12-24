"""Original Armenian roadside graphics. 32 padded cells, 512 by 256 each."""
import copy,json,uuid,math
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
NAME='bne_am_street'
ADS=[
 ('ԾԻՐԱՆ','ԱՐԱՐԱՏԻ ԱՅԳԻՆԵՐԻՑ','154941','f8af36','fruit'),
 ('ՍԵՎԱՆ','ՀԱՆԳԻՍՏ ԼՃԻ ԱՓԻՆ','12447b','58d6db','lake'),
 ('ՍՈՒՐՃ','ԹԱՐՄ ԲՈՒՅՐ','61283b','ffbb73','cup'),
 ('ԴԻԼԻՋԱՆ','ԲԱՑԱՀԱՅՏԻՐ ԲՆՈՒԹՅՈՒՆԸ','123c36','9ac473','mount'),
 ('ՆՈՒՌ','ԲՆԱԿԱՆ ՀՅՈՒԹ','731833','fa6a52','fruit'),
 ('ԳԱԹԱ','ՏԱՔ ԹԽՎԱԾՔ','773b27','f4b844','bread'),
 ('ԱՐԱԳ','ԲՋՋԱՅԻՆ ԿԱՊ','312260','c780ff','bars'),
 ('ԵՐԵՎԱՆ','ՋԱԶԻ ԵՐԵԿՈ','172447','ef7353','bars'),
 ('ՋՈՒՐ','ԼԵՌՆԱՅԻՆ ԱՂԲՅՈՒՐ','096583','75ddef','mount'),
 ('ԽՆՁՈՐ','ԹԱՐՄ ՄԻՐԳ','293d1d','e95034','fruit'),
 ('ԱՐՇԱՎ','ԴԵՊԻ ԼԵՌՆԵՐ','86402e','ffac49','mount'),
 ('ՀԱՑ','ԹՈՆՐԻ ԼԱՎԱՇ','422e23','e2a95d','bread')]
def build(NAME=NAME,ADS=ADS,labels=None,palette=None,mosaic=None):
    sheet=Image.new('RGB',(2048,2048))
    for i in range(32):
        im=Image.new('RGB',(512,256))
        d=ImageDraw.Draw(im)
        def text(x,y,s,w,h,color='white'):
            f=ImageFont.truetype('segoeuib.ttf',h)
            f=ImageFont.truetype('segoeuib.ttf',int(h*min(1,w/f.getlength(s))))
            d.text((x,y),s,font=f,fill=color,anchor='mm')
        if i<12:
            title,sub,bg,accent,icon=ADS[i]
            bg='#'+bg;ac='#'+accent
            d.rectangle((0,0,512,256),bg)
            d.ellipse((-112,-30,206,288),ac)
            if icon=='fruit':
                d.ellipse((32,80,164,212),bg);d.ellipse((41,88,155,202),'#ffedc4')
                d.ellipse((50,97,146,193),ac);d.ellipse((80,125,116,168),bg)
                d.polygon([(97,87),(104,53),(157,36),(139,70)],bg)
            elif icon in ('lake','mount'):
                d.ellipse((110,49,151,90),'#fff5d9')
                d.polygon([(0,173),(59,69),(97,127),(122,98),(182,173)],bg)
                d.polygon([(42,98),(59,69),(79,100),(60,90)],'white')
                for y in range(184,216,12):d.line((20,y,165-(y%5)*9,y),bg,5)
            elif icon=='cup':
                d.ellipse((114,110,178,163),outline=bg,width=10)
                d.rounded_rectangle((29,102,140,181),22,bg)
                d.line((26,194,146,194),bg,9)
                for x in (59,83,107):d.line((x,87,x-7,69,x,48),bg,6)
            elif icon=='bars':
                for j,h in enumerate((27,58,88,43,67,31)):
                    d.rounded_rectangle((28+j*24,128-h,42+j*24,128+h),6,bg)
            else:
                d.ellipse((25,62,168,202),bg);d.ellipse((34,71,159,193),ac)
                for x in (63,88,113):d.line((x,96,x+14,172),bg,6)
            text(353,99,title,264,63)
            d.line((237,151,471,151),ac,5)
            text(354,184,sub,269,27)
        elif i<16 and mosaic:mosaic(d,i-12)
        elif i<16:
            colors=['163442 237681 71bcb6 f0d7ac e77835','492a38 963e31 db804c f4c451 fcf0cb','192943 345aaa 6fa6af ead8b0 bd5748','1e453a 648568 c3c095 f6d8b2 c05d39'][i-12].split()
            for x in range(0,512,8):
                for y in range(0,256,8):
                    j=int(2+1.8*math.sin(x/32+y/47))
                    if (x-337)**2+(y-78)**2<52**2:j=4
                    if y>50+abs(x-154)*.81 or y>108+abs(x-245)*.92:j=0 if y>146+22*math.sin(x/35) else 3
                    if y>197+13*math.sin(x/28):j=1
                    d.rectangle((x,y,x+6,y+6),'#'+colors[j])
        else:
            s=labels[i-16] if labels else ['ԱՐԵՎ','ՎԱՆ','ԲԵՆԶԻՆ','ԿԱՆԳԱՌ','ՄԱՄՈՒԼ','ՍՈՒՐՃ','ՀԱՑ','ԿՐՊԱԿ','ԹԱՐՄ ՄԻՐԳ','ԾԻՐԱՆ','ՁՄԵՐՈՒԿ','ՄԵՂՐ','ԲԱՑ Է','ՍԱՌԸ ՋՈՒՐ','ԼԱՎԱՇ','ԾԱՂԻԿՆԵՐ'][i-16]
            bg='#'+palette[i-16] if palette else '#'+['b52930','096369','263853','205986','185177','763c2e','9e4621','17614a','317036','a8381d','166854','764222','ac3127','255ba2','953325','794669'][i-16]
            d.rectangle((0,0,512,256),bg)
            d.rectangle((15,16,496,239),outline='#ffe9b6',width=6)
            text(256,120,s,427,158)
        sheet.paste(im,(512*(i%4),256*(i//4)))
    sheet.save('textures/'+NAME+'.color.png')
    path=Path('server/ps_assets/materials.json')
    data=json.loads(path.read_bytes())
    obj=copy.deepcopy(data['bne_am_homes'])
    obj.update(name=NAME,mapTo=NAME,persistentId=str(uuid.uuid5(uuid.NAMESPACE_URL,NAME)))
    obj['Stages'][0]['baseColorMap']=obj['Stages'][0]['baseColorMap'].replace('bne_am_homes',NAME)
    data[NAME]=obj
    path.write_bytes((json.dumps(data,indent=2,ensure_ascii=False)+'\n').encode())
if __name__=='__main__':build()
