"""Address plaques in building-local coordinates. No invented house numbers."""
import re,logging,georgia,belarus,russian,ukraine
import numpy as np
import azguides,kzguides,kgguides,tjguides,uzguides,tmguides,mdguides
import ruaddressdata as data, rusigns
MAT='bne_ru_addresses'
CHARS=' АБВГДЕЁЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯ0123456789-./_' + "ІЎ'ЇЄҐ"
LOG=logging.getLogger('earthd.ruaddress')
def street(s):
    s=' '.join(str(s or '').upper().replace('–','-').split())
    for word,short in [('УЛИЦА','УЛ.'),('ПРОСПЕКТ','ПР-Т'),('ПЕРЕУЛОК','ПЕР.'),('ПРОЕЗД','ПР-Д'),
                       ('БУЛЬВАР','Б-Р'),('НАБЕРЕЖНАЯ','НАБ.'),('ШОССЕ','Ш.'),('ПЛОЩАДЬ','ПЛ.')]:
        if s.startswith(word+' '):return short+' '+s[len(word)+1:]
        if s.endswith(' '+word):return short+' '+s[:-len(word)-1]
    return s

def number(s):
    s=re.sub(r'\s+','',str(s or '').upper()).translate(str.maketrans('ABCEHKMOPTX','АВСЕНКМОРТХ'))
    return s if re.fullmatch(r'[0-9][0-9А-ЯЁІЎ/-]{0,8}',s) else ''

def valid(s):
    return 3<=len(s)<=34 and re.search('[А-ЯЁІЎ]',s) and all(ch in CHARS and ch!='_' for ch in s)

