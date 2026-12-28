"""Moldovan route data, runtime panels, regional language, geometry and address checks."""
from check_kzroads import centered,NS,box,ground,scene,ge,Path,Image,ruplates,signroads,line
from check_kzroads import np,tempfile,patch,guides,rugantry,uajunction,kmplates,highwaydetail,rusigns,sys,math
import mdguides as md
p=guides.PROFILES['MD']
f=centered(47.0246,28.8323)
e=centered(46.8374,29.61)
east=md.profile(p,46.8374,29.61)

def shield_checks(td):
    from PIL import ImageDraw
    # The M shield dips at the top, widens below the waist, and ends in a point.
    def filled(series):
        mask,field=md._masks(series,200,160)
        assert np.all(np.asarray(field,dtype=int)<=np.asarray(mask,dtype=int)+22)
        return np.asarray(mask)>127
    M,R,E=map(filled,'MRE')
    assert M[6,40] and not M[6,100] and not M[61,6] and M[100,6] and M[-3,100]
    assert R[1].all() and R[112,1] and not R[155,60] and R[155,100]
    assert E[80].all() and E[-4,100] and not E[-1,0]
    assert not md.route('M14') and md.route('M5')=='M5'
    for code in ('M14','M5','M3.1','R13','R20','R34.1','E583'):
        canvas=Image.new('RGB',(256,200),'black')
        md.plate(ImageDraw.Draw(canvas),128,100,96,82,code,p.style)
        pix=np.asarray(canvas)
        rows,cols=np.nonzero(pix.max(2)>120)
        assert abs((cols.max()+cols.min())/2-128)<2
        aspect=(cols.max()-cols.min()+1)/(rows.max()-rows.min()+1)
        assert abs(aspect-{'M':1.215,'R':1.39,'E':1.94}[code[0]])<.04
        assert (pix[78:119,67:189].min(2)>215).sum()>320
    def board(refs):
        key=guides.panel(0,['EDINEȚ'],refs,'10 km','road',td,'/test',p)[0]
        with Image.open(Path(td)/(key+'.dds')) as im:return np.array(im.convert('RGB')).astype(int)
    for refs in (['M5','E583'],['M1','E58','E581']):
        r,g,b=board(refs).transpose(2,0,1)
        green=(g>95)&(g>r+60)&(g>b+60)
        red=(r>145)&(r>g+75)&(r>b+75)
        assert green.sum()>4200 and red.sum()>7600
        assert np.where(green)[1].max()<np.where(red)[1].min()
        if len(refs)==3:assert green[:120].any() and green[140:].any() and not green[127:129].any()
    ring=uajunction.face([(-1,'R13','BĂLȚI'),(0,'M5','EDINEȚ'),(1,'R20','ORHEI')],td,'/test',p)
    with Image.open(Path(td)/(ring[0]+'.dds')) as im:
        pixels=np.array(im.convert('RGB'))
        assert (pixels[235:245,475:550,0]<100).all()
        assert (pixels[505:518,150:280,0]<100).all()

