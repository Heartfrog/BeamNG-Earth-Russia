"""Kazakhstan road signs on offline route and geometry fixtures. --preview writes a DDS contact sheet."""
from check_gesigns import (geodesy,np,tempfile,patch,guides,rugantry,signroads,line,
                            box,ground,scene,ge,Path,Image,ruplates,pav)
import kzguides as kz,uajunction,kmplates,highwaydetail,rusigns,sys,math,gzip,json
from types import SimpleNamespace as NS

def centered(y,x):
    return geodesy.EnuFrame(y-128/111195,x-128/(111195*math.cos(math.radians(y))))

def checks(td):
    p=guides.PROFILES['KZ'];f=centered(51.125,71.43)
    assert kz.interior(f,box) and not kz.interior(centered(55.75,37.62),box)
    assert kz.routes('KАZ01;КZ05-09; E 012|AH 61')==['KAZ01','KZ05-09','E012','AH61']
    assert kz.route('М-36')=='M-36' and kz.route('40','e-road')=='E40'
    assert not any([kz.route('M36','RU:road'),kz.route('KAZ99'),kz.route('E49'),kz.route('R67')])
    assert kz.street('ә ғ қ ң ө ұ ү һ і')=='Ә Ғ Қ Ң Ө Ұ Ү Һ І' and kz.number('14ә')=='14Ә' and not kz.number('1;2')
    assert guides.posted(dict(routes=['KАZ01;E 125'],names=['Karaganda']),p)==(['ҚАРАҒАНДЫ'],['KAZ01','E125'])
    assert guides.destination('Аэропорт',p)=='ӘУЕЖАЙ'
    assert 'АСТАНА' in guides.towns(None,51.13,71.4).names
    table=guides.ds.RouteTable()
    name='ҚАРАҒАНДЫ'
    pl=guides.ds.Places(dict(places=[dict(lon=73.10266,lat=49.8161,name=name,cc='KZ')]))
    row=[0,0,table.id('KZ:national','KАZ01;E 125'),-1,-1,0,999000,-1,0]
    t,marks,dest=guides.ds._row_content(p.style,row,table,pl,1,[(100,1)],False)
    assert marks==[(0,'kaz','KAZ01'),(2,'e','E125')],marks
    y,x,dy,dx,ref,intl,n,km=next(r for r in kz.data()['guides'] if r[4]=='KAZ01' and r[6]==name and r[-1]==40)
    a=centered(y,x)
    assert kz.distance(y,x,[ref],n)=='40 км' and not kz.distance(y,x,['KAZ02'],n)
    measured=kz.measured(a,[128,128],[(t,marks,dest)])[0][2]
    assert measured==[(name,'','40 км')],measured
    big=[('m',signroads.Spec(14.,'motorway',True,1),line,14.)]
    gantry=rugantry.Gantries(f,box,ground,big,[])
    with patch.object(ge,'text',wraps=ge.text) as text:
        assert gantry.junction(np.array([0.,0.,1.,0.,128.,128.]),[(t,[(m,r) for _,m,r in marks],measured)],p.style,'freeway',td,'/test',{})
        ring=uajunction.face([(0,'KAZ02','КӨКШЕТАУ'),(-1,'KAZ03','ҚОСТАНАЙ'),(1,'KAZ01','ҚАРАҒАНДЫ')],td,'/test',p)
        latin=guides.panel(0,['АЛМАТЫ'],['KAZ06','AH5'],'','road',td,'/test',p)
        names={c.args[2] for c in text.call_args_list}
        assert {'KAZ01','E125',name,'КАРАГАНДА','ҚОСТАНАЙ','КОСТАНАЙ','АЛМАТЫ','ALMATY','40 км'}<=names,names
    v=np.array([dx*111195*math.cos(math.radians(y)),dy*111195]);v/=np.linalg.norm(v)
    segment=np.c_[[[128,128]-v*150,[128,128]+v*150],[0.,0.]]
    roads=[('m',big[0][1],segment,14.)]
    assert scene(a,{},td,roads=roads)[1] and not scene(a,{},td,roads=roads,enabled=False)[1]
    assert highwaydetail.profile(a,box)[0]=='KZ'
    y,x,m,_=next(iter(json.loads(gzip.decompress(Path('server/data/kz_km.bin').read_bytes()))['cells'].values()))[0]
    r=[('m',NS(cls='trunk',kind='paved',urban=False,dir=1,oneway=True,width=14.,link=False),line,14.)]
    assert list(kmplates.candidates(centered(y,x),box,r,'KZ'))[0][0]==m
    long=[('road',signroads.Spec(9.,'trunk',False,0),np.array([[-250.,128.,0.],[550.,128.,0.]]),9.)]
    for y,x,kind in kz.data()['hazards']:
        boards=[]
        kz.add(centered(y,x),box,ground,long,lambda *args:boards.append(args),td,'/test')
        hits=[r for r in boards if r[-1]==kind]
        assert len(hits)==2 and hits[0][1]@hits[1][1]<-.99
    assert all(kz.route(r[4])==r[4] and r[-1]>0 for r in kz.data()['guides'])
    # Exercise three arms with long Cyrillic names and regional shields.
    assert uajunction.face([(-1,'KZ05-09','ПЕТРОПАВЛ'),(1,'KAZ08','ӨСКЕМЕН')],td,'/test',p)
    site=kz.data()['sites'][0]
    assert scene(centered(*site[:2]),{},td)[1]
    batch=ruplates.Batch(NS(cache_dir=td,cell=lambda *a,**kw:NS(layers={})),f,box)
    assert batch.kz
    batch.points=np.array([[15.,15.]])
    batch.addresses=[('ҚОНАЕВ КӨШЕСІ','14Ә')]
    batch.a=np.array([[0.,0.]]);batch.b=np.array([[30.,0.]]);batch.names=np.array(['ҚОНАЕВ КӨШЕСІ'])
    spec=NS(min_h=0,height=8,deck=False,cls='house',holes=[],seed=.32,ring=np.array([[10,10],[20,10],[20,20],[10,20]]))
    mesh=(np.array([[10,10,0],[20,10,0],[20,10,8],[10,10,8]]),None,np.array([[0,1,2],[0,2,3]]))
    batch.visit((spec,0,0),mesh)
    assert batch.result()[4]==('bne_kz_addresses',)
    assert len(rusigns.KZ_FACES)==16
    for style in range(4):
        xyz,uv=ruplates.plaque(np.zeros(3),np.array([0.,-1.]),'ӘҒҚҢӨҰҮҺІ КӨШЕСІ','42А',style,kz=True)
        assert len(xyz)==len(uv) and uv.min()>=0 and uv.max()<=1
    airport=guides.panel(1,[p.airport],[],'500 м','road',td,'/test',p)
    fuel=guides.icon('fuel','100 м',td,'/test')
    if '--preview' in sys.argv:
        from PIL import ImageDraw,ImageFont
        im=Image.new('RGB',(1400,1212),'#152533')
        d=ImageDraw.Draw(im)
        d.text((34,17),'ҚАЗАҚСТАН    /    Жол белгілері',font=ImageFont.truetype('segoeuib.ttf',38),fill='white')
        def paste(face,x,y,w,h):
            pic=Image.open(Path(td)/(face[0]+'.dds')).convert('RGB')
            im.paste(pic.resize((w,h),Image.Resampling.LANCZOS),(x,y))
        paste(ring,32,94,546,546)
        paste(guides.panel(0,[name],['KAZ01','E125'],'40 км','freeway',td,'/test',p),606,94,760,187)
        paste(latin,606,298,760,187)
        paste(airport,606,502,760,190)
        paste(kz.face(td,'/test',*next(r[2:] for r in kz.data()['sites'] if r[2]=='ӨЛКЕТАНУ МҰРАЖАЙЫ')),32,661,382,191)
        paste(fuel,438,661,132,191)
        paste(kz.face(td,'/test','ҚАРЛЫ БОРАН','МЕТЕЛЬ','snow'),606,708,370,185)
        paste(kz.face(td,'/test','МАЛ ӨТКЕЛІ','ПЕРЕГОН СКОТА','cattle'),996,708,370,185)
        atlas=Image.open('textures/bne_kz_traffic.color.png')
        for i in range(16):
            a,b=i%4*512,i//4*512
            pic=atlas.crop((a,b,a+512,b+512)).resize((78,78),Image.Resampling.LANCZOS)
            im.paste(pic,(32+i*84,927))
        # Reconstruct each plaque from the same face quads and texture UVs as the client.
        atlas=Image.open('textures/bne_kz_addresses.color.png')
        for j,(label,number) in enumerate([('ҚОНАЕВ КӨШЕСІ','14Ә'),('ӘЛ-ФАРАБИ ДАҢҒЫЛЫ','72'),('ЖІБЕК ЖОЛЫ','8/1')]):
            xyz,uv=ruplates.plaque(np.zeros(3),np.array([0.,-1.]),label,number,j,kz=True)
            for quad,tex in zip(xyz.reshape(-1,4,3),uv.reshape(-1,4,2)):
                pix=np.round((quad[:,[0,2]]*[1,-1]+[1.28,.28])*166).astype(int)
                uvbox=np.round((tex*[1,-1]+[0,1])*2048).astype(int)
                a,b=pix.min(0);w,h=np.ptp(pix,axis=0)
                if w*h:
                    patch_image=atlas.crop((*uvbox.min(0),*uvbox.max(0))).resize((w,h),Image.Resampling.LANCZOS)
                    im.paste(patch_image,(int(32+j*458+a),int(1060+b)))
        im.save('docs/kazakhstan-signs.png')
    print('KZ signage checks passed')
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as td:checks(td)
