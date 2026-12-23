"""Offline regeneration of Russia street materials with numpy and Pillow."""
from pathlib import Path
import json, uuid
import numpy as np
from PIL import Image, ImageDraw

root=Path(__file__).resolve().parent
manifest=root/'server/ps_assets/materials.json'
materials=json.loads(manifest.read_bytes())
rng=np.random.default_rng(753)
N=512
y,x=np.indices((N,N))
def noise(n):
    # Interpolate a periodic lattice.
    a=rng.normal(size=(n,n))
    s=x*n/N
    t=y*n/N
    i,j=s.astype(int),t.astype(int)
    u,v=s-i,t-j
    return ((1-u)*a[j,i]+u*a[j,(i+1)%n])*(1-v)+((1-u)*a[(j+1)%n,i]+u*a[(j+1)%n,(i+1)%n])*v

def mix(a,b,t):
    return a+np.clip(t,0,1)[...,None]*(np.array(b)-a)

def save(kind,colors):
    name='bne_ru_'+kind
    path=name+'.color.png'
    Image.fromarray(np.clip(colors,0,255).astype('uint8')).save(root/'textures'/path)
    steel=kind=='steel'
    materials[name]=dict(name=name,mapTo=name,version=1.5,
        persistentId=str(uuid.uuid5(uuid.NAMESPACE_URL,'beamng-earth-russia/'+name)),
        Stages=[dict(baseColorMap='/levels/beamng_earth/art/shapes/beamngEarth/'+path,
                     baseColorFactor=[1,1,1,1],roughnessFactor=.52 if steel else .94,
                     metallicFactor=.36 if steel else 0)],**{'class':'Material'})

grain=noise(N)
save('steel',mix([144,154,159],[118,76,47],noise(32)+noise(110)*.6+grain*.3-1.92)
     +(grain*10+noise(12)*7)[...,None])
for kind,bias in [('meadow',-.32),('parched',.47)]:
    dry=noise(5)*.44+noise(22)*.32+grain*.17+bias
    turf=mix([87,112,51],[176,151,86],dry+.35)
    turf=mix(turf,[123,102,75],dry*2-1.1)
    blades=np.roll(grain,1,axis=0)+np.roll(grain,(-1,1),axis=(0,1))
    save(kind,turf+(grain*19+blades*9+noise(64)*12)[...,None])
pebbles=noise(150)*22+noise(245)*17
save('grit',mix([146,135,116],[102,97,90],noise(6)*.5+.4)
     +(grain*14+pebbles+np.roll(pebbles,1,axis=0)*-.42)[...,None])
slabs=np.array([155,151,142])+(grain*9+noise(9)*8+noise(42)*4+rng.normal(0,6,(4,4))[y//128,x//128])[...,None]
edge=np.minimum(x%128,y%128)
slabs[edge<2]*=.55
slabs[edge==2]+=13
mask=Image.new('L',(N,N))
draw=ImageDraw.Draw(mask)
for i in range(12):
    a=rng.integers(0,4,size=2)*128
    b=(a+128)%512
    a=np.minimum(a,b)
    pts=[tuple((a+[j*8,64+33*np.sin(j*.4+i)+rng.normal()*7]).astype(int)) for j in range(17)]
    draw.line(pts,255,width=2)
    draw.line([pts[7],tuple(a+[68,34]),tuple(a+[56,0])],210)
crack=np.asarray(mask)/255.
chip=np.maximum.reduce([np.roll(crack,(i,j),(0,1)) for i in range(-4,5) for j in range(-4,5)])
save('fractured',mix(slabs,[62,56,48],crack+chip*(grain*.18+.22)))
manifest.write_text(json.dumps(materials,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
