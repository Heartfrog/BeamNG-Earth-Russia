"""Localized fascia, enamel signs, red granite and relief panels. Preserve night UVs."""
from make_md_homes import ROOT,Image,ImageDraw,ImageFont,Path,json,copy,uuid,np
MAT='bne_md_east'
SIGNS=('ПРОДУКТЫ','ХЛЕБ','АПТЕКА','МАГАЗИН','ЦВЕТЫ','КАФЕ','КОНТРОЛЬ','ЗАВОД')
def build():
    atlas=Image.open(ROOT/'bne_md_homes.color.png').convert('RGB')
    def tile(t,img):
        atlas.paste(img.resize((512,512),Image.Resampling.LANCZOS),((4*(t//16)+t%4)*512,t%16//4*512))
    for t,text,c in zip((12,13,16,17,18,19,23,24),SIGNS,
                  ('#205784','#8f3c27','#207452','#213e69','#9e4055','#ab3931','#255071','#6c2722')):
        sign=Image.new('RGB',(968,198),c)
        d=ImageDraw.Draw(sign)
        d.rounded_rectangle((9,9,958,188),9,outline='#fdebd0',width=5)
        font=ImageFont.truetype('arialbd.ttf',119)
        assert d.textlength(text,font=font)<910
        d.text((484,102),text,font=font,fill='#fff7dd',anchor='mm')
        tile(t,sign)
    flag=Image.new('RGB',(1024,512),'#bd2527')
    d=ImageDraw.Draw(flag)
    d.rectangle((0,192,1024,319),'#227448')
    gold='#ffd456'
    d.arc((76,70,171,151),-91,159,gold,9)
    d.line([(89,74),(152,146)],gold,9)
    d.line([(70,98),(105,61)],gold,15)
    d.line([(111,139),(80,163)],gold,10)
    d.regular_polygon((118,36,16),5,outline=gold,width=3)
    tile(25,flag)
    tile(26,Image.fromarray(np.clip(np.random.default_rng(108).normal(198,24,(512,512)),0,255).astype('uint8')).convert('RGB'))
    relief=Image.new('RGB',(512,512),'#aba391')
    d=ImageDraw.Draw(relief)
    for y in range(0,512,128):
        for x in range(0,512,128):
            for i,color in enumerate(['#756d63','#dbcfbc','#b9af9c','#958c7e']):
                corners=[(x,y),(x+128,y),(x+128,y+128),(x,y+128)]
                d.polygon([corners[i],corners[(i+1)%4],(x+64,y+64)],color)
    tile(30,relief)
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
