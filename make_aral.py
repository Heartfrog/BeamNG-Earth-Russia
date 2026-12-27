"""Bake reviewed Uzbek geography and the original Aral texture atlas.
Save Overpass responses under .runtime/aral.json and .runtime/canal86.json in order.
"""
import json,gzip,copy,uuid
from pathlib import Path
from PIL import Image,ImageDraw
import numpy as np
QUERIES=["[out:json][timeout:115];(nwr(43.732,59.001,43.8,59.09)[tourism];nwr(43.732,59.001,43.8,59.09)[historic];nwr(43.732,59.001,43.8,59.09)[man_made];nwr(43.732,59.001,43.8,59.09)[~\"^(abandoned|disused|ruins|building|industrial|landuse)$\"~\"industrial|port|factory|ruins|ship|boat|yes$|warehouse|fish\",i];way(43.759,59.015,43.785,59.05)[highway];nwr(41.45,59.3,42.9,62.1)[historic~\"castle|ruins|fort|archaeological_site\"];nwr(41.45,59.3,42.9,62.1)[tourism=camp_site];);out geom;","[out:json][timeout:160];area[\"ISO3166-1\"=\"UZ\"][admin_level=2]->.u;(way(area.u)(39.1,55.9,45.7,67)[waterway=canal][name];way(area.u)(39.1,55.9,45.7,67)[landuse=industrial][~\"^(abandoned|disused|ruins|abandoned:landuse)$\"~\".\"];way(area.u)(39.1,55.9,45.7,67)[~\"^(abandoned:building|disused:building)$\"~\"industrial|factory|warehouse\"];nwr(area.u)(39.1,55.9,45.7,67)[~\"^name\"~\"yurt|юрта|yurta|юрточ|o.tov\",i][tourism];);out geom;"]
MAT='bne_uz_aral'
def index():
    E,C=[json.loads(Path('.runtime/'+f+'.json').read_bytes())['elements'] for f in ('aral','canal86')]
    def coords(e):return [[p['lat'],p['lon']] for p in e['geometry']]
    forts={166029472,1331225930,192131929,287502330,113504998,113505000,251432679,213516545}
    d=dict(credit='© OpenStreetMap contributors https://www.openstreetmap.org/copyright ODbL 1.0',ships=[],walls=[],canals=[],camps=[])
    for e in E:
        t=e['tags']
        if e['type']!='way':continue
        if e['id'] in forts:d['walls'].append([e['id'],coords(e)])
        if t.get('historic') in ('boat','wreck') and 43.78<coords(e)[0][0]<43.8:
            d['ships'].append([e['id'],coords(e)])
    for e in C:
        t=e['tags']
        if t.get('waterway')=='canal' and e['type']=='way':
            p=coords(e)
            width=float(t['width']) if t.get('width','').isdigit() else 6.
            for i in range(0,len(p)-1,24):d['canals'].append([min(12,max(3,width)),p[i:i+25]])
        if t.get('tourism')=='camp_site' or e['id']==5145338321:
            if e['type']=='node':y,x=e['lat'],e['lon']
            elif e['type']=='way':y,x=np.mean(coords(e)[:-1],0)
            else:continue
            if not any(abs(y-a)+abs(x-b)<.000083 for a,b,_ in d['camps']):d['camps'].append([y,x,e['id']])
    assert len(d['ships'])==13 and len(d['walls'])==8
    print({k:len(v) for k,v in d.items()})
    Path('server/data/uz_aral.bin').write_bytes(gzip.compress(json.dumps(d,separators=(',',':')).encode(),mtime=0))

def atlas():
    im=Image.open('textures/bne_uz_rural.color.png').convert('RGB')
    rng=np.random.default_rng(860)
    def noise(n,m=None):
        return np.array(Image.fromarray(rng.normal(size=(m or n,n)).astype('float32')).resize((512,512),Image.Resampling.BICUBIC))
    def tile(i,p):
        im.paste(Image.fromarray(np.clip(p,0,255).astype('uint8')),(512*(i%4),512*(i//4)))
    grain=noise(512)
    y,x=np.mgrid[:512,:512]
    for i,base in [(0,[197,164,120]),(1,[138,71,41]),(4,[170,174,155]),(5,[64,116,116]),(6,[214,211,188]),(9,[241,226,196]),(10,[119,55,29]),(11,[150,132,103]),(12,[176,139,92]),(13,[217,193,149]),(14,[93,106,60]),(15,[49,69,68])]:
        p=grain*7+noise(90)*7+noise(19)*10+noise(6)*8
        rgb=p[:,:,None]+base
        if i in (1,4,5,10):
            spot=noise(11)+noise(110,5)*.5+grain*.24+(y/512)**3
            rgb=np.where((spot>.74)[:,:,None],p[:,:,None]+[119,53,31],rgb)
            rgb[(x%128<3)|(y%256<4)]*=.58
            rgb[((x%128-9)**2+(y%32-8)**2)<9]*=.45
        if i in (0,12):
            rgb-=(noise(104,5)*10)[:,:,None]
            rgb[y%85<3]*=.89
        if i==6:
            cells=rng.uniform(0,512,(83,2))
            d1=np.full(y.shape,1e8);d2=d1.copy()
            for a,b in cells:
                r=np.hypot(y-a,x-b)
                d2=np.minimum(d2,np.maximum(r,d1));d1=np.minimum(d1,r)
            rgb[(d2-d1+grain)<2.2]*=.68
        if i==9:rgb[::4]*=.94
        if i==10:rgb[:,::39]*=.53
        tile(i,rgb)
    for i in (2,3):
        band=Image.new('RGB',(512,512),'#81342a' if i==2 else '#2d3336')
        draw=ImageDraw.Draw(band)
        for Y in (18,453):
            for j,col in enumerate(('#dab26b','#37221e','#f4e0ba')):draw.rectangle((0,Y+12*j,512,Y+12*j+9),col)
        for X in (0,256,512):
            for r,c in ((119,'#dfc398'),(100,'#a13125'),(77,'#24272c'),(57,'#d28e42'),(32,'#f1dfbd')):
                draw.polygon([(X-r,256),(X,256-r*1.53),(X+r,256),(X,256+r*1.53)],fill=c)
        im.paste(band,(512*i,0))
    im.save('textures/'+MAT+'.color.png')
    path=Path('server/ps_assets/materials.json')
    data=json.loads(path.read_bytes())
    obj=copy.deepcopy(data['bne_uz_rural'])
    obj.update(name=MAT,mapTo=MAT,persistentId=str(uuid.uuid5(uuid.NAMESPACE_URL,MAT)))
    stage=obj['Stages'][0]
    stage['baseColorMap']=stage['baseColorMap'].replace('bne_uz_rural',MAT)
    data[MAT]=obj
    path.write_bytes((json.dumps(data,indent=2,ensure_ascii=False)+'\n').encode())

if __name__=='__main__':index();atlas()
