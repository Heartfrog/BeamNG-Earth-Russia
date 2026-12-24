"""Offline Azerbaijani sign fixtures. Run with --preview for the actual render sheets."""
from check_gesigns import (geodesy,np,tempfile,patch,guides,rugantry,signroads,line,
                            box,ground,scene,ge,Path,Image,ruplates,pav)
import azguides as az,uajunction,kmplates,highwaydetail,rusigns,sys
from types import SimpleNamespace as NS

def centered(y,x):return geodesy.EnuFrame(y-128/111100,x-128/85500)
def checks(td):
    p=guides.PROFILES['AZ'];f=centered(40.38,49.84)
    assert az.interior(f,box) and not az.interior(centered(40.18,44.51),box)
    assert az.routes('M-2;R 66; E 002|E 119')==['M2','R66','E002','E119']
    assert az.route('3','AZ:regional')=='R3' and az.route('60','e-road')=='E60'
    assert not any([az.route('M2','RU:road'),az.route('M99'),az.route('E49'),az.route('R67')])
    assert az.street('əğiöşüç ı')=='ƏĞİÖŞÜÇ I' and az.number('14ə')=='14Ə' and not az.number('1;2')
    assert guides.posted(dict(routes=['M2;E60'],names=['Ganja']),p)==(['Gəncə'],['M2','E60'])
    table=guides.ds.RouteTable()
    pl=guides.ds.Places(dict(places=[dict(lon=46.36,lat=40.68,name='Gəncə',cc='AZ')]))
    row=[0,0,table.id('AZ:national','M2;E60'),-1,-1,0,10000,-1,0]
    t,marks,dest=guides.ds._row_content(p.style,row,table,pl,1,[(100,1)],False)
    assert marks==[(0,'az_m','M2'),(2,'e','E60')]
    big=[('m',signroads.Spec(14.,'motorway',True,1),line,14.)]
    gantry=rugantry.Gantries(f,box,ground,big,[])
    with patch.object(ge,'text',wraps=ge.text) as text:
        assert gantry.junction(np.array([0.,0.,1.,0.,128.,128.]),[(t,[(m,r) for _,m,r in marks],dest)],p.style,'freeway',td,'/test',{})
        ring=uajunction.face([(0,'M4','Şamaxı'),(-1,'R8','Şəki'),(1,'M2','Bakı')],td,'/test',p)
        names={c.args[2] for c in text.call_args_list}
        assert {'M2','E60','Gəncə','Ganja','Şəki','Sheki','Bakı','Baku'}<=names,names
    for y,x,n,en in az.SITES:
        assert az.azerbaijan.zone(y,x)
        az.face(td,'/test',n,en)
    site=centered(*az.SITES[0][:2])
    assert scene(site,{},td)[1] and not scene(site,{},td,enabled=False)[1]
    y,x,dy,dx,ref,intl,name,km=az.DATA['guides'][0]
    v=np.array([dx*85500,dy*111100]);v/=np.linalg.norm(v)
    segment=np.c_[[[128,128]-v*150,[128,128]+v*150],[0.,0.]]
    roads=[('m',big[0][1],segment,14.)]
    a=centered(y,x)
    assert scene(a,{},td,roads=roads)[1]
    y2,x2,_,_,r,_,n,_=az.DATA['guides'][2]
    # M4 source trace is on the westbound half. The destination is east.
    _,_,dy2,dx2,*_=az.DATA['guides'][2]
    v2=np.array([dx2*85000,dy2*111195]);v2/=np.linalg.norm(v2)
    seg=np.c_[[[128,128]-v2*150,[128,128]+v2*150],[0.,0.]]
    divided=[('west',big[0][1],seg[::-1],14.),('east',big[0][1],seg+[0,-12.3,0],14.)]
    boards=[]
    az.add(centered(y2,x2),box,ground,divided,lambda *args:boards.append(args),td,'/test')
    assert len(boards)==1 and boards[0][1]@v2>.99 and boards[0][0][1]<120
    assert az.distance(y2,x2,[r],n)=='40 km' and not az.distance(y2,x2,['M1'],n)
    assert az.measured(centered(y2,x2),[128,128],[(0,[(0,'az_m',r)],[(n,'','999')])])[0][2][0][2]=='40 km'
    assert highwaydetail.profile(a,box)[0]=='AZ' and list(kmplates.nearby(a,box))
    roads=[('m',NS(cls='motorway',kind='paved',urban=False,dir=1,oneway=True,width=14.,link=False),segment,14.)]
    assert list(kmplates.candidates(a,box,roads,'AZ'))
    batch=ruplates.Batch(NS(cache_dir=td,cell=lambda *a,**kw:NS(layers={})),f,box)
    assert batch.az
    batch.points=np.array([[15.,15.]])
    batch.addresses=[('NİZAMİ KÜÇƏSİ','14Ə')]
    batch.a=np.array([[0.,0.]]);batch.b=np.array([[30.,0.]]);batch.names=np.array(['NİZAMİ KÜÇƏSİ'])
    spec=NS(min_h=0,height=8,deck=False,cls='house',holes=[],seed=.32,ring=np.array([[10,10],[20,10],[20,20],[10,20]]))
    mesh=(np.array([[10,10,0],[20,10,0],[20,10,8],[10,10,8]]),None,np.array([[0,1,2],[0,2,3]]))
    batch.visit((spec,0,0),mesh)
    assert batch.result()[4]==('bne_az_addresses',)
    assert len(rusigns.AZ_FACES)==16
    for style in range(4):
        xyz,uv=ruplates.plaque(np.zeros(3),np.array([0.,-1.]),'ƏĞİÖŞÜÇ KÜÇƏSİ','42A',style,az=True)
        assert len(xyz)==len(uv) and uv.min()>=0 and uv.max()<=1
    airport=guides.panel(1,[p.airport],[],'500 м','road',td,'/test',p)
    fuel=guides.icon('fuel','100 m',td,'/test')
    if '--preview' in sys.argv:
        from PIL import ImageDraw,ImageFont
        im=Image.new('RGB',(1340,850),'#16202b')
        d=ImageDraw.Draw(im)
        d.text((36,15),'AZƏRBAYCAN    /    Yol nişanları',font=ImageFont.truetype('segoeuib.ttf',37),fill='white')
        def paste(face,x,y,w,h):
            pic=Image.open(Path(td)/(face[0]+'.dds')).convert('RGB')
            im.paste(pic.resize((w,h),Image.Resampling.LANCZOS),(x,y))
        paste(ring,32,90,500,500)
        paste(guides.panel(0,['Gəncə'],['M2','E60'],'10 km','freeway',td,'/test',p),558,90,748,184)
        paste(airport,558,292,748,187)
        for i,j in enumerate([0,5]):paste(az.face(td,'/test',*az.SITES[j][2:]),558+380*i,500,365,182)
        paste(fuel,32,612,144,206)
        atlas=Image.open('textures/bne_az_traffic.color.png')
        for i,j in enumerate([0,1,2,6,7,8,9,10,11,12,14,15]):
            a,b=j%4*512,j//4*512
            pic=atlas.crop((a,b,a+512,b+512)).resize((94,94),Image.Resampling.LANCZOS)
            if i<6:xy=(200+i%3*110,612+i//3*111)
            else:xy=(564+(i-6)*126,714)
            im.paste(pic,xy,pic)
        im.save('docs/azerbaijan-signs.png')
    print('AZ signage checks passed')
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as td:checks(td)
