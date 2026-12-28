"""Drive-through border facilities at mapped road checkpoints."""
import json,logging
from pathlib import Path
import numpy as np
import ukraine,roads,signroads,exitsigns as ex,streetkit,works
MAT='bne_border'
LOG=logging.getLogger('earthd.border')
LANG={
 'KZ':('КАЗАХСТАН','РЕСЕЙ   •   ҚАЗАҚСТАН','ШЕКАРАЛЫҚ БАҚЫЛАУ'),
 'FI':('ФИНЛЯНДИЯ','VENÄJÄ   •   SUOMI','RAJATARKASTUS'),
 'NO':('НОРВЕГИЯ','RUSSLAND   •   NORGE','GRENSEKONTROLL'),
 'EE':('ЭСТОНИЯ','VENEMAA   •   EESTI','PIIRIKONTROLL'),
 'LV':('ЛАТВИЯ','KRIEVIJA   •   LATVIJA','ROBEŽKONTROLE'),
 'LT':('ЛИТВА','RUSIJA   •   LIETUVA','PASIENIO KONTROLĖ'),
 'PL':('ПОЛЬША','ROSJA   •   POLSKA','KONTROLA GRANICZNA'),
 'UA':('УКРАИНА','РОСІЯ   •   УКРАЇНА','ПРИКОРДОННИЙ КОНТРОЛЬ'),
 'GE':('ГРУЗИЯ','რუსეთი   •   საქართველო','სასაზღვრო კონტროლი'),
 'AZ':('АЗЕРБАЙДЖАН','RUSİYA   •   AZƏRBAYCAN','SƏRHƏD NƏZARƏTİ'),
 'CN':('КИТАЙ','俄罗斯   •   中国','边防检查'),
 'MN':('МОНГОЛИЯ','ОРОС   •   МОНГОЛ','ХИЛИЙН ХЯНАЛТ')}
SITES=json.loads((Path(__file__).parent/'data/ru_crossings.json').read_bytes())
RU_COUNT=len(SITES)
SITES.extend([[54.54267,25.70504,'LT','Каменны Лог'],[55.82089,27.63393,'LV','Грыгароўшчына']])
for site in json.loads((Path(__file__).parent/'data/by_crossings.json').read_bytes()):
    SITES.append([site['lat'],site['lon'],site['neighbour'],site['name']])
UA_START=len(SITES)
SITES.extend(json.loads((Path(__file__).parent/'data/ua_crossings.json').read_bytes()))
GE_START=len(SITES)
GE_ROWS=('RU','AM','AZ','TR')
SITES.extend(json.loads((Path(__file__).parent/'data/ge_crossings.json').read_bytes()))
AM_START=len(SITES)
AM_ROWS=('GE','IR','TR','AZ')
SITES.extend(json.loads((Path(__file__).parent/'data/am_crossings.json').read_bytes()))
AZ_START=len(SITES)
AZ_ROWS=('RU','GE','AM','IR','TR')
SITES.extend(json.loads((Path(__file__).parent/'data/az_crossings.json').read_bytes()))
KZ_START=len(SITES)
KZ_ROWS=('RU','CN','KG','UZ','TM')
# [latitude, longitude, neighbour, label, OSM border_control node ID].
SITES.extend(row[:4] for row in json.loads((Path(__file__).parent/'data/kz_crossings.json').read_bytes()))
KG_START=len(SITES)
KG_ROWS=('KZ','UZ','TJ','CN')
SITES.extend(row[:4] for row in json.loads((Path(__file__).parent/'data/kg_crossings.json').read_bytes()))
TJ_START=len(SITES)
TJ_ROWS=('UZ','KG','CN','AF')
SITES.extend(row[:4] for row in json.loads((Path(__file__).parent/'data/tj_crossings.json').read_bytes()))
UZ_START=len(SITES)
UZ_ROWS=('KZ','KG','TJ','AF','TM')
SITES.extend(row[:4] for row in json.loads((Path(__file__).parent/'data/uz_crossings.json').read_bytes()))
TM_START=len(SITES)
TM_ROWS=('KZ','UZ','AF','IR')
SITES.extend(row[:4] for row in json.loads((Path(__file__).parent/'data/tm_crossings.json').read_bytes()))
MD_START=len(SITES)
# Seven Romanian station pairs share a language. Their second line identifies the two towns.
MD_DATA=json.loads((Path(__file__).parent/'data/md_crossings.json').read_bytes())
MD_ROWS=tuple(s[3] for s in MD_DATA if s[2]=='RO')+('UA',)
SITES.extend(row[:4] for row in MD_DATA)
PAIRED_HOSTS={'KZ':SITES[KZ_START:KG_START],'KG':SITES[KG_START:TJ_START],
              'TJ':SITES[TJ_START:UZ_START],'UZ':SITES[UZ_START:TM_START],'TM':SITES[TM_START:MD_START],
              'MD':SITES[MD_START:],'UA':[s for s in SITES[UA_START:GE_START] if s[2]=='MD']}
