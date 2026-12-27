"""Uzbek road signs and house numbers. Use --preview to render the game textures."""
from check_kzroads import centered,NS,box,ground,scene,ge,Path,Image,ruplates,signroads,line
from check_kzroads import np,tempfile,patch,guides,rugantry,uajunction,kmplates,highwaydetail,rusigns,sys,math
import uzguides as uz

def checks(td):
    p=guides.PROFILES['UZ'];f=centered(41.312,69.278)
    assert uz.interior(f,box) and not uz.interior(centered(38.573,68.779),box)
    assert uz.routes('А-380; D7; E 40; AH63')==['A380','D007','E40','AH63']
    assert uz.route('6','e-road')=='E006' and uz.route('7','AsianHighway')=='AH7'
    assert not any([uz.route('M41','RU:road'),uz.route('KAZ01'),uz.route('E49'),uz.route('D241')])
    assert uz.street("O' G’ Sh Ch Ng")=='Oʻ Gʻ SH CH NG' and uz.number('14а')=='14A' and not uz.number('13;14')
    assert guides.posted(dict(routes=['A380;E 40;AH63'],names=['Нукус']),p)==(['NUKUS'],['A380','E40','AH63'])
    assert guides.destination('Toshkent aeroporti',p)==p.airport==guides.destination('Аэропорт',p)
    assert 'TOSHKENT' in guides.towns(None,41.312,69.278).names
    table=guides.ds.RouteTable()
    name='NUKUS'
    pl=guides.ds.Places(dict(places=[dict(lon=59.61,lat=42.46,name=name,cc='UZ')]))
    row=[0,0,table.id('UZ:international','A380;E 40'),-1,-1,0,999000,-1,0]
    t,marks,dest=guides.ds._row_content(p.style,row,table,pl,1,[(100,1)],False)
    assert marks==[(0,'uz_ma','A380'),(2,'e','E40')],marks
    y,x,dy,dx,ref,intl,n,km=next(r for r in uz.data()['guides'] if r[4]=='A380' and r[6]==name and r[-1]==10 and len(r[5])==2)
    a=centered(y,x)
    local=uz.profile(p,y,x)
    assert local.style['kaa'] and not uz.karakalpak(41.312,69.278)
    assert uz.distance(y,x,[ref],n)=='10 km' and not uz.distance(y,x,['M39'],n)
    measured=uz.measured(a,[128,128],[(t,marks,dest)])[0][2]
    assert measured==[(name,'','10 km')],measured
    big=[('m',signroads.Spec(14.,'motorway',True,1),line,14.)]
    gantry=rugantry.Gantries(f,box,ground,big,[])
    with patch.object(ge,'text',wraps=ge.text) as text:
        assert gantry.junction(np.array([0.,0.,1.,0.,128.,128.]),[(t,[(m,r) for _,m,r in marks],measured)],p.style,'freeway',td,'/test',{})
        ring=uajunction.face([(0,'M39','TOSHKENT'),(-1,'M37','BUXORO'),(1,'D065','SAMARQAND')],td,'/test',p)
        latin=guides.panel(0,['ANGREN'],['A373','E007','AH7'],'','road',td,'/test',p)
        board=guides.panel(0,[name],[ref]+intl,'10 km','road',td,'/test',local)
        names={c.args[2] for c in text.call_args_list}
        assert {'A380','E40','AH63',name,'НУКУС','NÓKIS','TOSHKENT','ТАШКЕНТ','10 km'}<=names,names
    v=np.array([dx*111195*math.cos(math.radians(y)),dy*111195]);v/=np.linalg.norm(v)
    segment=np.c_[[[128,128]-v*150,[128,128]+v*150],[0.,0.]]
    roads=[('m',big[0][1],segment,14.)]
    assert scene(a,{},td,roads=roads)[1] and not scene(a,{},td,roads=roads,enabled=False)[1]
    assert highwaydetail.profile(a,box)[0]=='UZ'
    assert all(uz.route(r[4])==r[4] and r[-1]>0 and uz.names()[0][r[6]][0] for r in uz.data()['guides'])
    assert any(r[6]=='TOSHKENT' for r in uz.data()['guides'])
    assert not uz.street('nan') and not uz.street('None')
    assert uz.town('Nókis')=='NUKUS' and uz.town('Ташкент')=='TOSHKENT'
    r=[('m',NS(cls='trunk',kind='paved',urban=False,dir=1,oneway=True,width=14.,link=False),line,14.)]
    for group in uz.data('km')['cells'].values():
        for y,x,num,_ in group:
            at=centered(y,x)
            assert list(kmplates.candidates(at,box,r,'UZ'))[0][0]==num
            jobs=highwaydetail.plan(at,box,r,[],[],[],[],lambda p:p[:,0]*0)
            assert len(jobs)==1 and jobs[0][0]==num
            assert highwaydetail.append(None,jobs,box)
    terminal=next(t for t in uz.data()['terminals'] if abs(t[0]-41.26098)<.001)
    assert any('_uz_air_v2_near' in key for key in scene(centered(*terminal),{},td)[1])
    site=next(s for s in uz.data()['sites'] if s[2]=='REGISTON MAYDONI')
    assert scene(centered(*site[:2]),{},td)[1]
    # Three-arm and four-arm road geometry with mapped exit references.
    spec=signroads.Spec(8.,'primary',False,0)
    assert uz.risk(42.,64.,0)=='camel'
    assert uz.risk(*uz.data()['pasture'][0],99)=='cattle'
    assert not uz.risk(41.312,69.278,99)
    got=[]
    uz.warnings(centered(*uz.data()['pasture'][0]),box,[('road',spec,line+[ [0,0,0],[50,0,0] ],8.)],lambda *args:got.append(args[-1]),td,'/test',False)
    assert 'cattle' in got,got
    circle=[]
    for j in range(4):
        angles=np.linspace(j*np.pi/2,(j+1)*np.pi/2,9)
        curve=np.c_[20*np.cos(angles),20*np.sin(angles),np.zeros(9)]
        circle.append(('ring'+str(j),spec._replace(oneway=True,dir=1),curve+[128.,128.,0.],8.))
        circle.append(('osm:w42:'+str(j),spec,np.array([curve[0],curve[0]*8])+[128.,128.,0.],8.))
    class Layer(NS):
        def __len__(self):return len(self.ids)
    routes=Layer(ids=list('0123'),attrs={'routes_txt':['UZ:international|M39|0|1']*4})
    for arms in (circle,circle[:-1]):
        assert scene(f,{'road_routes':routes},td,roads=arms)[1]
    point=NS(ids=['terminal'],attrs={'basic_category':['airport_terminal'],'confidence':[.95]},
             xy_in=lambda f:np.array([[200.,100.,0.]]),part_off=[0],ring_off=[0],coord_off=[0])
    assert scene(f,{'places':point},td)[1]
    # An OSM house number matched to a localized Overture street.
    road=NS(attrs={'name':['Navoi'],'name_ru':['Навои'],'name_uz':['Navoiy koʻchasi'],'class':['residential']},
            xy_in=lambda f:np.array([[0.,0.],[30.,0.]]),part_off=[0,1],ring_off=[0,1],
            coord_off=[0,2],parts=lambda j,xy:[[xy]])
    yy,xx,_=f.enu_to_geodetic(15.,15.,0.)
    with patch.object(uz,'nearby',return_value=[]),patch.object(ruplates.data,'keys',return_value=['key']),patch.object(ruplates.data,'path',return_value=Path(td)),patch.object(ruplates.data,'load',return_value=[(xx,yy,'Navoi','14A')]):
        batch=ruplates.Batch(NS(cache_dir=td,cell=lambda *a,**kw:NS(layers={'roads':road})),f,box)
    assert batch.uz and batch.addresses==[('NAVOIY KOʻCHASI','14A')],batch.addresses
    spec=NS(min_h=0,height=8,deck=False,cls='house',holes=[],seed=.32,ring=np.array([[10,10],[20,10],[20,20],[10,20]]))
    mesh=(np.array([[10,10,0],[20,10,0],[20,10,8],[10,10,8]]),None,np.array([[0,1,2],[0,2,3]]))
    batch.visit((spec,0,0),mesh)
    assert batch.result()[4]==('bne_uz_addresses',)
    # Exercise the bundled address cells with no online address cache.
    lon,lat,street,num=uz.AddressCells.get('413:692')[0]
    with patch.object(ruplates.data,'keys',return_value=[]):
        real=ruplates.Batch(NS(cache_dir=td),centered(lat,lon),box)
    assert (street,num) in real.addresses
    assert len(rusigns.KG_FACES)==16 and rusigns.KG_FACES['info.crossing_right']=='5.16.2'
    for style in range(4):
        xyz,uv=ruplates.plaque(np.zeros(3),np.array([0.,-1.]),'GʻALABA KOʻCHASI','42A',style,uz=True)
        assert len(xyz)==len(uv) and uv.min()>=0 and uv.max()<=1
    airport=guides.panel(1,[p.airport],[],'500 м','road',td,'/test',p)
    fuel=guides.icon('fuel','100 m',td,'/test')
    if '--preview' in sys.argv:
        from PIL import ImageDraw,ImageFont
        im=Image.new('RGB',(1400,1212),'#152533')
        d=ImageDraw.Draw(im)
        d.text((34,17),'OʻZBEKISTON    /    Yoʻl belgilari',font=ImageFont.truetype('segoeuib.ttf',38),fill='white')
        def paste(face,x,y,w,h):
            pic=Image.open(Path(td)/(face[0]+'.dds')).convert('RGB')
            im.paste(pic.resize((w,h),Image.Resampling.LANCZOS),(x,y))
        paste(ring,32,94,546,546)
        paste(board,606,94,760,187)
        paste(latin,606,298,760,187)
        paste(airport,606,502,760,190)
        paste(uz.face(td,'/test',*site[2:]),32,661,382,191)
        paste(fuel,438,661,132,191)
        paste(uz.face(td,'/test','TUYALAR','ВЕРБЛЮДЫ','camel'),606,708,370,185)
        paste(uz.face(td,'/test','MOL HAYDASH','ПЕРЕГОН СКОТА','cattle'),996,708,370,185)
        atlas=Image.open('textures/bne_kz_traffic.color.png')
        for i in range(16):
            a,b=i%4*512,i//4*512
            pic=atlas.crop((a,b,a+512,b+512)).resize((78,78),Image.Resampling.LANCZOS)
            im.paste(pic,(32+i*84,927))
        # Reconstruct each plaque from the same face quads and texture UVs as the client.
        atlas=Image.open('textures/bne_uz_addresses.color.png')
        for j,(label,number) in enumerate([('NAVOIY KOʻCHASI','14A'),('SHIROQ KOʻCHASI','72'),('GʻALABA KOʻCHASI','8/1')]):
            xyz,uv=ruplates.plaque(np.zeros(3),np.array([0.,-1.]),label,number,j,uz=True)
            for quad,tex in zip(xyz.reshape(-1,4,3),uv.reshape(-1,4,2)):
                pix=np.round((quad[:,[0,2]]*[1,-1]+[1.28,.28])*166).astype(int)
                uvbox=np.round((tex*[1,-1]+[0,1])*2048).astype(int)
                a,b=pix.min(0);w,h=np.ptp(pix,axis=0)
                if w*h:
                    patch_image=atlas.crop((*uvbox.min(0),*uvbox.max(0))).resize((w,h),Image.Resampling.LANCZOS)
                    im.paste(patch_image,(int(32+j*458+a),int(1060+b)))
        im.save('docs/uz-roads.jpg',quality=95,subsampling=0)
    print('UZ signage checks passed')
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as td:checks(td)
