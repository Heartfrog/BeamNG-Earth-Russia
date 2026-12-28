"""Generate the road kit and ember material using original art."""
from PIL import Image,ImageDraw,ImageFont
import numpy as np,uuid,copy,json
from pathlib import Path
rng=np.random.default_rng(98)
a=Image.new('RGB',(1024,1024),'white')
def put(i,t):a.paste(t,(256*(i%4),256*(i//4)))
for i,title in enumerate(('ÝANGYÇ','ÇAÝHANA','ÝOL HYZMATY','DURALGA','ÝÜK ULAGLARY','TÖLEGLI ÝOL','DYNÇ ALYŞ')):
    t=Image.new('RGB',(256,256),['#076c52','#862c1e','#12547b','#22568b','#215467','#095945','#095945'][i])
    d=ImageDraw.Draw(t)
    d.rectangle((6,9,249,247),outline='#ffdb8a',width=5)
    sz=round(302/len(title))
    f=ImageFont.truetype('segoeuib.ttf',sz)
    while d.textlength(title,font=f)>222:
        sz-=1
        f=ImageFont.truetype('segoeuib.ttf',sz)
    d.text((127,125),title,font=f,anchor='mm',fill='white')
    t=t.resize((256,round(256*145/sz)))
    y=int((t.height-256)*.50)
    put(i if i<5 else i+8,t.crop((0,y,256,y+256)))
t=Image.new('RGB',(256,256),'white')
d=ImageDraw.Draw(t)
d.polygon([(128,14),(14,237),(242,237)],fill='#cc1f12')
d.polygon([(128,54),(46,216),(210,216)],fill='white')
d.polygon([(68,152),(87,134),(98,115),(113,113),(126,136),(142,113),(154,117),(165,141),(183,156),(169,177),(99,172)],fill='#22201e')
for x in (85,104,155,171):d.line((x,160,x-9,202),fill='black',width=8)
d.line([(97,151),(83,152),(79,121),(74,114),(62,116)],fill='black',width=12)
d.line([(181,155),(189,184)],fill='black',width=4)
put(5,t)
t=Image.new('RGB',(256,256),'#72241e');d=ImageDraw.Draw(t)
for x in range(0,257,64):
 for y in range(0,257,64):
  for size,col in [(29,'#f2c385'),(24,'#194144'),(13,'#f2e3bf'),(6,'#a93521')]:
   d.polygon([(x-size,y),(x,y-size),(x+size,y),(x,y+size)],fill=col)
put(6,t)
for i,s in [(7,5),(8,26),(9,46)]:
 noise=np.clip(rng.normal(232-s/2,s,(256,256)),50,255).astype('uint8')
 put(i,Image.fromarray(noise).convert('RGB'))
t=Image.new('RGB',(256,256),'#473d33');d=ImageDraw.Draw(t)
for x in range(8,256,34):d.rectangle((x,0,x+6,255),fill='#a89173')
put(10,t)
for i in (11,12):
 t=Image.new('RGB',(256,256),'#38535e');d=ImageDraw.Draw(t)
 for x in (2,120,247):d.rectangle((x,0,x+8,255),fill='#e5dcc8')
 d.rectangle((0,71,255,79),fill='#ede1d1')
 put(i,t)
path=Path('server/ps_assets/materials.json')
m=json.loads(path.read_bytes())
for name,img in [('bne_tm_desert',a),('bne_tm_ember',Image.new('RGB',(32,32),'#ff630e'))]:
 img.save('textures/'+name+'.color.png')
 mat=copy.deepcopy(m['bne_tm_heritage'])
 mat.update(name=name,mapTo=name,persistentId=str(uuid.uuid5(uuid.NAMESPACE_URL,name)))
 stage=mat['Stages'][0]
 stage['baseColorMap']=stage['baseColorMap'].replace('bne_tm_heritage',name)
 if name.endswith('ember'):stage.update(emissiveMap=stage['baseColorMap'],emissiveFactor=[3.7,1.4,.38])
 m[name]=mat
# Preserve the established edge fade and wheel tracks in windblown sand.
name='bne_tm_track'
earth='bne_wear_var_rs_earth'
tex=np.array(Image.open('textures/'+earth+'.color.png').convert('RGBA'))
rgb=tex[:,:,:3].astype(float)
tex[:,:,:3]=np.clip(.79*rgb+[73,52,26],0,255)
Image.fromarray(tex).save('textures/'+name+'.color.png')
mat=copy.deepcopy(m[earth])
mat.update(name=name,mapTo=name,persistentId=str(uuid.uuid5(uuid.NAMESPACE_URL,name)))
stage=mat['Stages'][0]
stage['baseColorMap']=stage['baseColorMap'].replace(earth,name)
m[name]=mat
path.write_bytes((json.dumps(m,indent=2,ensure_ascii=False)+'\n').encode())