LL=np.array([r[:2] for r in SITES])
COL=['ffffff','203348','e7e8e1','386487','142938','7095a3','e3ac30','b72329','244778','5ee999','566574','989f9d','f7faf8','287048','f2a800','0033a0','d90012','009bc9','ed2939','00a361']
class Kit(streetkit.Kit):
    def q(self,pts,t,c=0):self.faces.append((pts,0 if t==51 else t,c))
    def mesh(self,Mesh,mats,collision=False):
        if not self.faces:return None
        p,t,c=zip(*self.faces)
        m=Mesh()
        if collision:
            m.quads(np.asarray(p,float),np.zeros((len(p),4,2)),np.zeros(len(p),np.int64),[(mats.index(works.MAT),(255,)*4)])
        else:
            mats=(MAT,)
            uv=[]
            for k in t:
                x=(k%2)*1024;y=k//2*256
                uv.append([((x+6+1012*u)/2048,1-(y+250-244*v)/4096) for u,v in ((0,0),(1,0),(1,1),(0,1))])
            m.quads(np.asarray(p,float),np.asarray(uv,float),np.array(c,np.int64),[(0,tuple(bytes.fromhex(j))+(255,)) for j in COL])
        P,U,T,M,C=m.arrays()
        return P,U,T,M,mats,C

