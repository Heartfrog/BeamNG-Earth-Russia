"""Armenian fascia boards, stone reliefs and joinery. Run from the project root on Windows."""
import json,copy,uuid,math
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
NAME='bne_am_heritage'
SHOPS=('ԳՐՔԵՐ','ՍՐՃԱՐԱՆ','ԾԱՂԻԿՆԵՐ','ՀԱՑԱՏՈՒՆ','ԳԻՆԻ','ԴԵՂԱՏՈՒՆ','ԿՈՇԻԿՆԵՐ','ՀՈՒՇԱՆՎԵՐՆԵՐ',
       'ԹԵՅԱՐԱՆ','ՈՍԿԵՐՉԱԿԱՆ','ՀՐՈՒՇԱԿԵՂԵՆ','ՀԱԳՈՒՍՏ','ՄՐԳԵՐ','ԿՏՈՐԵՂԵՆ','ԱՐՎԵՍՏ','ԽԱՆՈՒԹ')
PAINT=('183d39','773331','2e4664','5c3529','51283d','235749','2d3039','15505c')

def build():
    atlas=Image.new('RGB',(2048,2048),'white')
    for i,name in enumerate(SHOPS):
        im=Image.new('RGB',(1024,256),'#'+PAINT[i%8])
        d=ImageDraw.Draw(im)
        d.rounded_rectangle((17,17,1007,239),18,outline='#edcd8d',width=5)
        for x in (67,957):
            d.polygon([(x,93),(x+21,128),(x,163),(x-21,128)],'#e8ba73')
        f=ImageFont.truetype('segoeuib.ttf',120)
        l,t,r,b=f.getbbox(name)
        mask=Image.new('L',(r-l,b-t))
        ImageDraw.Draw(mask).text((-l,-t),name,font=f,fill=255)
        w=min(820,round(mask.width*120/mask.height))
        im.paste('#fff3d4',(512-w//2,68,512-w//2+w,188),mask.resize((w,120),Image.Resampling.LANCZOS))
        atlas.paste(im.resize((512,128),Image.Resampling.LANCZOS),(512*(i%4),128*(i//4)))
    for i in range(12):
        im=Image.new('RGB',(512,512),'#292524')
        d=ImageDraw.Draw(im)
        if i<4:
            d.rectangle((0,0,512,512),'#ddd6cd')
            for r in (244,226,199,88,67,42):
                d.ellipse((256-r,256-r,256+r,256+r),outline='#80756d',width=12)
                d.ellipse((256-r,251-r,256+r,251+r),outline='white',width=5)
            for t in range(8+4*i):
                a=math.tau*t/(8+4*i)
                def pt(r,v):return (256+r*math.cos(a+v),256+r*math.sin(a+v))
                v=2.35/(8+4*i)
                d.polygon([pt(84,0),pt(139,v),pt(196,0),pt(139,-v)],'#fffaf5',outline='#796f65',width=7)
                d.polygon([pt(84,0),pt(139,v),pt(196,0),pt(139,0)],'#97887d')
        elif i<8:
            wood=('#513529','#48342e','#364e49','#62382c')[i-4]
            d.rectangle((12,9,500,503),wood,outline='#b38558',width=9)
            for x in (31,266):
                for y,Y in ((27,169),(185,360),(376,483)):
                    d.rectangle((x,y,x+215,Y),outline='#ac8258',width=8)
                    d.rectangle((x+12,y+12,x+203,Y-12),outline='#201c1a',width=6)
                d.ellipse((x+94,245,x+122,273),fill='#e9af52')
            d.line((256,0,256,512),'#171715',9)
        else:
            frame=('#c2af90','#8e6a4e','#805540','#c8c1b1')[i-8]
            d.rectangle((10,10,502,502),frame)
            n=2+i%3
            for j in range(n):
                x=26+int(468*j/n);X=15+int(468*(j+1)/n)
                for y in range(22,484):
                    q=round((484-y)*.096)+j*6
                    d.line((x,y,X,y),(31+q,42+q,56+q))
                if i==9 or i==11:d.polygon([(x,34),(X,34),(x+14,301),(x+33,479),(x,479)],'#a79c8e')
                d.rectangle((x,116,X,129),frame)
                if i==8:d.rectangle((x,324,X,333),frame)
        atlas.paste(im,(512*(i%4),512+512*(i//4)))
    atlas.save('textures/'+NAME+'.color.png')
    path=Path('server/ps_assets/materials.json')
    data=json.loads(path.read_bytes())
    obj=copy.deepcopy(data['bne_am_homes'])
    obj.update(name=NAME,mapTo=NAME,persistentId=str(uuid.uuid5(uuid.NAMESPACE_URL,NAME)))
    obj['Stages'][0]['baseColorMap']=obj['Stages'][0]['baseColorMap'].replace('bne_am_homes',NAME)
    data[NAME]=obj
    path.write_bytes((json.dumps(data,indent=2,ensure_ascii=False)+'\n').encode())

if __name__=='__main__':build()