def checks(td):
    assert md.interior(f,box) and md.interior(e,box) and not md.interior(centered(47.16,27.58),box)
    assert md.routes('М-1; R 34.1;G91; L619.1; E 581')==['M1','R34.1','G91','L619.1','E581']
    assert not any((md.route('M1','UA:regional'),md.route('M37'),md.route('E49'),md.route('A1')))
    assert md.route('58','e-road')=='E58' and md.route('5','md:regional')=='G5'
    assert md.town('Chisinau')==md.town('Кишинёв')=='CHIȘINĂU'
    assert md.upper('ă â î ş ţ')=='Ă Â Î Ș Ț'
    assert len({bytes(ge.font(84).getmask(c)) for c in 'ĂÂÎȘȚ'})==5
    assert guides.posted(dict(routes=['M1; E581'],names=['Chişinău']),p)==(['CHIȘINĂU'],['M1','E581'])
    assert 'CHIȘINĂU' in guides.towns(None,47.02,28.83).names
    assert md.profile(p,46.83,29.48)==east and md.profile(p,47.024,28.83)==p
    assert guides.destination('Аэропорт',east)=='АЭРОПОРТ'
    assert all(md.route(r[4]) and r[-1]>0 and r[6] in md.names()[0] for r in md.data()['guides'])
    name='CHIȘINĂU'
    y,x,dy,dx,ref,intl,n,km=next(r for r in md.data()['guides'] if r[4]=='M1' and r[6]==name and r[-1]==10)
    table=guides.ds.RouteTable()
    pl=guides.ds.Places(dict(places=[dict(lon=28.83,lat=47.02,name=name,cc='MD')]))
    row=[0,0,table.id('md:national','M1;E 581'),-1,-1,0,999000,-1,0]
    t,marks,dest=guides.ds._row_content(p.style,row,table,pl,1,[(100,1)],False)
    assert marks==[(0,'md_m','M1'),(4,'e','E581')],marks
    a=centered(y,x)
    measured=md.measured(a,[128,128],[(t,marks,dest)])[0][2]
    assert measured==[(name,'','10 km')] and not md.distance(y,x,['R34'],name)
    big=[('m',signroads.Spec(12.,'trunk',True,1),line,12.)]
    gantry=rugantry.Gantries(f,box,ground,big,[])
    with patch.object(ge,'text',wraps=ge.text) as text:
        assert gantry.junction(np.array([0.,0.,1.,0.,128.,128.]),[(t,[(m,r) for _,m,r in marks],measured)],p.style,'road',td,'/test',{})
        guides.panel(0,['TIRASPOL'],['M4'],'10 km','road',td,'/test',east)
        uajunction.face([(0,'R2','BENDER'),(-1,'M4','TIRASPOL')],td,'/test',east)
        names={c.args[2] for c in text.call_args_list}
        assert {'M1','E581','10 km','CHIȘINĂU','ТИРАСПОЛЬ','БЕНДЕРЫ','10 км'}<=names,names
    assert highwaydetail.profile(a,box)[0]=='MD'
    r=[('m',NS(cls='primary',kind='paved',urban=False,dir=0,oneway=False,width=7.,link=False),line,7.)]
    y,x,k,_=next(v for group in md.data('km')['cells'].values() for v in group if v[2]==45 and md.interior(centered(*v[:2]),box))
    at=centered(y,x)
    assert any(c[0]==k for c in kmplates.candidates(at,box,r,'MD'))
    jobs=highwaydetail.plan(at,box,r,[],[],[],[],lambda p:p[:,0]*0)
    assert any(j[0]==k for j in jobs) and highwaydetail.append(None,jobs,box)
    assert all(isinstance(j[0],int) for j in jobs)
    terminal=md.data()['terminals'][0]
    assert any('_md_air_' in key for key in scene(centered(*terminal),{},td)[1])
    site=next(s for s in md.data()['sites'] if s[2]=='CASTELUL MIMI' and s[4])
    assert any('_md_wine_' in key for key in scene(centered(*site[:2]),{},td)[1])
    assert not any('_md_wine_' in key for key in scene(centered(*site[:2]),{},td,enabled=False)[1])
    # Three and four approaches, including a secondary road.
    spec=signroads.Spec(8.,'secondary',False,0)
    circle=[]
    for j in range(4):
        angles=np.linspace(j*np.pi/2,(j+1)*np.pi/2,9)
        curve=np.c_[20*np.cos(angles),20*np.sin(angles),np.zeros(9)]
        circle.append(('ring'+str(j),spec._replace(oneway=True,dir=1),curve+[128.,128.,0.],8.))
        circle.append(('osm:w42:'+str(j),spec,np.array([curve[0],curve[0]*8])+[128.,128.,0.],8.))
    class Layer(NS):
        def __len__(self):return len(self.ids)
    routes=Layer(ids=list('0123'),attrs={'routes_txt':['md:national|R2|0|1']*4})
    for arms in (circle,circle[:-1]):
        assert any('_md_ring_' in key for key in scene(f,{'road_routes':routes},td,roads=arms)[1])
    for frame,word,num,atlas in [(f,'Ștefan cel Mare','14A','bne_md_addresses'),(e,'улица Мира','17Б','bne_md_east_addresses')]:
        road=NS(attrs={'name':[word.removeprefix('улица ')],'class':['residential']},xy_in=lambda f:np.array([[0.,0.],[30.,0.]]),
                part_off=[0,1],ring_off=[0,1],coord_off=[0,2],parts=lambda j,xy:[[xy]])
        yy,xx,_=frame.enu_to_geodetic(15.,15.,0.)
        assert list(md.addresses(frame,box))
        with patch.object(md,'addresses',return_value=[(xx,yy,word,num)]),patch.object(ruplates.data,'keys',return_value=[NS(x=1,y=2)]):
            batch=ruplates.Batch(NS(cache_dir=td,cell=lambda *a,**kw:NS(layers={'roads':road})),frame,box)
        assert batch.md and batch.addresses==[(md.street(word,frame is e),num)],batch.addresses
        spec=NS(min_h=0,height=8,deck=False,cls='house',holes=[],seed=.32,ring=np.array([[10,10],[20,10],[20,20],[10,20]]))
        mesh=(np.array([[10,10,0],[20,10,0],[20,10,8],[10,10,8]]),None,np.array([[0,1,2],[0,2,3]]))
        batch.visit((spec,0,0),mesh)
        assert batch.result()[4]==(atlas,)
        for style in range(4):
            xyz,uv=ruplates.plaque(np.zeros(3),np.array([0.,-1.]),batch.addresses[0][0],num,style,mdchars=batch.mdchars)
            assert len(xyz)==len(uv) and uv.min()>=0 and uv.max()<=1
    import json
    mats=json.loads(Path('server/ps_assets/materials.json').read_bytes())
    for k in ['bne_md_traffic','bne_md_addresses','bne_md_east_addresses']:
        assert mats[k]['Stages'][0]['baseColorMap'].endswith(k+'.color.png')
        assert Image.open('textures/'+k+'.color.png').size==(2048,2048)
    assert len(rusigns.MD_FACES)==16 and list(rusigns.MD_FACES)==rusigns.MD_SYSTEM['only']
    shield_checks(td)
    print('MD signage tests passed')

if __name__=='__main__':
    with tempfile.TemporaryDirectory() as td:checks(td)
