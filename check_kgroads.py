"""Kyrgyz road signs and house numbers. Use --preview to render the game textures."""
from check_kzroads import centered,NS,box,ground,scene,ge,Path,Image,ruplates,signroads,line
from check_kzroads import np,tempfile,patch,guides,rugantry,uajunction,kmplates,highwaydetail,rusigns,sys,math
import kgguides as kg

def checks(td):
    p=guides.PROFILES['KG'];f=centered(42.874,74.61)
    assert kg.interior(f,box) and not kg.interior(centered(43.25,76.94),box)
    assert kg.routes('EM04; М-001; AH7; E 010')==['ЭМ-04','М-001','E010','AH7']
    assert kg.route('7','e-road')=='E007' and kg.route('7','AsianHighway')=='AH7'
    assert kg.route('4','KG:national')=='ЭМ-04' and kg.route('41','KG:regional')=='М-041'
    assert not any([kg.route('M41','RU:road'),kg.route('KAZ01'),kg.route('E49'),kg.route('ЭМ-24')])
    assert kg.street('ң ө ү')=='Ң Ө Ү' and kg.number('14а')=='14А' and not kg.number('13;14')
    assert guides.posted(dict(routes=['ЭМ-04;E 010'],names=['Uzgen']),p)==(['ӨЗГӨН'],['ЭМ-04','E010'])
    assert guides.destination('Манас аэропорту',p)==p.airport==guides.destination('Аэропорт',p)
    assert 'БИШКЕК' in guides.towns(None,42.87,74.61).names
    table=guides.ds.RouteTable()
    name='ӨЗГӨН'
    pl=guides.ds.Places(dict(places=[dict(lon=73.3,lat=40.77,name=name,cc='KG')]))
    row=[0,0,table.id('KG:national','ЭМ-04;E 010'),-1,-1,0,999000,-1,0]
    t,marks,dest=guides.ds._row_content(p.style,row,table,pl,1,[(100,1)],False)
    assert marks==[(0,'em','ЭМ-04'),(2,'e','E010')],marks
    y,x,dy,dx,ref,intl,n,km=next(r for r in kg.data()['guides'] if r[4]=='ЭМ-04' and r[6]==name and r[-1]==20)
    a=centered(y,x)
    assert kg.distance(y,x,[ref],n)=='20 км' and not kg.distance(y,x,['ЭМ-05'],n)
    measured=kg.measured(a,[128,128],[(t,marks,dest)])[0][2]
    assert measured==[(name,'','20 км')],measured
    big=[('m',signroads.Spec(14.,'motorway',True,1),line,14.)]
    gantry=rugantry.Gantries(f,box,ground,big,[])
    with patch.object(ge,'text',wraps=ge.text) as text:
        assert gantry.junction(np.array([0.,0.,1.,0.,128.,128.]),[(t,[(m,r) for _,m,r in marks],measured)],p.style,'freeway',td,'/test',{})
        ring=uajunction.face([(0,'ЭМ-04','ӨЗГӨН'),(-1,'М-109','КӨК-ЖАҢГАК'),(1,'AH7','ОШ')],td,'/test',p)
        latin=guides.panel(0,['БИШКЕК'],['ЭМ-04','AH7'],'','road',td,'/test',p)
        board=guides.panel(0,[name],[ref]+intl,'20 км','road',td,'/test',p)
        names={c.args[2] for c in text.call_args_list}
        assert {'ЭМ-04','E010','AH7',name,'УЗГЕН','КӨК-ЖАҢГАК','КОК-ДЖАНГАК','БИШКЕК','BISHKEK','20 км'}<=names,names
    v=np.array([dx*111195*math.cos(math.radians(y)),dy*111195]);v/=np.linalg.norm(v)
    segment=np.c_[[[128,128]-v*150,[128,128]+v*150],[0.,0.]]
    roads=[('m',big[0][1],segment,14.)]
    assert scene(a,{},td,roads=roads)[1] and not scene(a,{},td,roads=roads,enabled=False)[1]
    assert highwaydetail.profile(a,box)[0]=='KG'
    assert all(kg.route(r[4])==r[4] and r[-1]>0 for r in kg.data()['guides'])
    r=[('m',NS(cls='trunk',kind='paved',urban=False,dir=1,oneway=True,width=14.,link=False),line,14.)]
    for group in kg.data('km')['cells'].values():
        for y,x,num,_ in group:
            at=centered(y,x)
            assert list(kmplates.candidates(at,box,r,'KG'))[0][0]==num
            jobs=highwaydetail.plan(at,box,r,[],[],[],[],lambda p:p[:,0]*0)
            assert len(jobs)==1 and jobs[0][0]==num
            assert highwaydetail.append(None,jobs,box)
    terminal=kg.data()['terminals'][0]
    assert any('_kg_air_v2_near' in key for key in scene(centered(*terminal),{},td)[1])
    site=next(s for s in kg.data()['sites'] if s[2]=='БУРАНА МУНАРАСЫ')
    assert scene(centered(*site[:2]),{},td)[1]
    # Three-arm and four-arm road geometry with mapped exit references.
    spec=signroads.Spec(8.,'primary',False,0)
    circle=[]
    for j in range(4):
        angles=np.linspace(j*np.pi/2,(j+1)*np.pi/2,9)
        curve=np.c_[20*np.cos(angles),20*np.sin(angles),np.zeros(9)]
        circle.append(('ring'+str(j),spec._replace(oneway=True,dir=1),curve+[128.,128.,0.],8.))
        circle.append(('osm:w42:'+str(j),spec,np.array([curve[0],curve[0]*8])+[128.,128.,0.],8.))
    class Layer(NS):
        def __len__(self):return len(self.ids)
    routes=Layer(ids=list('0123'),attrs={'routes_txt':['KG:national|ЭМ-04|0|1']*4})
    for arms in (circle,circle[:-1]):
        assert scene(f,{'road_routes':routes},td,roads=arms)[1]
    point=NS(ids=['terminal'],attrs={'basic_category':['airport_terminal'],'confidence':[.95]},
             xy_in=lambda f:np.array([[200.,100.,0.]]),part_off=[0],ring_off=[0],coord_off=[0])
    assert scene(f,{'places':point},td)[1]
    # An OSM house number matched to a Russian alias on a Kyrgyz-labelled Overture street.
    road=NS(attrs={'name':['улица Фрунзе'],'name_ru':['улица Фрунзе'],'name_ky':['Фрунзе көчөсү'],'class':['residential']},
            xy_in=lambda f:np.array([[0.,0.],[30.,0.]]),part_off=[0,1],ring_off=[0,1],
            coord_off=[0,2],parts=lambda j,xy:[[xy]])
    yy,xx,_=f.enu_to_geodetic(15.,15.,0.)
    with patch.object(ruplates.data,'keys',return_value=['key']),patch.object(ruplates.data,'path',return_value=Path(td)),patch.object(ruplates.data,'load',return_value=[(xx,yy,'улица Фрунзе','14А')]):
        batch=ruplates.Batch(NS(cache_dir=td,cell=lambda *a,**kw:NS(layers={'roads':road})),f,box)
    assert batch.kg and batch.addresses==[('ФРУНЗЕ КӨЧӨСҮ','14А')],batch.addresses
    spec=NS(min_h=0,height=8,deck=False,cls='house',holes=[],seed=.32,ring=np.array([[10,10],[20,10],[20,20],[10,20]]))
    mesh=(np.array([[10,10,0],[20,10,0],[20,10,8],[10,10,8]]),None,np.array([[0,1,2],[0,2,3]]))
    batch.visit((spec,0,0),mesh)
    assert batch.result()[4]==('bne_kz_addresses',)
    assert len(rusigns.KG_FACES)==16 and rusigns.KG_FACES['info.crossing_right']=='5.16.2'
    for style in range(4):
        xyz,uv=ruplates.plaque(np.zeros(3),np.array([0.,-1.]),'ЖАҢЫ КӨЧӨСҮ','42А',style,kz=True)
        assert len(xyz)==len(uv) and uv.min()>=0 and uv.max()<=1
    airport=guides.panel(1,[p.airport],[],'500 м','road',td,'/test',p)
    fuel=guides.icon('fuel','100 м',td,'/test')
    if '--preview' in sys.argv:
        from PIL import ImageDraw,ImageFont
        im=Image.new('RGB',(1400,1212),'#152533')
        d=ImageDraw.Draw(im)
        d.text((34,17),'КЫРГЫЗСТАН    /    Жол белгилери',font=ImageFont.truetype('segoeuib.ttf',38),fill='white')
        def paste(face,x,y,w,h):
            pic=Image.open(Path(td)/(face[0]+'.dds')).convert('RGB')
            im.paste(pic.resize((w,h),Image.Resampling.LANCZOS),(x,y))
        paste(ring,32,94,546,546)
        paste(board,606,94,760,187)
        paste(latin,606,298,760,187)
        paste(airport,606,502,760,190)
        paste(kg.face(td,'/test',*site[2:]),32,661,382,191)
        paste(fuel,438,661,132,191)
        paste(kg.face(td,'/test','КУРТКА ЧЕБИ','КРЕПОСТЬ КУРТКА'),606,708,370,185)
        paste(kg.face(td,'/test','ГҮМБЕЗ МАНАС','КУМБОЗ МАНАСА'),996,708,370,185)
        atlas=Image.open('textures/bne_kz_traffic.color.png')
        for i in range(16):
            a,b=i%4*512,i//4*512
            pic=atlas.crop((a,b,a+512,b+512)).resize((78,78),Image.Resampling.LANCZOS)
            im.paste(pic,(32+i*84,927))
        # Reconstruct each plaque from the same face quads and texture UVs as the client.
        atlas=Image.open('textures/bne_kz_addresses.color.png')
        for j,(label,number) in enumerate([('ФРУНЗЕ КӨЧӨСҮ','14А'),('ЧҮЙ ПРОСПЕКТИСИ','72'),('ЖАҢЫ КӨЧӨСҮ','8/1')]):
            xyz,uv=ruplates.plaque(np.zeros(3),np.array([0.,-1.]),label,number,j,kz=True)
            for quad,tex in zip(xyz.reshape(-1,4,3),uv.reshape(-1,4,2)):
                pix=np.round((quad[:,[0,2]]*[1,-1]+[1.28,.28])*166).astype(int)
                uvbox=np.round((tex*[1,-1]+[0,1])*2048).astype(int)
                a,b=pix.min(0);w,h=np.ptp(pix,axis=0)
                if w*h:
                    patch_image=atlas.crop((*uvbox.min(0),*uvbox.max(0))).resize((w,h),Image.Resampling.LANCZOS)
                    im.paste(patch_image,(int(32+j*458+a),int(1060+b)))
        im.save('docs/kyrgyzstan-signs.png')
    print('KG signage checks passed')
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as td:checks(td)