def draw(m,code,w,base,roof,paired,collision=False,lite=False):
    # Local x across the carriageway, y towards the arriving driver.
    by=code.startswith('BY-')
    ua=code.startswith('UA-')
    ge=code.startswith('GE-')
    am=code.startswith('AM-')
    az=code.startswith('AZ-')
    kz=code.startswith('KZ-')
    kg=code.startswith('KG-')
    tj=code.startswith('TJ-')
    uz=code.startswith('UZ-')
    tm=code.startswith('TM-')
    md=code.startswith('MD-')
    central=kz or kg or tj or uz or tm or md
    trim=15 if md else 13 if tj or tm else 7 if kg else 17 if az or kz or uz else 16 if am else 7 if ge else 8
    closed=code in ('AM-TR','AM-AZ','AZ-AM')
    if md:k=2+2*MD_ROWS.index(code.partition(':')[2] if code.startswith('MD-RO:') else 'UA')
    elif tm:k=2+2*TM_ROWS.index(code[3:])
    elif uz:k=2+2*UZ_ROWS.index(code[3:])
    elif tj:k=2+2*TJ_ROWS.index(code[3:])
    elif kg:k=2+2*KG_ROWS.index(code[3:])
    elif kz:k=2+2*KZ_ROWS.index(code[3:])
    elif az:k=2+2*AZ_ROWS.index(code[3:])
    elif am:k=2+2*AM_ROWS.index(code[3:])
    elif ge:k=2+2*GE_ROWS.index(code[3:])
    elif ua:k=2+2*list(ukraine.NEIGHBOURS).index(code[3:])
    elif code=='BY-RU':k=28
    else:k=2+2*list(LANG).index(code.split('-')[-1])
    half=w*.5;edge=half+1.75
    def block(x,X,y,Y,z,Z,c):
        m.solid(x,X,y,Y,z,Z,0,c)
    left=-edge-1.24 if paired else -half-.14
    right=edge+1.24
    if not collision:
        block(left,right,-4.3,4.3,roof+.18,roof+1.04,2)
        block(left-.08,right+.08,-4.4,4.4,roof+1.04,roof+1.19,trim)
        block(left,right,-4.31,4.31,roof+.18,roof+.31,1)
        if central:
            # Matching roof fascia and gold edging, clear of the signs on both faces.
            block(left-.05,right+.05,-4.32,4.32,roof+.32,roof+1.04,trim)
            block(left-.09,right+.09,-4.34,4.34,roof+.97,roof+1.045,14)
        if md:
            # Blue canopy, slim yellow and red fascias and white raised cap.
            block(left-.06,right+.06,-4.33,4.33,roof+.32,roof+.43,16)
            block(left-.06,right+.06,-4.33,4.33,roof+.43,roof+.51,14)
            block(left+.18,right-.18,-4.01,4.01,roof+1.19,roof+1.35,0)
        if tm:
            # A stepped white canopy with a green cap and red/gold edge bands.
            block(left-.06,right+.06,-4.33,4.33,roof+.34,roof+.42,14)
            block(left-.06,right+.06,-4.33,4.33,roof+.42,roof+.55,7)
            block(left+.18,right-.18,-4.04,4.04,roof+1.19,roof+1.41,0)
            block(left+.48,right-.48,-3.76,3.76,roof+1.41,roof+1.54,13)
        if uz:
            # Green and white bands with red pinstripes under the blue roof trim.
            for lo,hi,color in ((.32,.52,19),(.52,.55,18),(.55,.76,0),(.76,.79,18)):
                block(left-.06,right+.06,-4.33,4.33,roof+lo,roof+hi,color)
            block(left+.32,right-.32,-3.98,3.98,roof+1.19,roof+1.39,0)
        if tj:
            # Tricolour fascia. Keep trim behind the control boards at y = ±4.355.
            block(left-.06,right+.06,-4.329,4.329,roof+.56,roof+.79,0)
            block(left-.06,right+.06,-4.328,4.328,roof+.79,roof+.967,7)
            block(left+.3,right-.3,-3.96,3.96,roof+1.19,roof+1.36,2)
        if am or az:
            for j,col in enumerate((19,18,17) if az else (14,15,16)):
                block(left-.09,right+.09,-4.32,4.32,roof+.59+.15*j,roof+.74+.15*j,col)
        for yy in (-3.05,3.05):
            block(left+.1,right-.1,yy-.15,yy+.15,roof,roof+.18,10)
        for side in (-1,1):
            sw=min(6.8,w-.38)
            block(-sw/2-.055,sw/2+.055,side*4.36-.07,side*4.36+.07,roof+.07,roof+1.48,1)
            m.panel(-side*sw/2,side*sw/2,side*4.445,roof+.125,roof+1.425,k)
            for post in ((edge,-edge) if paired else (edge,)):
                m.panel(post-side*1.18,post+side*1.18,side*(4.355 if central else 4.322),roof+.35,roof+.99,k+1)
            if not lite:
                for lane in ((.25*side,) if paired else (-.25,.25)):
                    if not paired and side<0:continue
                    xx=w*lane
                    block(xx-.32,xx+.32,side*3.95-.1,side*3.95+.1,roof-.71,roof+.17,4)
                    m.panel(xx-side*.29,xx+side*.29,side*4.07,roof-.67,roof-.09,27 if closed else 26)
                    block(xx-.65,xx+.65,side*1.75-.16,side*1.75+.16,roof+.11,roof+.18,12)
    for side in ([1,-1] if paired else [1]):
        x=side*edge
        def b(a,A,y,Y,z,Z,c):block(x+a,x+A,y,Y,base+z,base+Z,c)
        b(-1.15,1.15,-4.95,4.95,-1.25,.18,11)
        b(-1.,1.,-1.94,1.94,.18,3.06,2)
        for yy in (-3.05,3.05):
            b(-.24,.24,yy-.24,yy+.24,.17,roof-base+.04,10)
        if collision:continue
        b(-1.09,1.09,-2.03,2.03,3.06,3.26,trim)
        b(-1.01,1.01,-1.95,1.95,.19,.49,1)
        b(-1.012,1.012,-1.953,1.953,1.12,2.43,4)
        for face in (-1,1):
            for xx in (-.46,.46):
                b(xx-.414,xx+.414,face*1.965-.009,face*1.965+.009,1.22,2.34,5)
            for yy in (-1.35,-.45,.45,1.35):
                b(face*1.025-.009,face*1.025+.009,yy-.408,yy+.408,1.22,2.34,5)
        # Lane-side service window with a slim transaction ledge.
        b(-side*1.1-.09,-side*1.1+.09,-.82,.82,1.08,1.14,10)
        if central:
            for face in (-1,1):
                m.panel(x-face*.96,x+face*.96,face*1.99,.55+base,1.035+base,18 if md else 12)
                if md:
                    # Customs text high enough to clear the striped boom.
                    b(-1.04,1.04,face*3.36-.08,face*3.36+.08,4.9,5.57,1)
                    m.panel(x-face*.99,x+face*.99,face*3.46,4.94+base,5.53+base,19 if code=='MD-UA' else k+1)
                elif kg or tj or uz or tm:
                    # Face the road ahead of the support, above the raised boom.
                    lift=.41 if tj or uz or tm else 0.
                    b(-1.04,1.04,face*3.36-.08,face*3.36+.08,4.47+lift,5.09+lift,1)
                    m.panel(x-face*.99,x+face*.99,face*3.46,4.51+base+lift,5.05+base+lift,k+1)
                else:
                    m.panel(x-face*.96,x+face*.96,face*1.99,2.47+base,3.01+base,k+1)
            b(-1.06,1.06,-1.99,1.99,2.42,2.46,14)
        if lite:continue
        for yy in (-3.05,3.05):
            # Diagonal struts from the post to the transverse beams.
            m.tube((x,yy,roof-1.55),(x-side*1.72,yy,roof+.06),.113,10)
            for j,col in enumerate((15,14,16) if md else (13,14,7) if tm else (19,0,17) if uz else (13,0,7) if tj else (trim,14,trim) if kz or kg else (19,18,17) if az else (14,15,16) if am else (0,7,0) if ge else (6,6,3) if ua else (13,7,7) if by else (7,8,0)):
                b(-.255,.255,yy-.255,yy+.255,3.55+j*.26,3.808+j*.26,col)
        # Raised boom, signal and striped protective bollards remain on the island.
        xx=-side*.74
        b(xx-.23,xx+.23,side*4-.24,side*4+.24,.18,1.25,6)
        for j in range(9):
            b(xx-.068,xx+.068,side*4-.068,side*4+.068,1.25+j*.39,1.64+j*.39,7 if j%2 else 0)
        for yy in (-2.36,2.36):
            for j,col in enumerate((6,1,6,1,6)):
                b(xx-.09,xx+.09,yy-.09,yy+.09,.18+j*.2,.38+j*.2,col)
        b(-.12,.12,side*4.47-.10,side*4.47+.10,.18,2.88,10)
        b(-.24,.24,side*4.47-.15,side*4.47+.15,2.03,2.93,4)
        for z,col in (((2.16,1),(2.57,16)) if closed else ((2.16,9),(2.57,1))):
            b(-.145,.145,side*4.64-.017,side*4.64+.017,z,z+.265,col)

