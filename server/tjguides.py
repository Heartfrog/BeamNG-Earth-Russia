"""Tajik signs. Place names are localized at draw time. Missing route distances stay blank."""
from pathlib import Path
from functools import lru_cache
import gzip,json,math,re
import numpy as np
import georgia,kzguides,tajikistan
from tjrefs import upper,route,routes,shield,street,number,CHARS

def interior(frame,box):
    if frame is None:return False
    x,y,X,Y=box
    lat,lon,_=frame.enu_to_geodetic((x+X)*.5,(y+Y)*.5,0.)
    if not tajikistan.zone(float(lat),float(lon)):return False
    from tjhighways import interior as inside
    return inside(frame,box)

@lru_cache(None)
def data(layer='guides'):
    return json.loads(gzip.decompress((Path(__file__).parent/('data/tj_'+layer+'.bin')).read_bytes()))

@lru_cache(1)
def names():
    pairs={}
    for _,_,name,ru,en,cls,pop in sorted(data()['towns'],key=lambda r:(r[5]!='village',r[5]=='city',r[6])):
        pairs[name]=ru,en
    pairs.update({'ФУРУДГОҲ':('АЭРОПОРТ','AIRPORT'),'ИСТГОҲИ РОҲИ ОҲАН':('ВОКЗАЛ',''),
                  'АВТОВОКЗАЛ':('АВТОВОКЗАЛ',''),'ВАРЗИШГОҲ':('СТАДИОН',''),
                  'БЕМОРХОНА':('БОЛЬНИЦА',''),'БАНДАР':('ПОРТ','')})
    aliases={a:k for k,row in pairs.items() for a in row if a}
    aliases.update({k:k for k in pairs})
    return pairs,aliases

def town(raw):
    for part in re.split('[|;/]',upper(raw)):
        n=names()[1].get(part.strip())
        if n:return n
    return ''

def pair(g,x,y,name,w,h,color='white',english=''):
    ru,en=names()[0].get(name,('',''))
    other=next((s for s in (ru,english,en) if s and s!=name),'')
    if not other:georgia.text(g,(x,y),name,w,int(h*.56),color)
    else:
        georgia.text(g,(x,y-h*.24),name,w,int(h*.45),color)
        georgia.text(g,(x,y+h*.25),other,w,int(h*.39),color)

def distance(lat,lon,refs,name):
    return kzguides.route_distance(data('paths')['cells'],lat,lon,refs,name) if refs else ''

def measured(frame,point,content):
    lat,lon,_=frame.enu_to_geodetic(*point,0.)
    return [(turn,marks,[(n,en,distance(lat,lon,[m[2] for m in marks],n)) for n,en,_ in dests])
            for turn,marks,dests in content]

def face(out,vfs,name,ru='',kind='site'):
    return kzguides.face(out,vfs,name,ru,kind,cc='tj',label=pair)

def nearby(frame,box,cells,lon_first=False):
    x,y,X,Y=box
    la,lo,_=frame.enu_to_geodetic(np.array([x,X,x,X]),np.array([y,y,Y,Y]),0.)
    a,b=float(min(la))-.002,float(max(la))+.002
    c,d=float(min(lo))-.003,float(max(lo))+.003
    for i in range(int(a*10),int(b*10)+1):
        for j in range(int(c*10),int(d*10)+1):
            for row in cells.get(f'{i}:{j}',()):
                lat,lon=(row[1],row[0]) if lon_first else (row[0],row[1])
                if a<=lat<=b and c<=lon<=d:yield row

def facilities(frame,box):
    x,y,X,Y=box
    for la,lo,k in nearby(frame,box,data()['services']):
        p=np.array(frame.geodetic_to_enu(la,lo,0.)[:2])
        if x-155<p[0]<X+155 and y-155<p[1]<Y+155:yield p,k

