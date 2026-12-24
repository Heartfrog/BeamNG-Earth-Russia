"""Original game artwork following the Georgian Service Agency sign catalogue."""
import math,json,uuid
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageOps
R,B,W,K='#d91727','#075bad','white','#12151a'
atlas=Image.new('RGB',(2048,2048),W)
def arrows(cx,cy,r,w,col):
    for j in range(3):
        t=math.radians(-90+j*120)
        def p(a,b):return cx+a*math.cos(t)-b*math.sin(t),cy+a*math.sin(t)+b*math.cos(t)
        d.arc((cx-r,cy-r,cx+r,cy+r),-90+j*120,-9+j*120,col,width=w)
        d.polygon([p(r-w/2,-w*.96),p(r+w*.52,w*.36),p(r-w*1.55,w*.36)],col)
def octagon(r):
    return [(256+math.cos(math.pi*(i+.5)/4)*r,256+math.sin(math.pi*(i+.5)/4)*r) for i in range(8)]
for i in range(16):
    im=Image.new('RGB',(512,512),W)
    d=ImageDraw.Draw(im)
    if i<=6 or i==14:
        d.polygon([(256,26),(506,463),(6,463)],R)
        d.polygon([(256,111),(433,421),(79,421)],W)
        if i==0:arrows(256,304,94,30,K)
        if i==1:
            d.rounded_rectangle((216,175,296,407),39,K)
            for j,c in enumerate((R,'#ffc206','#00a957')):d.ellipse((226,189+j*72,286,249+j*72),c)
        if i in (2,3):d.line([(213,394),(213,319),(226,287),(252,271),(332,271)],K,40,joint='curve')
        if i in (4,5):d.line([(209,396),(209,354),(298,288),(298,253),(238,253)],K,37,joint='curve')
        if i==6:im=ImageOps.flip(im)
        if i==14:
            for s in (-1,1):d.line([(256+s*x,y) for x,y in ((72,392),(72,326),(39,272),(39,215))],K,27,joint='curve')
    if i==7:
        for r,color in [(264,R),(256,W),(244,R)]:d.polygon(octagon(r),color)
        d.text((256,246),'STOP',W,font=ImageFont.truetype('arialbd.ttf',153),anchor='mm')
    if i in (8,9,10):d.ellipse((9,9,502,502),R if i==8 else B)
    if i==8:d.rectangle((64,209,448,303),W)
    if i==9:arrows(256,256,171,48,W)
    if i==10:
        for x in (140,372):d.ellipse((x-75,229,x+75,379),outline=W,width=16)
        d.line([(140,304),(211,191),(252,304),(140,304),(311,192),(213,192),(187,146),(226,146)],W,15)
        d.line([(372,304),(293,126),(348,126)],W,16)
    if i in (11,12,13,15):d.rectangle((13,13,498,498),B)
    if i==11:d.polygon([(256,54),(410,219),(310,219),(310,448),(202,448),(202,219),(102,219)],W)
    if i in (12,13):
        d.polygon([(256,42),(486,456),(26,456)],W)
        for x in range(51,440,65):d.polygon([(x,441),(x+42,441),(x+29,420),(x+4,420)],K)
        d.ellipse((218,157,263,202),K)
        for pts,w in [([(246,214),(276,299)],40), ([(276,294),(225,342),(203,403)],25), ([(269,285),(294,354),(354,390)],24), ([(174,289),(213,273),(245,216),(308,237),(324,295)],19)]:d.line(pts,K,w,joint='curve')
    if i==15:
        d.rectangle((211,164,301,457),W);d.rectangle((87,58,425,221),W);d.rectangle((99,70,413,209),R)
    if i in (3,5,13):im=ImageOps.mirror(im)
    atlas.paste(im,(i%4*512,i//4*512))
name='bne_ge_traffic'
atlas.save('textures/'+name+'.color.png')
path=Path('server/ps_assets/materials.json')
m=json.loads(path.read_bytes())
base=m['bne_ru_traffic']
stage=base['Stages'][0]
m[name]=dict(base,name=name,mapTo=name,persistentId=str(uuid.uuid5(uuid.NAMESPACE_URL,name)),
             Stages=[dict(stage,baseColorMap=stage['baseColorMap'].replace(base['name'],name))])
path.write_bytes((json.dumps(m,ensure_ascii=False,indent=2)+'\n').encode())