def plaque(center,normal,label,num,style=0,scale=1.,back=False,az=False,kz=False,tj=False,uz=False,tm=False,mdchars=None):
    # UV cells are padded, with separate strips for the enamel and border.
    ge=bool(re.search('[ა-ჰ]',label))
    if ge:style%=2
    pos=[];uv=[];n=np.r_[normal,0.];u=np.array([-n[1],n[0],0.]);v=np.array([0.,0.,1.])
    def quad(x,y,w,h,z,ch,paint=None):
        color=style if paint is None else paint
        if ge and 'A'<=ch<='Z':color+=2
        i=(mdchars if mdchars else georgia.GLYPHS[color//2] if ge else tmguides.CHARS if tm else uzguides.CHARS if uz else tjguides.CHARS if tj else kzguides.CHARS if kz else azguides.CHARS if az else CHARS).index(ch)
        R=.35 if ch in ' _' else .465
        a,b=i%8+.5,i//8+.5
        for j,k in [(-1,-1),(1,-1),(1,1),(-1,1)]:
            pos.append(center+scale*(u*(x+j*w/2)+v*(y+k*h/2))+n*z)
            uv.append(((color%2+(a+R*j)/8)/2,1-(color//2+(b-R*k)/8)/2))
    def text(s,x,y,h,limit,band,paint=None):
        def fill(*args):quad(*args,paint=paint)
        steps=np.array([.37 if c in '. ' else .56 if c in '1ГТ-' else .75 for c in s])*h
        if uz or tm:
            # Narrow apostrophes and keep the Oʻ and Gʻ digraphs together.
            steps=np.array([.31 if c in '. ʻʼ' else .41 if c in 'I1' else .76 for c in s])*h
        steps*=min(1.,(limit-.048)/steps.sum())
        at=x-steps.sum()/2
        for ch,step in zip(s,steps):
            fill(at+step/2,y,step,h,0,ch)
            at+=step
        pad=(limit-steps.sum())/2
        if pad>.0001:
            for side in (-1,1):fill(x+side*(limit-pad)/2,y,pad,h,0,' ')
        if band>h:
            for side in (-1,1):fill(x,y+side*(band+h)/4,limit,(band-h)/2,0,' ')
    W=2.56;H=.56
    # Border, number and name form one flush surface, with no layered text.
    for side in (-1,1):
        quad(0,side*(H-.022)/2,W,.022,0,' ')
        quad(0,side*(H-.064)/2,W-.044,.020,0,'_')
        quad(side*(W-.022)/2,0,.022,H-.044,0,' ')
        quad(side*(W-.064)/2,0,.020,H-.084,0,'_')
    split=min(1.08,.18+.17*len(num)) if num else 0
    field=W-.084-split
    side=-1 if style==2 else 1
    if ge:
        text(label,-side*split/2,.119,.214,field,.238)
        text(georgia.latin(label).upper(),-side*split/2,-.119,.206,field,.238)
    elif len(label)>(12 if uz or tm or mdchars else 16) and ' ' in label:
        cut=min((j for j,c in enumerate(label) if c==' '),key=lambda j:abs(j-len(label)/2))
        for line,y in [(label[:cut],.119),(label[cut+1:],-.119)]:
            text(line,-side*split/2,y,.214,field,.238)
    else:text(label,-side*split/2,0,.322,field,.476)
    if num:
        quad(side*(W/2-.042-split+.012),0,.024,.476,0,'_')
        text(num,side*((W-split)/2-.030),0,.43,split-.024,.476,{1:0,3:1}.get(style))
    if back:
        # Opaque reverse for the spaces between metal bars.
        quad(0,0,-W,H,-.012,' ')
    return np.array(pos),np.array(uv)

def nearest(pt,a,b):
    d=b-a
    t=np.clip(((pt-a)*d).sum(1)/np.maximum((d*d).sum(1),1e-9),0,1)
    q=a+t[:,None]*d
    return q,np.linalg.norm(q-pt,axis=1)

def support(mesh,at,n,z):
    """Find a continuous wall behind the panel by sampling the rendered triangles."""
    p,_,t=mesh[:3]
    u=np.array([-n[1],n[0]])
    rel=p[:,:2]-at
    x=rel@u;y=rel@n
    tx=x[t];ty=y[t];tz=p[t,2]
    mask=((tx.min(1)<1.31)&(tx.max(1)>-1.31)&(tz.min(1)<z+.32)&
          (tz.max(1)>z-.32)&(ty.max(1)>-1.6)&(ty.min(1)<2.5))
    if not mask.any():return
    a,b,c=tx[mask].T;d,e,f=tz[mask].T;g,h,i=ty[mask].T
    det=(b-a)*(f-d)-(c-a)*(e-d)
    ok=abs(det)>1e-6
    det=np.where(ok,det,1.)
    xx=np.tile(np.linspace(-1.25,1.25,9),3)[:,None]-a
    zz=z+np.repeat([-.25,0,.25],9)[:,None]-d
    l=(xx*(f-d)-zz*(c-a))/det
    r=(zz*(b-a)-xx*(e-d))/det
    depth=np.where(ok&(l>=-1e-5)&(r>=-1e-5)&(l+r<=1.00001),g+(h-g)*l+(i-g)*r,-np.inf).max(1)
    if not np.isfinite(depth).all() or np.ptp(depth)>.16 or depth.max()>1.0:return
    return np.r_[at+n*(depth.max()+.045),z]

def design(seed):
    # Stable per property. Traditional blue remains the commonest.
    return (0,1,0,2,3,0,1,2)[(int(float(seed or 0)*1000000007)//13)%8]

def frontage(s,ground,a,b):
    import yards
    yard=getattr(s,'ps_yard',None)
    if not yard:return
    c,u,w,offset,angle,k,profile=yard[:7]
    c=np.asarray(c);u=np.asarray(u)
    n=np.array([u[1],-u[0]])
    q,dist=nearest(c,a,b)
    if dist[0]<2 or (q[0]-c)@n<.88*dist[0]:return
    # Require a real setback from the fenced frontage, not just a wide road.
    if np.min((c-s.ring)@n)<3.6:return
    gap=yards.HALF_SPAN
    left=(-w/2,offset-gap)
    right=(offset+gap,w/2)
    ad=getattr(s,'street_ads',False) and (k//101)%100<17
    blocked=(left if offset>=0 else right) if ad else None
    gate=not angle and (k//7)%2==0
    if gate:
        x=offset+(-1 if k%2 else 1)*(gap-yards.PILLAR)/2
        width=1.56
    else:
        for l,r in sorted((left,right),key=lambda pair:pair[0]-pair[1]):
            if (l,r)==blocked or r-l<1.72:continue
            width=min(1.86,r-l-.38)
            x=r-.21-width/2 if r<offset else l+.21+width/2
            break
        else:
            if angle:return
            gate=True;x=offset-.96;width=1.56
    xs=np.linspace(x-width/2,x+width/2,5)
    bases=np.interp(xs,np.linspace(-w/2,w/2,5),profile) if profile is not None else np.full(5,ground)
    if np.ptp(bases)>.23:return
    z=bases.min()+(1.27+.065*(k%4) if yards.wooden(s) else yards.finish(k)[3])-.46
    return np.r_[c+u*x+n*(.066 if gate else .081),z],n,width/2.56,'gate' if gate else 'fence'

class Batch:
    def __init__(self,md,frame,box):
        by=russian.is_by(frame,box)
        ua=russian.tile_country(frame,box)=='UA'
        self.ge=russian.tile_country(frame,box)=='GE'
        self.az=azguides.interior(frame,box)
        self.kg=kgguides.interior(frame,box)
        self.kz=kzguides.interior(frame,box)
        self.tj=tjguides.interior(frame,box)
        self.tm=tmguides.interior(frame,box)
        self.md=mdguides.interior(frame,box)
        self.east=self.md and mdguides.dniester.inside(*frame.enu_to_geodetic((box[0]+box[2])/2,(box[1]+box[3])/2,0.)[:2])
        self.mdchars=(mdguides.RU if self.east else mdguides.RO) if self.md else None
        self.uz=uzguides.interior(frame,box)
        self.kaa=self.uz and uzguides.karakalpak(*frame.enu_to_geodetic((box[0]+box[2])/2,(box[1]+box[3])/2,0.)[:2])
        central=self.md or self.tm or self.uz or self.tj or self.kg or self.kz
        normalize=(lambda s:mdguides.street(s,self.east)) if self.md else tmguides.street if self.tm else uzguides.street if self.uz else tjguides.street if self.tj else kgguides.street if self.kg else kzguides.street if self.kz else azguides.street if self.az else georgia.street if self.ge else ukraine.street if ua else belarus.street if by else street
        aliases={}
        self.signs=[];self.labels=[]
        origin=np.asarray(box[:2])
        rows=[];starts=[];ends=[];names=[]
        for key in data.keys(frame,box):
            file=data.path(md.cache_dir,key)
            if file.exists():rows.extend(data.load(file))
            road=md.cell(key,layers=('roads',),kind='prefetch').layers.get('roads')
            if road is None or 'name' not in road.attrs:continue
            xy=road.xy_in(frame)-origin
            mask=(xy[:,0]>-130)&(xy[:,1]>-130)&(xy[:,0]<box[2]-box[0]+130)&(xy[:,1]<box[3]-box[1]+130)
            for j,name in enumerate(road.attrs['name']):
                if not name and not central and not self.ge and not self.az:continue
                if road.attrs['class'][j] in ('service','footway','path','cycleway','track','pedestrian'):continue
                lo=road.coord_off[road.ring_off[road.part_off[j]]]
                hi=road.coord_off[road.ring_off[road.part_off[j+1]]]
                if not mask[lo:hi].any():continue
                label=normalize(name)
                if central:
                    field=('name_ru' if self.east else 'name_ro') if self.md else 'name_tk' if self.tm else 'name_uz' if self.uz else 'name_tg' if self.tj else 'name_ky' if self.kg else 'name_kk'
                    local=normalize(road.attrs[field][j]) if field in road.attrs else ''
                    ru=normalize(road.attrs['name_ru'][j]) if 'name_ru' in road.attrs else ''
                    best=local or label or ru
                    if self.kaa and 'name_kaa' in road.attrs:best=normalize(road.attrs['name_kaa'][j]) or best
                    for alt in (label,ru,local):
                        if alt and best:aliases.setdefault(alt,set()).add(best)
                    label=best
                attr='name_az' if self.az else 'name_ka' if self.ge else 'name_uk' if ua else 'name_be'
                if (by or ua or self.ge or self.az) and attr in road.attrs:
                    local=normalize(road.attrs[attr][j])
                    if self.valid(local):
                        if self.ge:
                            if name:aliases.setdefault(str(name).strip().casefold(),set()).add(local)
                        else:aliases.setdefault(label,set()).add(local)
                        label=local
                if not self.valid(label) or (not central and not self.az and not self.ge and not by and not ua and any(c in label for c in CHARS[CHARS.index('_')+1:])):continue
                for part in road.parts(j,xy):
                    for line in part:
                        if len(line)<2:continue
                        starts.extend(line[:-1]);ends.extend(line[1:]);names.extend([label]*(len(line)-1))
        if self.md:rows.extend(mdguides.addresses(frame,box))
        if self.tm:rows.extend(tmguides.addresses(frame,box))
        if self.uz:rows.extend(uzguides.addresses(frame,box))
        elif self.tj:
            # Keep original geocoded address points. Conflicting addresses inside one
            # footprint still fail the existing ambiguity test.
            rows.extend(tjguides.nearby(frame,box,tjguides.data('addresses')['cells'],lon_first=True))
        self.a=np.array(starts);self.b=np.array(ends);self.names=np.array(names)
        if self.md:self.mdkeys=np.array([re.sub(r'^(?:STR|УЛ)\. ','',s) for s in names])
        self.points=np.empty((0,2));self.addresses=[]
        if rows:
            lon,lat,_,_=zip(*rows)
            pts=np.column_stack(frame.geodetic_to_enu(np.array(lat),np.array(lon),0.)[:2])-origin
            ids=np.flatnonzero(((pts>=-110)&(pts<=np.subtract(box[2:],origin)+110)).all(1))
            self.points=pts[ids]
            for j in ids:
                name=normalize(rows[j][2])
                alias=str(rows[j][2] or '').strip().casefold() if self.ge else name
                if len(aliases.get(alias,()))==1:name=next(iter(aliases[alias]))
                if self.ge:
                    num=re.sub(r'\s+','',str(rows[j][3] or '').lower())
                    if not re.fullmatch('[0-9]{1,5}[ა-ჰa-z]?(?:[/-][0-9]{1,4})?',num):num=''
                    num=re.sub('[a-z]',lambda m:m[0].upper(),num)
                elif self.md:num=mdguides.number(rows[j][3],self.east)
                elif self.tm:num=tmguides.number(rows[j][3])
                elif self.uz:num=uzguides.number(rows[j][3])
                elif self.tj:num=tjguides.number(rows[j][3])
                elif self.kg:num=kgguides.number(rows[j][3])
                elif self.kz:num=kzguides.number(rows[j][3])
                elif self.az:num=azguides.number(rows[j][3])
                else:num=number(rows[j][3])
                self.addresses.append((name,num))

    def valid(self,label):
        if self.md:return bool(mdguides.street(label,self.east))
        if self.tm:return bool(tmguides.street(label))
        if self.uz:return bool(uzguides.street(label))
        if self.tj:return 2<=len(label)<=34 and bool(tjguides.street(label))
        if self.kg:return 2<=len(label)<=34 and bool(kgguides.street(label))
        if self.kz:return 2<=len(label)<=34 and bool(kzguides.street(label))
        if self.az:return 2<=len(label)<=34 and bool(azguides.street(label))
        if self.ge:return 2<=len(label)<=32 and all(c in georgia.GLYPHS[0] for c in label)
        return valid(label)

    def visit(self,item,mesh):
        s,lo,hi=item
        if self.uz and getattr(s,'uz_farm',None):return
        if self.kz and (getattr(s,'kz_industry',None) or getattr(s,'kz_culture',None)):return
        if self.az and (getattr(s,'az_culture',None) or getattr(s,'az_industry',None)):return
        if not len(self.a) or (s.min_h or 0)>.3 or (s.height or 0)<2.8 or s.deck:return
        if s.cls in ('garage','garages','shed','church','greenhouse','church_building','barn','roof','hut','bridge','carport'):return
        ring=np.asarray(s.ring,float)
        if len(ring)<3:return
        rmin=ring.min(0);rmax=ring.max(0)
        if np.prod(rmax-rmin)<38:return
        ids=np.flatnonzero(((self.points>=rmin)&(self.points<=rmax)).all(1))
        addr={self.addresses[j] for j in ids if rusigns.in_ring(self.points[j],ring)
              and not any(rusigns.in_ring(self.points[j],h) for h in (s.holes or ()))}
        if len(addr)>1:return
        mid=(rmin+rmax)/2
        pts,dist=nearest(mid,self.a,self.b)
        if addr:
            label,num=next(iter(addr))
            if not self.valid(label) or not num:return
            choices=np.flatnonzero(self.mdkeys==re.sub(r'^(?:STR|УЛ)\. ','',label)) if self.md else np.flatnonzero(self.names==label)
            if not len(choices):return
            j=choices[dist[choices].argmin()]
        else:
            # Only street names on occasional clearly fronting larger buildings.
            if int(float(s.seed)*100003)%4 or (s.floors or 0)<2:return
            j=dist.argmin()
            label,num=self.names[j],''
            if ((self.names!=label)&(dist<dist[j]+10)).any():return
        style=design(getattr(s,'seed',0))
        mounted=frontage(s,lo,self.a[j:j+1],self.b[j:j+1]) if num else None
        if mounted is not None:
            import yards
            if yards.MAT not in mesh[4] or not np.any(mesh[3]==mesh[4].index(yards.MAT)):
                mounted=None
        if mounted is not None:
            center,n,scale,where=mounted
            self.signs.append(plaque(center,n,label,num,style,scale,True,az=self.az,kz=self.kz or self.kg,tj=self.tj,uz=self.uz,tm=self.tm,mdchars=self.mdchars))
            self.labels.append((label,center))
            LOG.debug('RU %s plaque %s %s',where,label,num)
            return
        edges=np.roll(ring,-1,axis=0)-ring
        orient=np.sign(np.sum(ring[:,0]*edges[:,1]-ring[:,1]*edges[:,0]))
        options=[]
        for a,e in zip(ring,edges):
            L=np.linalg.norm(e)
            if L<4.2:continue
            u=e/L;n=orient*np.array([u[1],-u[0]])
            m=a+e/2
            target,_=nearest(m,self.a[j:j+1],self.b[j:j+1])
            delta=target[0]-m
            D=np.linalg.norm(delta)
            if not 3<D<(62 if num else 26) or delta@n<.75*D:continue
            options.append((D-.1*min(L,25),a,u,L,n))
        for _,a,u,L,n in sorted(options,key=lambda t:t[0])[:2]:
            for z in (hi+min(3.05,s.height-.48),hi+2.32):
                for x in (1.82,L-1.82,L*.5):
                    center=support(mesh,a+u*x,n,z)
                    if center is None:continue
                    if not num and any(l==label and np.linalg.norm(center-c)<65 for l,c in self.labels):return
                    self.signs.append(plaque(center,n,label,num,style,az=self.az,kz=self.kz or self.kg,tj=self.tj,uz=self.uz,tm=self.tm,mdchars=self.mdchars))
                    self.labels.append((label,center))
                    LOG.debug('RU plaque %s %s',label,num)
                    return

    def result(self):
        if not self.signs:return
        p,u=(np.vstack(a).astype(np.float32) for a in zip(*self.signs))
        t=(np.arange(0,len(p),4)[:,None]+[0,1,2,0,2,3]).reshape(-1,3)
        return p,u,t,np.zeros(len(t),np.int32),('bne_md_east_addresses' if self.east else 'bne_md_addresses' if self.md else 'bne_tm_addresses' if self.tm else 'bne_uz_addresses' if self.uz else 'bne_tj_addresses' if self.tj else 'bne_kz_addresses' if self.kz or self.kg else 'bne_az_addresses' if self.az else MAT,),np.full((len(p),4),255,np.uint8)