def roof_clear(first,c,v,w):
    """Separate asymmetric one-way roofs even where the customs lanes converge."""
    p,d,width,_,_=first
    def rect(p,v,w):
        u=np.array([v[1],-v[0]])
        return p+1.38*u, (u,v), np.array([w/2+1.68,4.57])
    a,A,r=rect(p,d,width)
    b,B,s=rect(c,v,w)
    return any(abs((a-b)@axis)>abs(np.asarray(A)@axis)@r+abs(np.asarray(B)@axis)@s for axis in (*A,*B))

def choose(pav,point,buildings,allowed=None,split_clear=False):
    """Best through road and, where divided, one adjacent opposing carriageway."""
    ranks={'motorway':0,'trunk':0,'primary':1,'secondary':2,'tertiary':3,'unclassified':4}
    candidates=[]
    for i in ex._near_rows(pav,point,155):
        fid,sp,line,w=pav[i]
        if sp.link or sp.cls not in ranks or not 4.8<=w<=18:continue
        hit=ex._nearest(point,[pav[i]])
        if hit is None or hit[0]>145:continue
        lengths=np.linalg.norm(np.diff(line[:,:2],axis=0),axis=1)
        arc=lengths.sum()
        if arc<15:continue
        at=lengths[:hit[4]].sum()+lengths[hit[4]]*hit[5]
        for shift in (0,12,-12,24,-24,40,-40,60,-60,82,-82,105,-105):
            s=float(np.clip(at+shift,7.,arc-7))
            c,v,_=ex._station(line,s)
            c=c[:2];v=v*(sp.dir or 1)
            dist=np.linalg.norm(c-point)
            if dist>155 or v@v<.99:continue
            ends=np.array([ex._station(line,s+d)[0][:2] for d in (-6.,6.)])
            if np.linalg.norm(ends[1]-ends[0])<11.96:continue
            score=dist+ranks[sp.cls]*15
            candidates.append((score,str(fid),s,c,v,w,sp.oneway))
    out=[]
    asphalt=ex._outlines(pav)
    for score,fid,s,c,v,w,oneway in sorted(candidates,key=lambda r:r[:3]):
        u=np.array([v[1],-v[0]])
        if out:
            p,d,width,_,_=out[0]
            if not oneway or v@d>-.84 or abs((p-c)@v)>90 or abs((p-c)@u)>95:continue
            if abs((p-c)@u)<(w+width)*.5-.5:continue
            if split_clear and not roof_clear(out[0],c,v,w):continue
        # Sweep both islands and the full roof against existing footprints.
        if any(not ex._clear(c+v*t,3.1,buildings) for t in (-2,2)):continue
        def free(side):
            q=c+side*u*(w/2+1.75)
            return all(ex._clear(q+v*y,1.52,asphalt) and ex._clear(q+v*y,1.62,buildings)
                       for y in (-4.4,-2.2,0.,2.2,4.4))
        if not free(1):continue
        paired=not oneway
        if paired and not free(-1):continue
        if any(not ex._clear(c+u*x+v*y,2.,buildings)
               for x in np.linspace(-w/2,w/2,int(w/2)+2) for y in (-3.4,-1.1,1.1,3.4)):continue
        if allowed is not None and not allowed(c,w):continue
        out.append((c,v,w,paired,oneway))
        if paired or len(out)==2:break
    return out

