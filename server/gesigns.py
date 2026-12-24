"""Georgian bilingual pass markers and brown attraction boards."""
import hashlib,logging
from pathlib import Path
import numpy as np
import exitsigns as ex,georgia,roads,russian

log=logging.getLogger('earthd.gesigns')
# OSM summit locations and published road elevations. See README for sources.
PASSES=((42.50446,44.45373,2379,'ჯვრის უღელტეხილი','Jvari Pass'),
        (41.63259,42.51028,2025,'გოდერძის უღელტეხილი','Goderdzi Pass'),
        (41.86430,45.27930,1620,'გომბორის უღელტეხილი','Gombori Pass'))
SIGHTS={'museum':('მუზეუმი','Museum'),'history_museum':('ისტორიის მუზეუმი','History Museum'),
        'castle':('ციხესიმაგრე','Castle'),'fortress':('ციხესიმაგრე','Fortress'),
        'monastery':('მონასტერი','Monastery'),'botanical_garden':('ბოტანიკური ბაღი','Botanical Garden'),
        'national_park':('ეროვნული პარკი','National Park'),'waterfall':('ჩანჩქერი','Waterfall'),
        'historical_landmark':('ისტორიული ძეგლი','Historic Site'),
        'archaeological_site':('არქეოლოგიური ძეგლი','Archaeological Site')}
NAMES={'უფლისციხე':'Uplistsikhe','ვარძია':'Vardzia','გელათის მონასტერი':'Gelati Monastery',
       'ჯვრის მონასტერი':'Jvari Monastery','ანანურის ციხე':'Ananuri Fortress',
       'ბათუმის ბოტანიკური ბაღი':'Batumi Botanical Garden','გონიოს ციხე':'Gonio Fortress',
       'სათაფლია':'Sataplia','პრომეთეს მღვიმე':'Prometheus Cave','ნარიყალა':'Narikala'}
LOOKUP={en.lower():ka for ka,en in NAMES.items()}

def face(out,vfs,ka,en,height=0):
    from PIL import Image,ImageDraw
    import imagery
    key='bne_dir_ge_site_'+hashlib.sha1(f'1|{ka}|{en}|{height}'.encode()).hexdigest()[:16]
    path=Path(out)/(key+'.dds')
    if not path.exists():
        bg='#165994' if height else '#814426'
        im=Image.new('RGB',(1024,512),bg)
        d=ImageDraw.Draw(im)
        d.rounded_rectangle((10,10,1013,501),28,outline='white',width=11)
        if height:
            d.polygon([(66,420),(167,250),(207,312),(282,187),(432,420)],'white')
            d.polygon([(184,420),(267,281),(283,310),(305,293),(382,420)],bg)
            georgia.pair(d,514,121,ka,904,188,english=en)
            georgia.text(d,(699,343),str(height)+' m',504,128)
        else:
            # A landmark pictogram, without a turn arrow or unverified travel distance.
            d.polygon([(54,194),(170,103),(286,194)],'white')
            for x in (82,146,210):d.rectangle((x,212,x+45,353),'white')
            d.rectangle((57,369,282,398),'white')
            georgia.pair(d,641,247,ka,675,264,english=en)
        imagery.write_dds(str(path),np.asarray(im))
    width=3.45 if height else 3.05
    return key,vfs+'/'+path.name,width,width/2

def summits(frame,box,elev,rows,passes=PASSES):
    x,y,X,Y=box
    lat,lon,_=frame.enu_to_geodetic((x+X)/2,(y+Y)/2,0.)
    for la,lo,h,ka,en in passes:
        if abs(la-lat)*110000>Y-y+250 or abs(lo-lon)*81000>X-x+250:continue
        point=np.array(frame.geodetic_to_enu(la,lo,0.)[:2])
        hit=ex._nearest(point,rows)
        if not hit or hit[0]>115:continue
        _,_,sp,line,i,t,at,_=hit
        lengths=np.linalg.norm(np.diff(line[:,:2],axis=0),axis=1)
        along=lengths[:i].sum()+t*lengths[i]
        for sense in ((sp.dir or 1,) if sp.oneway else (1,-1)):
            target=along-sense*41
            if not 0<=target<=lengths.sum():continue
            q,d,_=ex._station(line,target)
            a,b,_=frame.enu_to_geodetic(*q[:2],0.)
            ground=float(np.asarray(elev(np.array([a]),np.array([b]))).ravel()[0])
            if not np.isfinite(ground) or abs(ground-h)>105:continue
            yield q[:2],d*sense,sp,ka,en,h

def sights(md,frame,keys):
    seen=set()
    for key in keys:
        layer=md.cell(key,layers=('places',),kind='prefetch').layers.get('places')
        if layer is None or 'basic_category' not in layer.attrs:continue
        a=layer.attrs
        xy=None
        for i in np.flatnonzero(np.isin(a['basic_category'],[*SIGHTS,'tourist_attraction'])):
            if layer.ids[i] in seen:continue
            seen.add(layer.ids[i])
            if 'operating_status' in a and 'closed' in str(a['operating_status'][i]).lower():continue
            if 'confidence' in a and not float(a['confidence'][i] or 0)>=.7:continue
            raw=str(a['name'][i] or '').strip() if 'name' in a else ''
            ka=LOOKUP.get(raw.lower()) or georgia.town(raw)
            if ka:en=NAMES.get(ka,georgia.latin(ka))
            elif a['basic_category'][i] in SIGHTS:ka,en=SIGHTS[a['basic_category'][i]]
            else:continue
            if xy is None:xy=layer.xy_in(frame)
            p=xy[layer.coord_off[layer.ring_off[layer.part_off[i]]],:2]
            if russian.country(*map(float,frame.enu_to_geodetic(*p,0.)[:2]))=='GE':yield p,ka,en

def add(md,frame,tx,ty,box,elev,pav,put,out,vfs):
    import ruguides
    roadsides=[r for r in pav if r[1].cls in ('trunk','primary','secondary','tertiary') and
               not r[1].link and not getattr(r[1],'tunnel',False) and not getattr(r[1],'bridge',False)]
    if not roadsides:return
    try:
        for q,d,sp,ka,en,h in summits(frame,box,elev,roadsides):
            put(q,d,sp,face(out,vfs,ka,en,h),'pass')
    except Exception:log.warning('Georgia pass layer unavailable',exc_info=True)
    try:
        x,y,X,Y=box
        for p,ka,en in sights(md,frame,roads.cells_of_tile(frame,tx,ty,margin=170)):
            if not (x-170<p[0]<X+170 and y-170<p[1]<Y+170):continue
            hit=ruguides.service(p,roadsides)
            if not hit:continue
            q,d,sp,_=hit
            if (p-q)@d<10 or (p-q)@[d[1],-d[0]]<sp.width/2:continue
            other=ex._nearest(p,[r for r in pav if r[1].cls in ('residential','service','unclassified')])
            if other and other[0]+7<ex._nearest(p,roadsides)[0]:continue
            put(q,d,sp,face(out,vfs,ka,en),'attraction')
    except Exception:log.warning('Georgia attraction layer unavailable',exc_info=True)
