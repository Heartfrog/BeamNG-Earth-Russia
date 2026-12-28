"""Turkmen road signs and house numbers. Use --preview to render the game textures."""
from check_kzroads import centered,NS,box,ground,scene,ge,Path,Image,ruplates,signroads,line
from check_kzroads import np,tempfile,patch,guides,rugantry,uajunction,kmplates,highwaydetail,rusigns,sys,math
import tmguides as tm

def checks(td):
    p=guides.PROFILES['TM'];f=centered(37.94,58.38)
    assert tm.interior(f,box) and not tm.interior(centered(41.312,69.278),box)
    assert tm.routes('М-37; E 60; AH5')==['M37','E60','AH5']
    assert tm.route('3','e-road')=='E003' and tm.route('70','AsianHighway')=='AH70'
    assert tm.route('Р18')=='P-18' and not tm.route('M37','UZ:road') and not tm.route('E49')
    assert tm.street('ä ç ž ň ö ş ü ý')=='Ä Ç Ž Ň Ö Ş Ü Ý' and tm.number('14а')=='14A' and not tm.number('13;14')
    assert guides.posted(dict(routes=['M37;E 60;AH5'],names=['Ашхабад']),p)==(['AŞGABAT'],['M37','E60','AH5'])
    assert guides.destination('Aşgabat halkara howa menzili',p)==p.airport==guides.destination('Аэропорт',p)
    assert 'AŞGABAT' in guides.towns(None,37.94,58.38).names
    table=guides.ds.RouteTable()
    name='AŞGABAT'
    pl=guides.ds.Places(dict(places=[dict(lon=58.38,lat=37.94,name=name,cc='TM')]))
    row=[0,0,table.id('TM:national','M37;E 60;AH5'),-1,-1,0,999000,-1,0]
    t,marks,dest=guides.ds._row_content(p.style,row,table,pl,1,[(100,1)],False)
    assert marks==[(0,'tm_main','M37'),(2,'e','E60'),(3,'ah','AH5')],marks
    y,x,dy,dx,ref,intl,n,km=next(r for r in tm.data()['guides'] if r[4]=='M37' and r[6]==name and r[-1]==20 and len(r[5])==2)
    a=centered(y,x)
    assert tm.distance(y,x,[ref],n)=='20 km' and not tm.distance(y,x,['P-18'],n)
    measured=tm.measured(a,[128,128],[(t,marks,dest)])[0][2]
    assert measured==[(name,'','20 km')],measured
    big=[('m',signroads.Spec(14.,'motorway',True,1),line,14.)]
    gantry=rugantry.Gantries(f,box,ground,big,[])
    with patch.object(ge,'text',wraps=ge.text) as text:
        assert gantry.junction(np.array([0.,0.,1.,0.,128.,128.]),[(t,[(m,r) for _,m,r in marks],measured)],p.style,'freeway',td,'/test',{})
        ring=uajunction.face([(0,'P-1','DAŞOGUZ'),(-1,'M37','TÜRKMENBAŞY'),(1,'M37','MARY')],td,'/test',p)
        sample=next(r for r in tm.data()['guides'] if not r[4] and r[6]=='TÜRKMENABAT')
        latin=guides.panel(0,[sample[6]],[],str(sample[7])+' km','freeway',td,'/test',p)
        board=guides.panel(0,[name],[ref]+intl,'20 km','road',td,'/test',p)
        names={c.args[2] for c in text.call_args_list}
        assert {'M37','E60','AH5',name,'АШХАБАД','DAŞOGUZ','ДАШОГУЗ','20 km'}<=names,names
    v=np.array([dx*111195*math.cos(math.radians(y)),dy*111195]);v/=np.linalg.norm(v)
    segment=np.c_[[[128,128]-v*150,[128,128]+v*150],[0.,0.]]
    roads=[('m',signroads.Spec(10.,'trunk',True,1),segment,10.)]
    assert scene(a,{},td,roads=roads)[1] and not scene(a,{},td,roads=roads,enabled=False)[1]
    assert highwaydetail.profile(a,box)[0]=='TM'
    assert all(tm.route(r[4])==r[4] and r[-1]>0 and r[6] in tm.names()[0] for r in tm.data()['guides'])
    assert not tm.street('nan') and not tm.street('None')
    r=[('m',NS(cls='motorway',kind='paved',urban=False,dir=1,oneway=True,width=14.,link=False),line,14.)]
    for group in tm.data('km')['cells'].values():
        for y,x,num,_ in group[:1]:
            at=centered(y,x)
            assert any(c[0]==num for c in kmplates.candidates(at,box,r,'TM'))
            jobs=highwaydetail.plan(at,box,r,[],[],[],[],lambda p:p[:,0]*0)
            assert any(job[0]==num for job in jobs)
            assert highwaydetail.append(None,jobs,box)
    terminal=tm.data()['terminals'][0]
    assert any('_tm_air_v2_near' in key for key in scene(centered(*terminal),{},td)[1])
    site=next(s for s in tm.data()['sites'] if s[2]=='KÖNE NUSAÝ')
    assert scene(centered(*site[:2]),{},td)[1]
    # Three-arm and four-arm road geometry with mapped exit references.
    spec=signroads.Spec(8.,'primary',False,0)
    assert tm.risk(39.62,58.32,0)=='camel'
    assert tm.risk(*tm.data()['pasture'][0],99)=='cattle'
    assert not tm.risk(41.312,69.278,99)
    got=[]
    tm.warnings(centered(*tm.data()['pasture'][0]),box,[('road',spec,line+[ [0,0,0],[50,0,0] ],8.)],lambda *args:got.append(args[-1]),td,'/test')
    assert 'cattle' in got,got
    circle=[]
    for j in range(4):
        angles=np.linspace(j*np.pi/2,(j+1)*np.pi/2,9)
        curve=np.c_[20*np.cos(angles),20*np.sin(angles),np.zeros(9)]
        circle.append(('ring'+str(j),spec._replace(oneway=True,dir=1),curve+[128.,128.,0.],8.))
        circle.append(('osm:w42:'+str(j),spec,np.array([curve[0],curve[0]*8])+[128.,128.,0.],8.))
    class Layer(NS):
        def __len__(self):return len(self.ids)
    routes=Layer(ids=list('0123'),attrs={'routes_txt':['TM:national|M37|0|1']*4})
    for arms in (circle,circle[:-1]):
        assert any('_tm_ring_' in key for key in scene(f,{'road_routes':routes},td,roads=arms)[1])
    point=NS(ids=['terminal'],attrs={'basic_category':['airport_terminal'],'confidence':[.95]},
             xy_in=lambda f:np.array([[200.,100.,0.]]),part_off=[0],ring_off=[0],coord_off=[0])
    assert scene(f,{'places':point},td)[1]
    # An OSM house number matched to a localized Overture street.
    road=NS(attrs={'name':['Gorogly'],'name_ru':['Гёроглы'],'name_tk':['Görogly köçesi'],'class':['residential']},
            xy_in=lambda f:np.array([[0.,0.],[30.,0.]]),part_off=[0,1],ring_off=[0,1],
            coord_off=[0,2],parts=lambda j,xy:[[xy]])
    yy,xx,_=f.enu_to_geodetic(15.,15.,0.)
    with patch.object(tm,'nearby',return_value=[]),patch.object(ruplates.data,'keys',return_value=['key']),patch.object(ruplates.data,'path',return_value=Path(td)),patch.object(ruplates.data,'load',return_value=[(xx,yy,'Gorogly','14A')]):
        batch=ruplates.Batch(NS(cache_dir=td,cell=lambda *a,**kw:NS(layers={'roads':road})),f,box)
    assert batch.tm and batch.addresses==[('GÖROGLY KÖÇESI','14A')],batch.addresses
    spec=NS(min_h=0,height=8,deck=False,cls='house',holes=[],seed=.32,ring=np.array([[10,10],[20,10],[20,20],[10,20]]))
    mesh=(np.array([[10,10,0],[20,10,0],[20,10,8],[10,10,8]]),None,np.array([[0,1,2],[0,2,3]]))
    batch.visit((spec,0,0),mesh)
    assert batch.result()[4]==('bne_tm_addresses',)
    # Exercise the bundled address cells with no online address cache.
    lon,lat,street,num=tm.AddressCells.get('379:583')[0]
    with patch.object(ruplates.data,'keys',return_value=[]):
        real=ruplates.Batch(NS(cache_dir=td),centered(lat,lon),box)
    assert (street,num) in real.addresses
    glyphs='ÄÇŽŇÖŞÜÝ'
    assert len({bytes(ge.font(84).getmask(c)) for c in glyphs})==8
    assert tm.routes('E 003;AH78')==['E003','AH78']
    assert all(tm.route(s)==s for row in tm.data()['guides'] for s in row[5])
    assert {r[2] for g in tm.data('km')['cells'].values() for r in g}==set(range(1,597))
    for style in range(4):
        xyz,uv=ruplates.plaque(np.zeros(3),np.array([0.,-1.]),'Ä Ç Ž Ň Ö Ş Ü Ý','42A',style,tm=True)
        assert len(xyz)==len(uv) and uv.min()>=0 and uv.max()<=1
    airport=guides.panel(1,[p.airport],[],'500 м','road',td,'/test',p)
    fuel=guides.icon('fuel','100 m',td,'/test')
    if '--preview' in sys.argv:
        from PIL import ImageDraw,ImageFont
        im=Image.new('RGB',(1400,1090),'#083e36')
        d=ImageDraw.Draw(im)
        d.text((34,17),'TÜRKMENISTAN    /    Ýol belgileri',font=ImageFont.truetype('segoeuib.ttf',38),fill='white')
        def paste(face,x,y,w,h):
            pic=Image.open(Path(td)/(face[0]+'.dds')).convert('RGB')
            im.paste(pic.resize((w,h),Image.Resampling.LANCZOS),(x,y))
        paste(ring,32,94,546,546)
        paste(board,606,94,760,187)
        paste(latin,606,298,760,187)
        paste(airport,606,502,760,190)
        paste(tm.face(td,'/test',*site[2:]),32,661,382,191)
        paste(fuel,438,661,132,191)
        paste(tm.face(td,'/test',*tm.WARN['camel'],'camel'),606,708,370,185)
        paste(tm.face(td,'/test',*tm.WARN['cattle'],'cattle'),996,708,370,185)
        d.text((35,927),'KÖÇELER     /     Ä  Ç  Ž  Ň  Ö  Ş  Ü  Ý',font=ImageFont.truetype('segoeuib.ttf',23),fill='#ffdc81')
        # Reconstruct each plaque from the same face quads and texture UVs as the client.
        atlas=Image.open('textures/bne_tm_addresses.color.png')
        for j,(label,number) in enumerate([('GÖROGLY KÖÇESI','8'),('MAGTYMGULY ŞAÝOLY','54'),('GARAŞSYZLYK ŞAÝOLY','76')]):
            xyz,uv=ruplates.plaque(np.zeros(3),np.array([0.,-1.]),label,number,j,tm=True)
            for quad,tex in zip(xyz.reshape(-1,4,3),uv.reshape(-1,4,2)):
                pix=np.round((quad[:,[0,2]]*[1,-1]+[1.28,.28])*166).astype(int)
                uvbox=np.round((tex*[1,-1]+[0,1])*2048).astype(int)
                a,b=pix.min(0);w,h=np.ptp(pix,axis=0)
                if w*h:
                    patch_image=atlas.crop((*uvbox.min(0),*uvbox.max(0))).resize((w,h),Image.Resampling.LANCZOS)
                    im.paste(patch_image,(int(32+j*458+a),int(970+b)))
        im.save('docs/tm-signs.jpg',quality=95,subsampling=0)
    print('TM signage checks passed')
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as td:checks(td)