def plan(md,frame,box,ground,sign_inputs,scenery):
    if not md or not sign_inputs:return []
    x,y,X,Y=box
    la,lo,_=frame.enu_to_geodetic((x+X)/2,(y+Y)/2,0.)
    if not 35.1<la<72 or not 17<lo<136:return []
    ids=np.flatnonzero((abs(LL[:,0]-la)<.009)&(abs(LL[:,1]-lo)<.025))
    if not len(ids):return []
    result=[]
    for idx in ids:
        lat,lon,code,name=SITES[idx]
        host='MD' if idx>=MD_START else 'TM' if idx>=TM_START else 'UZ' if idx>=UZ_START else 'TJ' if idx>=TJ_START else 'KG' if idx>=KG_START else 'KZ' if idx>=KZ_START else 'AZ' if idx>=AZ_START else 'AM' if idx>=AM_START else 'GE' if idx>=GE_START else 'UA' if idx>=UA_START else 'BY' if idx>=RU_COUNT else 'RU'
        point=np.array(frame.geodetic_to_enu(lat,lon,0.)[:2])
        if np.any(point<np.array([x,y])-160) or np.any(point>np.array([X,Y])+160):continue
        # Do not let two adjacent customs yards slide towards one another in search of
        # clear road. Reserve a 40 m gap centred between the closest opposing pins.
        peer=None
        if host in PAIRED_HOSTS:
            for a,b,d,_ in PAIRED_HOSTS.get(code,()):
                if d!=host or abs(a-lat)>.004 or abs(b-lon)>.006:continue
                delta=np.array(frame.geodetic_to_enu(a,b,0.)[:2])-point
                length=np.linalg.norm(delta)
                if 0<length<355 and (peer is None or length<peer[1]):
                    peer=(delta/length,length)
        cells={}
        def load(key):
            if key not in cells:
                cells[key]=md.cell(key,layers=('roads','buildings'),kind='prefetch').layers
            return cells[key].get('roads')
        pav=signroads.Context(load,*sign_inputs).pavements(frame,[(lon,lat)],margin=195)
        polys=[]
        for layer in cells.values():
            f=layer.get('buildings')
            if f is None:continue
            xy=f.xy_in(frame)
            for i in range(len(f)):
                for part in f.parts(i,xy):
                    if part and len(part[0])>=3:
                        ring=part[0]
                        polys.append(np.vstack([ring,ring[0]]))
        # Some Panj crossings start at bridge abutments. Use the same mapped clearance
        # in every tile, even when the neighbouring tile owns the bridge geometry.
        landing=None
        if host=='TJ' and code=='AF':
            if name=='Дарвоз':landing=np.array(frame.geodetic_to_enu(38.4536847,70.8274182,0.)[:2])
            elif name in ('Тем','Ванҷ'):landing=point
        def allowed(c,w):
            if peer is not None and (c-point)@peer[0]>peer[1]*.5-20.:return False
            radius=w/2+6
            extent=(*(c-radius),*(c+radius))
            if host=='MD':
                import mdroads
                return mdroads.interior(frame,extent)
            if host=='TM':
                import tmguides
                return tmguides.interior(frame,extent)
            if host=='UZ':
                import uzguides
                return uzguides.interior(frame,extent)
            if host=='TJ':
                import tjhighways
                if landing is not None:
                    if np.linalg.norm(c-landing)<radius+7:return False
                    # Follow the customs road, not the parallel valley road at the junction.
                    if name=='Тем' and c[0]<=point[0]:return False
                    if name=='Дарвоз' and (abs(c[0]-point[0])>26 or np.linalg.norm(c-point)>80):return False
                return tjhighways.interior(frame,extent)
            if host=='KG':
                import kgguides
                return kgguides.interior(frame,extent)
            if host=='KZ':
                import kzguides
                return kzguides.interior(frame,extent)
            if host=='AZ':
                import azguides
                return azguides.interior(frame,extent)
            if host=='AM':
                import amguides
                return amguides.interior(frame,extent)
            return streetkit.inside(frame,extent)
        for c,v,w,paired,_ in choose(pav,point,signroads.Outlines(polys),allowed,split_clear=host=='MD'):
            if not roads.box_owns(box,*c):continue
            u=np.array([v[1],-v[0]])
            extent=w/2+3.1
            if ex._on_deck(c,[dict(o,deck=True) for o in scenery[4]],extent+2):continue
            sides=(1,-1) if paired else (1,)
            feet=[c+side*u*(w/2+1.75) for side in sides]
            if any(abs((np.asarray(p[1:3],float)-q)@u)<1.65 and abs((np.asarray(p[1:3],float)-q)@v)<5.4
                   for p in scenery[3] if len(p)>=3 and isinstance(p[1],(int,float,np.number)) and isinstance(p[2],(int,float,np.number))
                   for q in feet):continue
            grid=np.array([c+u*a+v*b for a in np.linspace(-w/2,w/2,7) for b in (-4.,0.,4.)]+
                          [q+v*b for q in feet for b in (-4.,0.,4.)])
            lats,lons,_=frame.enu_to_geodetic(grid[:,0],grid[:,1],0.)
            if not all(cc==host for cc in streetkit.russian.borders().codes_at(np.column_stack((lats,lons)))):continue
            z=np.asarray(frame.geodetic_to_enu(lats,lons,np.asarray(ground(lats,lons),float))[2])
            if not np.isfinite(z).all() or np.ptp(z)>1.15:continue
            base=float(z[21:].max());roof=max(base+6.65,float(z.max())+6.8)
            style=code if host=='RU' else host+'-'+code
            if style=='MD-RO':style+=':'+name
            result.append((c-np.array([x,y]),u,style,w,base,roof,paired))
            LOG.info('Crossing %s %s %.5f %.5f width %.1f',name,code,lat,lon,w)
    return result

