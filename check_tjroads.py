"""Tajik road signs and house numbers. Use --preview to render the game textures."""
from check_kzroads import centered,NS,box,ground,scene,ge,Path,Image,ruplates,signroads,line
from check_kzroads import np,tempfile,patch,guides,rugantry,uajunction,kmplates,highwaydetail,rusigns,sys,math
import tjguides as tj

def checks(td):
    p=guides.PROFILES['TJ'];f=centered(38.573,68.779)
    assert tj.interior(f,box) and not tj.interior(centered(43.25,76.94),box)
    assert tj.routes('RB1; РҶ041; E 123; AH7')==['РБ01','РҶ041','E123','AH7']
    assert tj.route('6','e-road')=='E006' and tj.route('7','AsianHighway')=='AH7'
    assert tj.route('1','TJ:international')=='РБ01' and tj.route('41','TJ:republican')=='РҶ041'
    assert not any([tj.route('M41','RU:road'),tj.route('KAZ01'),tj.route('E49'),tj.route('РБ24')])
    assert tj.street('ғ ӣ қ ӯ ҳ ҷ')=='Ғ Ӣ Қ Ӯ Ҳ Ҷ' and tj.number('14а')=='14А' and not tj.number('13;14')
    assert guides.posted(dict(routes=['РБ01;E 123'],names=['Khujand']),p)==(['ХУҶАНД'],['РБ01','E123'])
    assert guides.destination('Фурудгоҳи Душанбе',p)==p.airport==guides.destination('Аэропорт',p)
    assert 'ДУШАНБЕ' in guides.towns(None,38.573,68.779).names
    table=guides.ds.RouteTable()
    name='ХУҶАНД'
    pl=guides.ds.Places(dict(places=[dict(lon=69.62,lat=40.28,name=name,cc='TJ')]))
    row=[0,0,table.id('TJ:international','РБ01;E 123'),-1,-1,0,999000,-1,0]
    t,marks,dest=guides.ds._row_content(p.style,row,table,pl,1,[(100,1)],False)
    assert marks==[(0,'rb','РБ01'),(2,'e','E123')],marks
    y,x,dy,dx,ref,intl,n,km=next(r for r in tj.data()['guides'] if r[4]=='РБ01' and r[6]==name and r[-1]==10 and len(r[5])==2)
    a=centered(y,x)
    assert tj.distance(y,x,[ref],n)=='10 км' and not tj.distance(y,x,['РБ02'],n)
    measured=tj.measured(a,[128,128],[(t,marks,dest)])[0][2]
    assert measured==[(name,'','10 км')],measured
    big=[('m',signroads.Spec(14.,'motorway',True,1),line,14.)]
    gantry=rugantry.Gantries(f,box,ground,big,[])
    with patch.object(ge,'text',wraps=ge.text) as text:
        assert gantry.junction(np.array([0.,0.,1.,0.,128.,128.]),[(t,[(m,r) for _,m,r in marks],measured)],p.style,'freeway',td,'/test',{})
        ring=uajunction.face([(0,'РБ01','ХУҶАНД'),(-1,'РБ13','ПАНҶАКЕНТ'),(1,'РҶ041','ХОРУҒ')],td,'/test',p)
        latin=guides.panel(0,['ДУШАНБЕ'],['РБ01','AH7'],'','road',td,'/test',p)
        board=guides.panel(0,[name],[ref]+intl,'10 км','road',td,'/test',p)
        names={c.args[2] for c in text.call_args_list}
        assert {'РБ01','E123','AH7',name,'ХУДЖАНД','ПАНҶАКЕНТ','ПЕНДЖИКЕНТ','ДУШАНБЕ','DUSHANBE','10 км'}<=names,names
    v=np.array([dx*111195*math.cos(math.radians(y)),dy*111195]);v/=np.linalg.norm(v)
    segment=np.c_[[[128,128]-v*150,[128,128]+v*150],[0.,0.]]
    roads=[('m',big[0][1],segment,14.)]
    assert scene(a,{},td,roads=roads)[1] and not scene(a,{},td,roads=roads,enabled=False)[1]
    assert highwaydetail.profile(a,box)[0]=='TJ'
    assert all(tj.route(r[4])==r[4] and r[-1]>0 for r in tj.data()['guides'])
    r=[('m',NS(cls='trunk',kind='paved',urban=False,dir=1,oneway=True,width=14.,link=False),line,14.)]
    for group in tj.data('km')['cells'].values():
        for y,x,num,_ in group:
            at=centered(y,x)
            assert list(kmplates.candidates(at,box,r,'TJ'))[0][0]==num
            jobs=highwaydetail.plan(at,box,r,[],[],[],[],lambda p:p[:,0]*0)
            assert len(jobs)==1 and jobs[0][0]==num
            assert highwaydetail.append(None,jobs,box)
    terminal=next(t for t in tj.data()['terminals'] if abs(t[0]-38.5486)<.001)
    assert any('_tj_air_v2_near' in key for key in scene(centered(*terminal),{},td)[1])
    site=next(s for s in tj.data()['sites'] if s[3]=='ГИССАРСКАЯ КРЕПОСТЬ')
    assert scene(centered(*site[:2]),{},td)[1]
    # Three-arm and four-arm road geometry with mapped exit references.
    spec=signroads.Spec(8.,'primary',False,0)
    import tjhighways as th
    y,x=th.data()['galleries'][0][0]
    f0=centered(y,x)
    got=[]
    def collect(*args):got.append(args[-1])
    path=th.galleries(f0,box)[0]
    heading=path[1]-path[0];heading/=np.linalg.norm(heading)
    approach=np.c_[[path[0]-heading*125,path[0]],[0.,0.]]
    tj.warnings(f0,box,ground,[('m',spec,approach,8.)],collect,td,'/test')
    assert 'avalanche' in got,got
    def steep(la,lo):return np.array([1700.,1720.,1690.])
    for i in range(10):tj.warnings(f,box,steep,[(str(i),spec,line,8.)],collect,td,'/test')
    assert 'rockfall' in got,got
    circle=[]
    for j in range(4):
        angles=np.linspace(j*np.pi/2,(j+1)*np.pi/2,9)
        curve=np.c_[20*np.cos(angles),20*np.sin(angles),np.zeros(9)]
        circle.append(('ring'+str(j),spec._replace(oneway=True,dir=1),curve+[128.,128.,0.],8.))
        circle.append(('osm:w42:'+str(j),spec,np.array([curve[0],curve[0]*8])+[128.,128.,0.],8.))
    class Layer(NS):
        def __len__(self):return len(self.ids)
    routes=Layer(ids=list('0123'),attrs={'routes_txt':['TJ:international|РБ01|0|1']*4})
    for arms in (circle,circle[:-1]):
        assert scene(f,{'road_routes':routes},td,roads=arms)[1]
    point=NS(ids=['terminal'],attrs={'basic_category':['airport_terminal'],'confidence':[.95]},
             xy_in=lambda f:np.array([[200.,100.,0.]]),part_off=[0],ring_off=[0],coord_off=[0])
    assert scene(f,{'places':point},td)[1]
    # An OSM house number matched to a Russian alias on a Tajik-labelled Overture street.
    road=NS(attrs={'name':['проспект Рудаки'],'name_ru':['проспект Рудаки'],'name_tg':['хиёбони Рӯдакӣ'],'class':['residential']},
            xy_in=lambda f:np.array([[0.,0.],[30.,0.]]),part_off=[0,1],ring_off=[0,1],
            coord_off=[0,2],parts=lambda j,xy:[[xy]])
    yy,xx,_=f.enu_to_geodetic(15.,15.,0.)
    with patch.object(tj,'nearby',return_value=[]),patch.object(ruplates.data,'keys',return_value=['key']),patch.object(ruplates.data,'path',return_value=Path(td)),patch.object(ruplates.data,'load',return_value=[(xx,yy,'проспект Рудаки','14А')]):
        batch=ruplates.Batch(NS(cache_dir=td,cell=lambda *a,**kw:NS(layers={'roads':road})),f,box)
    assert batch.tj and batch.addresses==[('ХИЁБОНИ РӮДАКӢ','14А')],batch.addresses
    spec=NS(min_h=0,height=8,deck=False,cls='house',holes=[],seed=.32,ring=np.array([[10,10],[20,10],[20,20],[10,20]]))
    mesh=(np.array([[10,10,0],[20,10,0],[20,10,8],[10,10,8]]),None,np.array([[0,1,2],[0,2,3]]))
    batch.visit((spec,0,0),mesh)
    assert batch.result()[4]==('bne_tj_addresses',)
    # Exercise the bundled address cells with no online address cache.
    lon,lat,street,num=next(r for rows in tj.data('addresses')['cells'].values() for r in rows
                            if r[2]=='ХИЁБОНИ РӮДАКӢ' and r[3]=='33' and abs(r[1]-38.55)<.01)
    with patch.object(ruplates.data,'keys',return_value=[]):
        real=ruplates.Batch(NS(cache_dir=td),centered(lat,lon),box)
    assert (street,num) in real.addresses
    assert len(rusigns.KG_FACES)==16 and rusigns.KG_FACES['info.crossing_right']=='5.16.2'
    for style in range(4):
        xyz,uv=ruplates.plaque(np.zeros(3),np.array([0.,-1.]),'КӮЧАИ ҒАЛАБА','42А',style,tj=True)
        assert len(xyz)==len(uv) and uv.min()>=0 and uv.max()<=1
    airport=guides.panel(1,[p.airport],[],'500 м','road',td,'/test',p)
    fuel=guides.icon('fuel','100 м',td,'/test')
    if '--preview' in sys.argv:
        from PIL import ImageDraw,ImageFont
        im=Image.new('RGB',(1400,1212),'#152533')
        d=ImageDraw.Draw(im)
        d.text((34,17),'ТОҶИКИСТОН    /    Аломатҳои роҳ',font=ImageFont.truetype('segoeuib.ttf',38),fill='white')
        def paste(face,x,y,w,h):
            pic=Image.open(Path(td)/(face[0]+'.dds')).convert('RGB')
            im.paste(pic.resize((w,h),Image.Resampling.LANCZOS),(x,y))
        paste(ring,32,94,546,546)
        paste(board,606,94,760,187)
        paste(latin,606,298,760,187)
        paste(airport,606,502,760,190)
        paste(tj.face(td,'/test',*site[2:]),32,661,382,191)
        paste(fuel,438,661,132,191)
        paste(tj.warning(td,'/test','avalanche'),606,708,370,185)
        paste(tj.warning(td,'/test','rockfall'),996,708,370,185)
        atlas=Image.open('textures/bne_kz_traffic.color.png')
        for i in range(16):
            a,b=i%4*512,i//4*512
            pic=atlas.crop((a,b,a+512,b+512)).resize((78,78),Image.Resampling.LANCZOS)
            im.paste(pic,(32+i*84,927))
        # Reconstruct each plaque from the same face quads and texture UVs as the client.
        atlas=Image.open('textures/bne_tj_addresses.color.png')
        for j,(label,number) in enumerate([('ХИЁБОНИ РӮДАКӢ','14А'),('КӮЧАИ ҶОМӢ','72'),('КӮЧАИ ҒАЛАБА','8/1')]):
            xyz,uv=ruplates.plaque(np.zeros(3),np.array([0.,-1.]),label,number,j,tj=True)
            for quad,tex in zip(xyz.reshape(-1,4,3),uv.reshape(-1,4,2)):
                pix=np.round((quad[:,[0,2]]*[1,-1]+[1.28,.28])*166).astype(int)
                uvbox=np.round((tex*[1,-1]+[0,1])*2048).astype(int)
                a,b=pix.min(0);w,h=np.ptp(pix,axis=0)
                if w*h:
                    patch_image=atlas.crop((*uvbox.min(0),*uvbox.max(0))).resize((w,h),Image.Resampling.LANCZOS)
                    im.paste(patch_image,(int(32+j*458+a),int(1060+b)))
        im.save('docs/tajikistan-signs.png')
    print('TJ signage checks passed')
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as td:checks(td)
