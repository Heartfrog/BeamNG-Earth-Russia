"""Offline comparison of actual mesh UVs. This approximates the game lighting."""
from functools import lru_cache
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from check_windows import example,nw

@lru_cache(None)
def texture(name):
    file=Path('textures')/name
    if not file.exists():return np.full((1,1,3),113,np.uint8)
    return np.array(Image.open(file).convert('RGB'))


def render(mesh,step):
    P,U,T,M,N,C=mesh[:6]
    w,h=1600,950
    eye=np.array([60.,-26.,5.])
    direction=np.array([42.,31.,8.])-eye
    direction/=np.linalg.norm(direction)
    right=np.cross(direction,[0.,0.,1.])
    right/=np.linalg.norm(right)
    up=np.cross(right,direction)
    z=(P-eye)@direction
    q=(P-eye)@np.array([right,-up]).T*2090/z[:,None]+[w*.5,h*.51]
    sky=np.array([[[10.,16.,36.]],[[64.,80.,119.]]]) if step else np.array([[[76.,129.,180.]],[[218.,231.,240.]]])
    v=np.linspace(0,1,h)[:,None,None]
    rgb=np.repeat(sky[0]*(1-v)+sky[1]*v,w,axis=1)
    depth=np.full((h,w),np.inf)
    for k,t in enumerate(T):
        a,b,c=q[t]
        x0,y0=np.maximum(np.floor(q[t].min(0)).astype(int),0)
        x1,y1=np.minimum(np.ceil(q[t].max(0)).astype(int),[w,h])
        if x1<=x0 or y1<=y0:continue
        B,D=b-a,c-a
        det=B[0]*D[1]-B[1]*D[0]
        if abs(det)<1e-5:continue
        y,x=np.mgrid[y0:y1,x0:x1]
        dx,dy=x+.5-a[0],y+.5-a[1]
        f=(dx*D[1]-dy*D[0])/det
        g=(dy*B[0]-dx*B[1])/det
        hit=(f>=0)&(g>=0)&(f+g<=1)
        weights=np.stack((1-f[hit]-g[hit],f[hit],g[hit]),axis=1)/z[t]
        y,x=y[hit],x[hit]
        d=1/weights.sum(1)
        good=d<depth[y,x]
        if not good.any():continue
        y,x,d=y[good],x[good],d[good]
        weights=weights[good]*d[:,None]
        u,v=(weights@U[t]).T
        def sample(img):return img[((1-v)*len(img)).astype(int)%len(img),(u*img.shape[1]).astype(int)%img.shape[1]]
        name=N[M[k]]
        mat=name.removesuffix('_lit')
        base=sample(texture(mat+'.color.png'))*(weights@C[t,:3])/255
        normal=np.cross(P[t[1]]-P[t[0]],P[t[2]]-P[t[0]])
        normal=normal/max(.0001,np.linalg.norm(normal))
        shade=.63+.37*max(0.,normal@[-.25,-.92,.32])
        if step:
            light=base*shade*[.24,.31,.47]
            if name.endswith('_lit') and mat in nw.profiles():
                cfg=nw.profiles()[mat]
                glow=sample(texture(cfg['maps'][step-1]))
                light=np.sqrt(light**2+glow.astype(float)**2*cfg['nits']/75.)
        else:light=base*shade
        rgb[y,x]=light
        depth[y,x]=d
    # Occlude the underground skirt with an actual level ground plane.
    y,x=np.mgrid[0:h,0:w]
    rays=(x-w*.5)[:,:,None]/2090*right-(y-h*.51)[:,:,None]/2090*up+direction
    ground=-eye[2]/np.minimum(-1e-8,rays[:,:,2])
    mask=(ground<depth)&(ground<1e6)
    gy=eye[1]+ground*rays[:,:,1]
    gx=eye[0]+ground*rays[:,:,0]
    paving=1-.38*np.exp(-np.abs(gy-24.7)*.43)*((gx>24.)&(gx<60.))
    paving*=np.where(gy<20,.74,1.)
    paving*=np.where((gy%2.4<.025)|(gx%2.4<.025),.88,1.)
    rgb[mask]=paving[mask,None]*([31,37,51] if step else [158,157,151])
    haze=np.clip((ground-55)/170,0,1)
    rgb[mask]+=haze[mask,None]*([20,25,39] if step else [25,34,44])
    return Image.fromarray(np.clip(rgb,0,255).astype('uint8')).resize((800,475),Image.Resampling.LANCZOS)


if __name__=='__main__':
    mesh=nw.select(example(55.75,37.62))
    board=Image.new('RGB',(1612,1046),'#111927')
    draw=ImageDraw.Draw(board)
    for i,title in enumerate(('Daylight','Evening','After 23:15','After 03:00')):
        x,y=i%2*812,i//2*523
        draw.text((12+x,7+y),title,font=ImageFont.truetype('segoeui.ttf',23),fill='#f6f7f9')
        board.paste(render(mesh,i),(x,y+44))
    Path('docs').mkdir(exist_ok=True)
    board.save('docs/windows.jpg',quality=93)
