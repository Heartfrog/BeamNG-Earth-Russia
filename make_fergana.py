"""Build offline site hints and the rural Uzbek material. Save Overpass responses in .runtime in query order."""
from pathlib import Path
import json,copy,uuid,re,gzip
from PIL import Image,ImageDraw,ImageFont
QUERIES=["[out:json][timeout:170];area[\"ISO3166-1\"=\"UZ\"][admin_level=2]->.uz;(nwr(area.uz)[amenity=marketplace];nwr(area.uz)[shop~\"^(greengrocer|farm|fruit|vegetables|dried_fruit|fruit_and_vegetables)$\"];nwr(area.uz)[amenity=place_of_worship][religion=muslim];nwr(area.uz)[building=mosque];nwr(area.uz)[industrial~\"textile|silk|cotton|weaving|spinning\",i];nwr(area.uz)[product~\"textile|silk|cotton|fabric|yarn\",i];nwr(area.uz)[~\"^name(:en|:ru|:uz)?$\"~\"ipak|atlas fabrik|silk mill|silk factory|to.qimachilik|паxта завод|пахта завод|paxta tozalash|текстил|textile|tekstil|yodgorlik\",i][~\"^(building|landuse|industrial|man_made|craft)$\"~\".\"];);out center;","[out:json][timeout:180];area[\"ISO3166-1\"=\"UZ\"][admin_level=2]->.uz;(way(area.uz)[amenity=marketplace];way(area.uz)[landuse=industrial][name~\"ipak|atlas fabrik|silk|to.qimachilik|пахта завод|paxta tozalash|текстил|textile|tekstil|yodgorlik\",i];way(area.uz)[landuse~\"^(orchard|vineyard|farmland)$\"][~\"^(crop|trees|produce)$\"~\".\"];way(area.uz)[landuse=farmyard];);out geom;"]
MAT='bne_uz_rural'

def mill(t):
    text=' '.join(str(v).casefold() for k,v in t.items() if k.split(':')[0] in ('name','industrial','product','craft'))
    if re.search('bank|hotel|mehmonxona|maktab|school|monument|savdo',text):return
    if re.search('ipak|silk|ш[её]лк|atlas fabrik|yodgorlik',text):return 'silk'
    if re.search('tekstil|textil|текстил|to.qimachilik|yarn|weaving|cotton|fabric|spinning|пахта завод|paxta tozalash',text):return 'textile'

def build():
    sites,areas=[json.loads(Path('.runtime/'+f+'.json').read_bytes())['elements'] for f in ('uzrural','uzfarm')]
    markets=[];zones=[];stops=[];pois=[];covered=set()
    for e in areas:
        t=e['tags'];p=[[v['lon'],v['lat']] for v in e['geometry']]
        if len(p)<4 or p[0]!=p[-1]:continue
        k=t.get('landuse')
        if t.get('amenity')=='marketplace':
            markets.append([e['id'],p]);covered.add(e['id']);continue
        if k=='industrial':k=mill(t)
        elif k!='farmyard':
            names=' '.join(t.get(a,'') for a in ('crop','trees','produce')).lower()
            k=next((v for v in ('apple','apricot','peach','mulberry','cotton') if v in names), 'cotton' if 'хлопок' in names else 'other')
            if t.get('landuse')=='vineyard':k='other'
        if k:zones.append([k,p])
    for e in sites:
        t=e['tags'];p=e.get('center',e)
        if e['type']=='way' and e['id'] in covered:continue
        if t.get('amenity')=='marketplace':k='market'
        elif t.get('shop') in ('greengrocer','farm','fruit','vegetables','dried_fruit','fruit_and_vegetables'):k='fruit'
        elif t.get('building')=='mosque' or t.get('amenity')=='place_of_worship' and t.get('religion')=='muslim':k='mosque'
        elif t.get('landuse')!='industrial' and t.get('building') not in ('apartments','house','residential') and not t.get('shop'):k=mill(t)
        else:continue
        if k:(stops if k in ('market','fruit') else pois).append([p['lat'],p['lon'],k,e['id']])
    data=dict(source='© OpenStreetMap contributors, ODbL 1.0 https://www.openstreetmap.org/copyright',
              stops=sorted(stops),sites=sorted(pois),markets=markets,zones=zones)
    Path('server/data/uz_rural.bin').write_bytes(gzip.compress(json.dumps(data,ensure_ascii=False,separators=(',',':')).encode(),mtime=0))
    print(len(stops),len(pois),len(markets),len(zones))
    im=Image.open('textures/bne_uz_silk.color.png').convert('RGB')
    win=Image.new('RGB',(512,512),'#e1ddcb');d=ImageDraw.Draw(win)
    for i in range(6):
        for j in range(4):
            x=9+83*i;y=10+124*j
            d.rectangle((x,y,x+77,y+115),('#557179','#73959d','#769095')[(i+2*j)%3],outline='#3d4c50',width=5)
            d.polygon([(x+5,y+5),(x+65,y+5),(x+5,y+79)],'#93a6a4')
    im.paste(win,(0,1024))
    for i,(word,bg) in enumerate(zip(['BOZOR','IPAK','TOʻQIMACHILIK','MEVALAR','SABZAVOTLAR','NON','UZUM'],
                                  ['12686c','244984','246572','ad3529','47813c','85452c','6f435b']),9):
        tile=Image.new('RGB',(512,512),'#'+bg);d=ImageDraw.Draw(tile)
        for y in (15,461):
            d.rectangle((0,y,511,y+32),'#f0bf5c')
            for x in range(0,512,32):d.polygon([(x,y),(x+16,y+29),(x+32,y)],'#'+bg)
        font=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',148)
        w=round(font.getlength(word))
        text=Image.new('L',(w+24,200));ImageDraw.Draw(text).text((w/2+12,100),word,font=font,anchor='mm',fill=255)
        tile.paste('#fff7db',(25,70,487,432),text.resize((462,362),Image.Resampling.LANCZOS))
        im.paste(tile,(i%4*512,i//4*512))
    im.save('textures/'+MAT+'.color.png')
    path=Path('server/ps_assets/materials.json')
    data=json.loads(path.read_bytes())
    obj=copy.deepcopy(data['bne_uz_silk'])
    obj.update(name=MAT,mapTo=MAT,persistentId=str(uuid.uuid5(uuid.NAMESPACE_URL,MAT)))
    stage=obj['Stages'][0]
    stage['baseColorMap']=stage['baseColorMap'].replace('bne_uz_silk',MAT)
    data[MAT]=obj
    path.write_bytes((json.dumps(data,indent=2,ensure_ascii=False)+'\n').encode())

if __name__=='__main__':build()