def warning(out,vfs,kind):
    from PIL import Image,ImageDraw
    import imagery
    key='bne_dir_tj_'+kind+'_1'
    path=Path(out)/(key+'.dds')
    if not path.exists():
        im=Image.new('RGB',(1024,512),'#084675');d=ImageDraw.Draw(im)
        d.rounded_rectangle((10,10,1013,501),24,outline='white',width=10)
        d.polygon([(41,391),(205,83),(369,391)],'#fffdf8')
        d.line([(41,391),(205,83),(369,391),(41,391)],'#dd2026',22,joint='curve')
        ink='#20262a'
        d.polygon([(85,362),(188,162),(172,267),(150,289),(160,326),(145,362)],ink)
        if kind=='avalanche':
            name,ru='ХАВФИ ТАРМА','ЛАВИНООПАСНО'
            for x,y,r in [(205,221,12),(219,259,19),(239,300,23),(264,332,30),(208,337,18)]:
                d.ellipse((x-r,y-r,x+r,y+r),ink)
        else:
            name,ru='САНГРЕЗӢ','КАМНЕПАД'
            for x,y,r in [(206,207,10),(217,252,15),(195,286,10),(241,319,12),(190,345,14),(276,345,12)]:
                d.polygon([(x-r,y),(x-r*.6,y-r),(x+r,y-r*.5),(x+r*.85,y+r),(x,y+r)],ink)
        pair(d,678,252,name,563,202,english=ru)
        imagery.write_dds(str(path),np.asarray(im))
    return key,vfs+'/'+path.name,3.28,1.64

def warnings(frame,box,elev,pav,put,out,vfs):
    import exitsigns as ex, furniture as ft, tjhighways as h, kghighways as kg
    from rudetail import roll
    main=[r for r in pav if r[1].cls in ('trunk','primary','secondary','tertiary','unclassified')
          and not r[1].link and not getattr(r[1],'urban',False) and not getattr(r[1],'tunnel',False)
          and not getattr(r[1],'bridge',False) and len(r[2])>=2]
    if not main:return
    # Both approaches of short covered sections, clustered to avoid repeated warnings.
    for path in h.galleries(frame,box):
        for p,tip in ((path[0],path[1]),(path[-1],path[-2])):
            approach=tip-p
            if np.linalg.norm(approach)<.01:continue
            approach/=np.linalg.norm(approach)
            # The road commonly splits into separate ways at the portal. Prefer
            # the approaching way with enough room and the correct heading.
            hits=[]
            for row in main:
                hit=ex._nearest(p,[row])
                if not hit or hit[0]>22:continue
                dist,_,sp,line,_,_,base,u=hit
                sign=1 if approach@u>0 else -1
                alignment=sign*(approach@u)
                if alignment<.65 or (sp.oneway and (sp.dir or 1)!=sign):continue
                s=ft._project(line,base[None])[0]
                length=ft._arclen(line)[-1]
                margin=s if sign>0 else length-s
                if margin<55:continue
                q,d,_=ex._station(line,s-min(95,margin-5)*sign)
                hits.append((dist+10*(1-alignment),q[:2],d*sign,sp))
            if hits:
                _,q,d,sp=min(hits,key=lambda hit:hit[0])
                put(q,d,sp,warning(out,vfs,'avalanche'),'avalanche')
    # Rockfall exposure is inferred only from a steep uphill cut ahead.
    for fid,sp,line,_ in main:
        for s,p,u in kg.stations(line,box,640,96,18):
            for sense in ((sp.dir or 1,) if sp.oneway else (1,-1)):
                if roll((fid,int(s),sense),'tj-cut')>=34:continue
                target=s+sense*76
                if not 0<target<ft._arclen(line)[-1]:continue
                c,t,_=ex._station(line,target)
                side=np.array([t[1],-t[0]])*(sp.width/2+13)
                xy=np.array([c[:2],c[:2]+side,c[:2]-side])
                la,lo,_=frame.enu_to_geodetic(*xy.T,0.)
                z=np.asarray(elev(la,lo))
                if z.shape==(3,) and z[0]>900 and z[1:].max()-z[0]>9:
                    put(p,u*sense,sp,warning(out,vfs,'rockfall'),'rockfall')

def add(frame,box,elev,pav,put,out,vfs):
    import kgguides,ruguides
    kzguides.add(frame,box,elev,pav,put,out,vfs,cc='TJ',catalogue=data(),make_face=face)
    kgguides.terminals(frame,box,pav,put,out,vfs,data()['terminals'],ruguides.PROFILES['TJ'])
    warnings(frame,box,elev,pav,put,out,vfs)
