"""Generate Ashgabat marble, glass, woven flag panels, signs and lighting maps."""
import copy,json,math,uuid
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from make_tm_homes import medallion,PALETTES
import make_windows as win

NAME='bne_tm_city'

def build():
    atlas=Image.open('textures/bne_tj_city.color.png').convert('RGB')
    green='#006b49'
    for i in (9,10,11,12,13,14,15):
        im=Image.new('RGB',(512,512),green)
        d=ImageDraw.Draw(im)
        if i==9:
            # Precompress the horizontal axis for a 3:2 panel.
            d.rectangle((43,0,139,512),'#9a1422')
            for j in range(5):medallion(d,91,48+j*90,39,j,PALETTES[j%4])
            for s in (-1,1):d.arc((49,400,132,490),10 if s>0 else 90,90 if s>0 else 170,'#edcc66',6)
            d.ellipse((177,45,298,226),'white')
            d.ellipse((202,25,305,185),green)
            for x,y in ((247,69),(230,100),(264,101),(248,133),(282,133)):
                d.polygon([(x+math.sin(k*math.pi/5)*(4 if k%2 else 10),
                            y-math.cos(k*math.pi/5)*(6 if k%2 else 15)) for k in range(10)],'white')
        if i in (10,14):
            d.rectangle((2,2,510,510),'#fff7dd' if i==14 else green,outline='#dfb345',width=14)
            medallion(d,256,256,217,3,PALETTES[2 if i==10 else 3])
        if i==11:d.rectangle((0,0,512,512),'#fff9df')
        if i in (12,13):
            sign=Image.new('RGB',(1152,160),green)
            pen=ImageDraw.Draw(sign)
            pen.rectangle((4,4,1147,155),outline='#ebc356',width=6)
            pen.text((576,76),'MYHMANHANA' if i==12 else 'SÖWDA MERKEZI',
                     font=ImageFont.truetype('segoeuib.ttf',99),anchor='mm',fill='#fff6cd')
            im=sign.resize((512,512),Image.Resampling.LANCZOS)
        if i==15:
            d.rectangle((0,0,511,511),'#165190',outline='white',width=24)
            d.ellipse((172,64,227,119),'white')
            for path in [[(203,132),(174,228),(124,265),(105,313)],[(174,228),(227,270),(224,347)],
                         [(103,211),(136,154),(205,139),(261,190),(307,177)]]:
                d.line(path,'white',22,joint='curve')
            d.line([(51,340),(151,340),(151,388),(258,388),(258,433),(458,433)],'white',22)
        atlas.paste(im,(i%4*512,i//4*512))
    atlas.save('textures/'+NAME+'.color.png')
    path=Path('server/ps_assets/materials.json')
    data=json.loads(path.read_bytes())
    obj=copy.deepcopy(data['bne_tj_city'])
    obj.update(name=NAME,mapTo=NAME,persistentId=str(uuid.uuid5(uuid.NAMESPACE_URL,NAME)))
    st=obj['Stages'][0]
    st['baseColorMap']=st['baseColorMap'].replace('bne_tj_city',NAME)
    # One draw material with gloss reserved for glass and the gold light bands.
    rough=Image.new('L',atlas.size,168)
    d=ImageDraw.Draw(rough)
    for i in range(6):
        for x in range(6,506,125):
            for y in range(6,506,125):
                u=i%4*512+x
                v=i//4*512+y
                if i<4:d.rectangle((u+4,v+4,u+121,v+118),49)
                else:d.rectangle((u+24,v+13,u+101,v+101),69)
    d.rectangle((1536,1024,2047,1535),75)
    rough.convert('RGB').save('textures/'+NAME+'_r.data.png')
    st.update(roughnessFactor=1.,roughnessMap=st['baseColorMap'].replace('.color.png','_r.data.png'))
    data[NAME]=obj
    path.write_bytes((json.dumps(data,indent=2,ensure_ascii=False)+'\n').encode())
    win.NAMES.update(json.loads(win.CONFIG.read_bytes()))
    win.ashgabat_windows()
    win.CONFIG.write_bytes((json.dumps(win.NAMES,indent=2)+'\n').encode())

if __name__=='__main__':build()