def mesh(jobs,Mesh,mats,collision=False,lite=False):
    # Adjacent customs posts can occupy one tile. Keep each host's atlas.
    if not collision and len({j[2].split('-')[0] if '-' in j[2] else 'RU' for j in jobs})>1:
        from buildings import _concat
        parts=[mesh([j],Mesh,mats,lite=lite) for j in jobs]
        names=list(dict.fromkeys(p[4][0] for p in parts))
        return _concat([(*p[:3],p[3]+names.index(p[4][0]),names,p[5]) for p in parts])
    kit=Kit(lite)
    for c,u,*args in jobs:
        kit.wall(c,u)
        draw(kit,*args,collision=collision,lite=lite)
    result=kit.mesh(Mesh,mats,collision)
    if not collision and result and jobs[0][2].startswith('MD-'):
        import belarus
        return belarus.local_mesh(result,{MAT:'bne_md_border'})
    if not collision and result and jobs[0][2].startswith('TM-'):
        import belarus
        return belarus.local_mesh(result,{MAT:'bne_tm_border'})
    if not collision and result and jobs[0][2].startswith('UZ-'):
        import belarus
        return belarus.local_mesh(result,{MAT:'bne_uz_border'})
    if not collision and result and jobs[0][2].startswith('TJ-'):
        import belarus
        return belarus.local_mesh(result,{MAT:'bne_tj_border'})
    if not collision and result and jobs[0][2].startswith('KG-'):
        import belarus
        return belarus.local_mesh(result,{MAT:'bne_kg_border'})
    if not collision and result and jobs[0][2].startswith('KZ-'):
        import belarus
        return belarus.local_mesh(result,{MAT:'bne_kz_border'})
    if not collision and result and jobs[0][2].startswith('AZ-'):
        import belarus
        return belarus.local_mesh(result,{MAT:'bne_az_border'})
    if not collision and result and jobs[0][2].startswith('AM-'):
        import belarus
        return belarus.local_mesh(result,{MAT:'bne_am_border'})
    if not collision and result and jobs[0][2].startswith('GE-'):
        import belarus
        return belarus.local_mesh(result,{MAT:'bne_ge_border'})
    if not collision and result and jobs[0][2].startswith('UA-'):
        import belarus
        return belarus.local_mesh(result,ukraine.ATLAS)
    if not collision and result and jobs[0][2].startswith('BY-'):
        import belarus
        return belarus.local_mesh(result)
    return result

def guards(jobs,origin):
    for c,u,code,w,base,roof,paired in jobs:
        for side in ((1,-1) if paired else (1,)):
            middle=c+origin+u*side*(w/2+1.75)
            half=abs(u)*1.15+abs(u[::-1])*4.95
            yield [*(middle-half),base-1.25,*(middle+half),roof+.04]
