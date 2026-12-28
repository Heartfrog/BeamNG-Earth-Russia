"""Moldova. Vector traffic symbols and two four-style plaque atlases."""
import sys,json,uuid,math
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageOps
sys.path.insert(0,'server')
import mdrefs
# Shared Vienna symbol geometry from make_kz_signs, with local warning and crossing borders.
R,B,W,K='#db172b','#00519f','white','#12151a'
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
        if i in (0,2,3,4,5):
            d.polygon([(256,23),(508,469),(4,469)],'#ffdf35')
            d.polygon([(256,55),(480,451),(32,451)],R)
        else:d.polygon([(256,30),(503,464),(9,464)],R)
        d.polygon([(256,111),(433,421),(79,421)],W)
        if i==0:arrows(256,304,94,30,K)
        if i==1:
            d.rounded_rectangle((216,175,296,407),26,K)
            for j,c in enumerate((R,'#ffc206','#00a957')):d.ellipse((226,189+j*72,286,249+j*72),c)
        if i in (2,3):d.line([(213,394),(213,319),(226,287),(252,271),(332,271)],K,40,joint='curve')
        if i in (4,5):d.line([(209,396),(209,354),(298,288),(298,253),(238,253)],K,37,joint='curve')
        if i==6:im=ImageOps.flip(im)
        if i==14:
            for s in (-1,1):d.line([(256+s*x,y) for x,y in ((72,392),(72,326),(39,272),(39,215))],K,27,joint='curve')
    if i==7:
        for r,color in [(266,R),(254,W),(241,R)]:d.polygon(octagon(r),color)
        d.text((256,249),'STOP',W,font=ImageFont.truetype('arialbd.ttf',147),anchor='mm')
    if i in (8,9,10):d.ellipse((9,9,502,502),R if i==8 else B)
    if i==8:d.rectangle((69,205,443,307),W)
    if i==9:arrows(256,256,164,51,W)
    if i==10:
        for x in (140,372):d.ellipse((x-75,229,x+75,379),outline=W,width=16)
        d.line([(140,304),(211,191),(252,304),(140,304),(311,192),(213,192),(187,146),(226,146)],W,15)
        d.line([(372,304),(293,126),(348,126)],W,16)
    if i in (11,12,13,15):d.rectangle((13,13,498,498),B)
    if i in (12,13,15):d.rectangle((12,12,499,499),outline='#ffdf35',width=14)
    if i==11:d.polygon([(256,60),(393,210),(311,210),(311,448),(201,448),(201,210),(119,210)],W)
    if i in (12,13):
        d.polygon([(256,42),(486,456),(26,456)],W)
        for j in range(-2,3):
            x=256+j*72
            d.polygon([(x-23,446),(x+23,446),(x+16-j*4,415),(x-16-j*4,415)],K)
        d.ellipse((218,157,263,202),K)
        for pts,w in [([(246,214),(276,299)],40), ([(276,294),(225,342),(203,403)],25), ([(269,285),(294,354),(354,390)],24), ([(174,289),(213,273),(245,216),(308,237),(324,295)],19)]:d.line(pts,K,w,joint='curve')
    if i==15:
        d.rectangle((211,164,301,457),W);d.rectangle((87,58,425,221),W);d.rectangle((99,70,413,209),R)
    if i in (3,5,13):im=ImageOps.mirror(im)
    atlas.paste(im,(i%4*512,i//4*512))
atlas.save('textures/bne_md_traffic.color.png')

path=Path('server/ps_assets/materials.json')
m=json.loads(path.read_bytes())
def entry(src,name):
    m[name]=json.loads(json.dumps(m[src]).replace(src,name))
    m[name]['persistentId']=str(uuid.uuid5(uuid.NAMESPACE_URL,'beamng-earth/'+name))

entry('bne_kz_traffic','bne_md_traffic')
for chars,name in ((mdrefs.RO,'bne_md_addresses'),(mdrefs.RU,'bne_md_east_addresses')):
    assert len(chars)<=64
    im=Image.new('RGB',(2048,2048))
    d=ImageDraw.Draw(im)
    font=ImageFont.truetype('segoeuib.ttf',89)
    for n,(bg,fg) in enumerate([('#12498a','white'),('#fff9e9','#143861'),('#186457','white'),('#132f54','#ffeabb')]):
        x=n%2*1024;y=n//2*1024
        d.rectangle((x,y,x+1023,y+1023),bg)
        for i,c in enumerate(chars):
            a=x+128*(i%8);b=y+128*(i//8)
            if c=='_':d.rectangle((a,b,a+127,b+127),fg)
            else:d.text((a+64,b+64),c,fg,font=font,anchor='mm')
    im.save('textures/'+name+'.color.png')
    entry('bne_kz_addresses',name)
path.write_bytes((json.dumps(m,indent=2,ensure_ascii=False)+chr(10)).encode())
