"""Build the Armenian destination index from Overpass exports (also see pack_am_culture).
amroutes: [out:json][bbox:38.8,43.4,41.35,46.7];(node["place"~"^(city|town|village)$"]["name"];node["mountain_pass"="yes"];);out center;
amsights: [out:json][bbox:38.8,43.4,41.35,46.7];nwr["name"]["name:en"~"Monastery|Khor Virap|Geghard|Noravank|Tatev|Haghpat|Sanahin"]["tourism"~"attraction|museum"];out center;
"""
import json,re,sys
from pathlib import Path
sys.path.insert(0,'.runtime/server')
import russian
def build():
    towns={};passes=[];sites=[]
    for layer in ('amroutes','amsights','amvank','amfaith'):
        for w in json.loads(Path('.runtime/'+layer+'.json').read_bytes())['elements']:
            p=w.get('center',w);t=w['tags']
            if 'lat' not in p or russian.borders().at(p['lat'],p['lon'])!='AM':continue
            hy=t.get('name:hy') or t.get('name','')
            en=t.get('name:en','')
            if not re.fullmatch(r"[Ա-Ֆա-և ՚՛՝.,()0-9֊–-]+",hy):continue
            if not re.fullmatch(r"[A-Za-z .,'’()0-9-]+",en):en=''
            loc=[p['lat'],p['lon']]
            if t.get('place') and en:towns[hy]=en
            elif t.get('mountain_pass') and t.get('ele','').isdigit():
                if 'լեռնանցք' in hy or 'լ-ցք' in hy or 'լ-անցք' in hy:
                    name=hy.replace('լ-ցք','լեռնանցք').replace('լ-անցք','լեռնանցք')
                    if en and not en.lower().endswith('pass'):en+=' Pass'
                    passes.append(loc+[int(t['ele']),name,en])
            elif layer!='amroutes' and t.get('ruins')!='yes' and ('վանք' in hy.lower() or 'monastery' in en.lower() or hy=='Խոր Վիրապ'):
                if any(v in (hy+' '+en).lower() for v in ('ruins','museum','church','chapel','ավերակ','եկեղեց','մատուռ')):continue
                if any(abs(y-loc[0])+abs(x-loc[1])<.003 for y,x,*_ in sites):continue
                if en=='Noravanq':en='Noravank'
                sites.append(loc+[hy,en])
    print(len(towns),len(passes),len(sites))
    Path('server/data/am_guides.json').write_bytes((json.dumps(dict(towns=towns,passes=passes,sites=sites),ensure_ascii=False,indent=1,sort_keys=True)+'\n').encode())
if __name__=='__main__':build()
