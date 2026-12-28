"""Model sheet using the same meshes as the tile worker."""
from check_dniester import b,sample,site,item,mesh,np,mdboulevard
from preview_kgborder import render
from PIL import Image,ImageDraw,ImageFont

def trolley():
    v=np.array([0.,6.])
    jobs=[]
    for x in [-13.,0.,13.]:
        p=np.array([x,-5.8])
        jobs.extend([(p,0.,p,7.64,.156,14),(p,.0,p,.76,.183,11),(p,.76,p,1.42,.18,1),
            (p,6.61,p+v,6.61,.048,11),(p,7.58,p+v*.5,6.61,.031,11)])
        for y in (-1.56,1.56):
            t=np.array([x,y])
            jobs.append((t,6.28,t,6.61,.04,5))
    for y in (-1.88,-1.24,1.24,1.88):jobs.append((np.array([-15.,y]),6.28,np.array([15.,y]),6.28,.028,11))
    return mdboulevard.mesh(b,jobs,np.zeros(2))
def sheet():
    W,H=530,357
    page=Image.new('RGB',(3*W,4*H+688),'#f1f1eb')
    d=ImageDraw.Draw(page)
    d.rectangle((0,0,page.width,103),'#273c3a')
    def label(x,y,title,pt,col='#223937'):d.text((x,y),title,fill=col,font=ImageFont.truetype('segoeuib.ttf',pt))
    label(34,16,'MOLDOVA    /    Tiraspol and Bender',46,'#fff8e4')
    label(1330,35,'SCENERY   108',24,'#f5c677')
    def photo(model,x,y,w,h,v):
        page.paste(render(model,2*w,2*h,v).resize((w,h),Image.Resampling.LANCZOS),(x,y))
    photo(b.build(site('citadel')),0,119,W*2,494,[.37,-1.,.89])
    label(38,616,'Bender Fortress    /    Inner citadel',29)
    photo(b.build(site('suvorov')),W*2,143,W,436,[.29,-1.,.23])
    label(2*W+25,616,'Suvorov monument',26)
    d.line((38,678,page.width-38,678),'#bdbfb8',2)
    cases=[
       ('soviets','House of Soviets'),('tkachenko','Tkachenko Palace of Culture'),('council','Supreme Council'),
       ('granite','Granite monument'),('memorial','Memorial of Glory'),('plinth','Bender statue'),
       (sample('apartments',9,43,15,1,True),'Apartments with shops'),
       (sample('shop',1,20,10),'Neighborhood shops'),
       (sample('government',3,37,14),'Municipal hall'),
       (sample('industrial',2,48,21),'Factory hall'),
       (mesh([item('post'),item('panel')._replace(c=np.array([3.75,0.]))]),'Internal checkpoint'),(trolley(),'Trolleybus overhead lines')]
    for i,(key,title) in enumerate(cases):
        x=i%3*W;y=i//3*H+690
        view=[.44,-1.,.33]
        if i==1:view=[.1,1.,.27]
        if i==7:view=[.21,-1.,.19]
        if i==11:view=[.83,-1.,.39]
        model=b.build(site(key)) if isinstance(key,str) else b.build(key) if isinstance(key,list) else key
        if i==4:
            # Close-up of the vehicle and plinth, with the full ramp retained in game.
            p,uv,t,m,n,c=model[:6]
            mask=(p[t,0]<106.6).all(axis=1)
            ids,idx=np.unique(t[mask],return_inverse=True)
            model=(p[ids],uv[ids],idx.reshape(-1,3),m[mask],n,c[ids])
        photo(model,x,y,W,H-59,view)
        label(x+24,y+H-52,title,22)
    page.save('docs/dniester.jpg',quality=95,subsampling=0)

if __name__=='__main__':sheet()
