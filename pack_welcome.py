"""Offline build only. See docs/welcome.md for sources and dependencies."""
import zipfile,json,base64,math
from pathlib import Path
import shapefile,shapely,pycountry,resvg_py
from shapely.geometry import shape
from collections import defaultdict

flags=zipfile.ZipFile('.runtime/flags.zip')
prefix='iso3166-flags-main/'
grid=defaultdict(list)
countries={}
icons=set()
def flag(code):
    if code in icons:return True
    path=('1-flags/'+code.lower() if len(code)==2 else '2-flags/'+code[:2]+'/'+code)
    key=prefix+'iso3166-'+path+'.svg'
    if key not in flags.namelist():return False
    try:
        png=resvg_py.svg_to_bytes(svg_string=flags.read(key).decode('utf8'),dpi=96,width=84,height=56,skip_system_fonts=True)
    except Exception as e:
        print(code,str(e)[:50]);return False
    put('f'+code,{'png':base64.b64encode(png).decode()})
    icons.add(code)
    return True
def put(name,data):
    out.writestr('bneWelcome/'+name+'.json',json.dumps(data,separators=(',',':')))
with zipfile.ZipFile('welcome.dat','w',zipfile.ZIP_DEFLATED) as out:
    license=flags.read(prefix+'LICENSE')
    Path('docs/flags-license.txt').write_bytes(license)
    out.writestr('bneWelcome/LICENSE.txt',license)
    for i,item in enumerate(shapefile.Reader('.runtime/regions.zip').iterShapeRecords()):
        r=item.record
        code=r.iso_3166_2
        cc=r.iso_a2
        if code in ('UA-43','UA-40'):cc='UA'
        if cc=='-1' or len(cc)!=2:cc=code[:2]
        if not cc.isalpha():continue
        cc=cc.upper()
        if cc not in countries:
            country=pycountry.countries.get(alpha_2=cc)
            countries[cc]=dict(RU='Russia',US='United States',GB='United Kingdom',KR='South Korea').get(cc,country.name if country else r.admin)
            flag(cc)
        code={'RU-MOS':'RU-MOW','RU-MOW':'RU-MOS'}.get(code,code)
        name=r.name_en or r.name
        if cc=='RU' and (r.type_en=='Region' or code=='RU-MOS') and code not in ('RU-MOW','RU-ZAB'):name+=' Oblast'
        if cc=='BY' and code!='BY-HM':name+=' Region'
        name={'RU-ALT':'Altai Krai','RU-YEV':'Jewish Autonomous Oblast','BY-MA':'Mogilev Region'}.get(code,name)
        icon=code if code.startswith(cc+'-') and flag(code) else cc
        if cc in ('RU','BY') and icon==cc:print('fallback',code)
        geo=shape(item.shape.__geo_interface__).simplify(.00035 if cc in ('RU','BY') else .002)
        rings=[]
        for poly in shapely.get_parts(geo):
            for ring in [poly.exterior,*poly.interiors]:
                rings.append([round(v,5) for p in ring.coords for v in p[:2]])
        put(str(i),rings)
        a,b,c,d=geo.bounds
        for x in range(math.floor(a/5),math.floor(c/5)+1):
            for y in range(math.floor(b/5),math.floor(d/5)+1):
                grid[f'{x}_{y}'].append([a,b,c,d,i,cc,name,icon])
    for key,rows in grid.items():put('g'+key,rows)
    put('countries',countries)
    print(len(countries),'countries',len(icons),'flags',len(grid),'cells')
