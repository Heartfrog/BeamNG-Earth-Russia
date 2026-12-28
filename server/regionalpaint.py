"""Regional ground paint. All dimensions in metres, side +1 is left of the geometry."""
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
import gzip
import json
import math
import os

import numpy as np


@dataclass(frozen=True)
class Profile:
    stop: str
    zebra: str = ''
    cycle_symbol: bool = False
    cycle_width: float = .13
    symbols: str = 'bne_rp_arrows'

    def crossing_colour(self,kind):
        # A bicolour tag is evidence of two colours but doesn't identify the second one.
        return self.zebra if kind in ('pair', self.zebra) else ''


# The sources and scope of each switch are documented in docs/road-audit.md.
PROFILES = {
    'RU': Profile('1.17.1', 'yellow', True),
    'BY': Profile('1.17.1', 'yellow', True),
    'UA': Profile('1.17.1', 'red', True, .20),
    'GE': Profile('1.17'),
    'AM': Profile('1.17'),
    'AZ': Profile('1.17'),
    'KZ': Profile('1.17', 'yellow', True),
    'KG': Profile('1.17'),
    'MD': Profile(''),
    'TM': Profile(''),
    'UZ': Profile(''),
    'TJ': Profile(''),  # No inferred bus markings or coloured crossings.
}
STREETS = {'primary','secondary','tertiary','unclassified','residential','living_street'}
COMBINED = {frozenset(v.split()): i for i,v in enumerate(
    ('left through','right through','left right','left right through'))}


@lru_cache(1)
def data():
    raw = json.loads(gzip.decompress((Path(__file__).parent/'data/roadpaint.bin').read_bytes()))
    points = raw['crossings']
    cities=raw['cities']
    if not any(r[0]=='TJ' for r in cities):
        cities.extend([['TJ','Dushanbe',38.573,68.779,'centre'],['TJ','Khujand',40.284,69.624,'city'],
                       ['TJ','Khorog',37.49,71.55,'town'],['TJ','Kulob',37.91,69.78,'town']])
    if not any(r[0]=='UZ' for r in cities):
        cities.extend([['UZ','Tashkent',41.311,69.276,'centre'],['UZ','Samarkand',39.6554,66.9776,'city'],
                       ['UZ','Nukus',42.46,59.61,'city'],['UZ','Bukhara',39.775,64.416,'city']])
    if not any(r[0]=='TM' for r in cities):
        cities.extend([['TM','Aşgabat',37.94,58.38,'centre'],['TM','Arkadag',38.059,58.07,'city'],
                       ['TM','Mary',37.60,61.83,'city'],['TM','Türkmenabat',39.08,63.58,'city'],
                       ['TM','Daşoguz',41.84,59.97,'city'],['TM','Türkmenbaşy',40.01,52.97,'city']])
    if not any(r[0]=='MD' for r in cities):
        cities.extend([['MD','Chișinău',47.0246,28.8323,'centre'],['MD','Bălți',47.76,27.93,'city'],
                       ['MD','Tiraspol',46.84,29.61,'city'],['MD','Bender',46.83,29.48,'city'],
                       ['MD','Cahul',45.907,28.194,'town'],['MD','Orhei',47.38,28.82,'town'],
                       ['MD','Comrat',46.30,28.66,'town'],['MD','Soroca',48.16,28.3,'town']])
    return cities, raw['ways'], np.array([p[0] for p in points]), points


def region(frame, box):
    if os.environ.get('BNE_PS_FLATS') != 'russia':
        return None
    import russian
    x,y,X,Y = box
    grid = np.array([(a,b) for a in (x,(x+X)/2,X) for b in (y,(y+Y)/2,Y)])
    lat,lon,_ = frame.enu_to_geodetic(*grid.T,0.)
    codes = russian.borders().codes_at(np.column_stack((lat,lon)))
    cc = codes[4]
    if cc not in PROFILES or any(c != cc for c in codes):
        return None
    return Plan(frame,cc)


def distance2(lat,lon,y,x):
    return ((lat-y)*111200)**2 + ((lon-x)*111200*math.cos(math.radians(lat)))**2


def crossing_record(lat,lon):
    _,_,rows,points = data()
    a,b = np.searchsorted(rows,[lat-.00005,lat+.00005])
    d,kind = min(((distance2(lat,lon,y,x),k) for y,x,k in points[a:b]),default=(math.inf,''))
    return kind if d <= 25. else ''


def style(st, spec, country):
    speed = spec.kmh
    if country!='RU' or not speed or speed<=0 or spec.link or os.environ.get('BNE_PS_FLATS')!='russia':
        return st
    pattern = (4.,12.) if speed>60 else (3.,9.)
    return st._replace(centre_rural=pattern,centre_urban=pattern,lane_rural=pattern,lane_urban=pattern)


def arrow_kind(token):
    # Never turn a U-turn, merge, diagonal or an unknown combination into another instruction.
    terms = frozenset(t.strip() for t in token.split(';'))
    if not terms <= {'left','through','right'}:
        return None
    return COMBINED[terms] if len(terms)>1 else next(iter(terms))


def arrow_quad(centre,t,kind,plan):
    import markings
    if isinstance(kind,str):
        corners,uv = markings.arrow_quad(centre,t,kind)
        return corners,uv,markings.ARROW_MATERIAL
    corners,uv = markings.arrow_quad(centre,t,'through')
    # 2 m across, 4 m along, with a small bleed margin in each atlas cell.
    corners = centre+(corners-centre)*2/3 + np.outer([1,1,-1,-1],np.r_[t*2/3,0.])
    uv[:] = [[kind*.25,1.],[(kind+1)*.25,1.],[(kind+1)*.25,0.],[kind*.25,0.]]
    return corners,uv,plan.profile.symbols


def observed(frame, feature, index, pts):
    """Only extend a feature from one matching source way. Resolve left/right in geometry order."""
    import roads
    tags = dict(roads.lane_tags(feature,index) or {})
    ways = data()[1]
    import railtags
    if railtags.LANE_PARTS in feature.attrs:
        ids = {str(r[2]) for r in roads.lane_tag_parts(feature,index)}
        if len(ids)!=1:
            return dict(tags, mixed=True)
        key = ids.pop()
    else:
        col = feature.attrs.get('src_record')
        key = railtags.way_id(str(col[index])) if col is not None else None
    if key not in ways:
        return tags
    extra,coords = ways[key]
    # Match the longest rendered segment to a nearby oriented segment of the source.
    delta = np.diff(pts[:,:2],axis=0)
    j = int(np.argmax(np.sum(delta**2,axis=1)))
    midpoint = (pts[j,:2]+pts[j+1,:2])/2
    geom = np.column_stack(frame.geodetic_to_enu(*np.array(coords).T,0.)[:2])
    v = np.diff(geom,axis=0)
    a = midpoint-geom[:-1]
    d2 = np.maximum(np.sum(v*v,axis=1),1e-9)
    t = np.clip(np.sum(a*v,axis=1)/d2,0,1)
    errors = np.sum((a-t[:,None]*v)**2,axis=1)
    i = int(np.argmin(errors))
    dot = v[i]@delta[j]
    if errors[i]>100 or abs(dot)<.82*math.sqrt(d2[i]*max(delta[j]@delta[j],1e-9)):
        return dict(tags,mixed=True)
    for k,value in extra.items():
        if k.startswith(('cycleway','parking','bicycle','bus:lanes','lane_markings')):
            if dot<0:
                k = ':'.join({'left':'right','right':'left'}.get(s,s) for s in k.split(':'))
            tags.setdefault(k,value)
        elif k.startswith('turn:lanes') and dot>0:
            tags.setdefault(k,value)
    return tags


def side_tags(tags, side):
    name = 'left' if side==1 else 'right'
    def read(prefix,suffix='',fallback=None):
        return next((tags[k] for k in (prefix+':'+name+suffix,prefix+':both'+suffix,prefix+suffix)
                     if k in tags),fallback)
    parking = read('parking',fallback=read('parking:lane'))
    restriction = read('parking',':restriction',read('parking:condition'))
    orientation = read('parking',':orientation')
    banned = (parking in ('no','no_parking','no_stopping','separate','off_street','street_side')
              or restriction in ('no_parking','no_stopping','no','loading_only','delivery','private'))
    parallel = parking=='parallel' or (parking in ('lane','yes') and orientation=='parallel')
    fee = read('parking',':fee')
    # Skip paid / time-limited and reserved bays. Local schemes need their own outlines.
    special = any(k.startswith(('parking:'+name+':','parking:both:','parking:condition:'))
                  and k.split(':')[-1] in ('conditional','maxstay','zone','permit','time_interval')
                  for k in tags)
    parallel = (parallel and orientation in (None,'parallel') and not special
                and restriction in (None,'free','none') and fee in (None,'no')
                and read('parking',':access') in (None,'yes','public')
                and read('parking',':markings') not in ('no','none','false','0'))
    cycle = read('cycleway')
    if read('cycleway',':markings') in ('no','none','false','0'):
        cycle = 'unmarked_lane' if cycle in ('lane','opposite_lane') else cycle
    return cycle,banned,parallel,fee


def unmarked(tags):
    return tags.get('lane_markings') in ('no','false','0')


def mapped_lanes(spec,tags,drive,lanes,fresh=False):
    """The stock class whitelist omits local streets even with mapped lanes."""
    tags = tags or {}
    if (spec.cls not in ('residential','unclassified') or spec.kind!='paved' or spec.link
            or spec.mountain or tags.get('mixed') or unmarked(tags) or lanes<2 or drive/lanes<2.6):
        return False
    explicit = tags.get('lane_markings') in ('yes','true','1')
    connector = (spec.cls=='unclassified' and spec.urban and drive>=6.
                 and (spec.kmh or 0)>=40)
    # Resurfaced two-way streets were assigned dark asphalt but excluded
    # by the native centre-line class list. Never infer a lane count from colour.
    resurfaced=fresh and lanes==2 and drive>=5.6 and spec.lanes==2
    return explicit or resurfaced or (spec.lanes==lanes and (spec.oneway or lanes>=3 or connector))


class Plan:
    def __init__(self,frame,cc):
        self.controls = []
        self.frame,self.cc,self.profile = frame,cc,PROFILES[cc]
        self.tags,self.bikes,self.park,self.banned = {},{},set(),set()

    def crossing(self,chunks,cw,mid):
        """Replace only an existing paint band. A stop bar or suppressed crosswalk is never promoted."""
        import roads
        if cw.get('stop') or not cw.get('paint',True):
            return False
        y,x,_ = self.frame.enu_to_geodetic(*mid[:2],0.)
        lat,lon = float(y),float(x)
        kind = crossing_record(lat,lon)
        if kind=='no':
            return True
        colour = self.profile.crossing_colour(kind)
        if not colour:
            return False
        ab = np.asarray([cw['a'],cw['b']])
        length = np.linalg.norm(ab[1,:2]-ab[0,:2])
        if length<2.5:
            return False
        look = dict(m='bne_rp_'+colour,tl=float(length/max(2,round(length))),p=6,layer='mark')
        chunks.append(roads._chunk(look,cw['w'],ab))
        return True

    def add_mapped(self,roads,crosswalks,zebras,box):
        """Project tagged two-colour sites using the base game's paved-road and junction tests."""
        import secrossings
        x,y,X,Y = box
        lat,lon,_ = self.frame.enu_to_geodetic((x+X)/2,(y+Y)/2,0.)
        _,_,rows,points = data()
        radius = math.hypot(X-x,Y-y)/2+22.
        a,b = np.searchsorted(rows,[lat-radius/110000,lat+radius/110000])
        nearby = [(la,lo) for la,lo,k in points[a:b] if self.profile.crossing_colour(k)
                  and distance2(float(lat),float(lon),la,lo)<radius**2]
        if not nearby:
            return
        east,north,_ = self.frame.geodetic_to_enu(*np.array(nearby).T,0.)
        nodes = [(e,n,secrossings.M15) for e,n in zip(east,north)]
        additions,_,_ = secrossings.place(roads,{'crossings':nodes})
        for cw in additions:
            ab = np.array([cw['a'],cw['b']])[:,:2]
            mid = ab.mean(0)
            if min((np.linalg.norm(mid-[e,n]) for e,n in zip(east,north)),default=99.)>3.:
                continue
            if any(np.linalg.norm((old['a'][:2]+old['b'][:2])/2-mid)<7. for old in crosswalks):
                continue
            crosswalks.append(cw)
            zebras.append((ab,cw['w']/2))

    def remember(self,controls):
        self.controls = []
        for cw in controls:
            a,b = np.array([cw['a'],cw['b']])[:,:2]
            v = b-a
            bounds = np.minimum(a,b)-cw['w']/2, np.maximum(a,b)+cw['w']/2
            self.controls.append((a,v,max(v@v,.001),cw['w']/2,*bounds))

    def clear(self,p,radius):
        for a,v,d,w,lo,hi in self.controls:
            if p[0]<lo[0]-radius or p[0]>hi[0]+radius or p[1]<lo[1]-radius or p[1]>hi[1]+radius:
                continue
            delta = p[:2]-a
            residual = delta-v*max(0.,min(1.,delta@v/d))
            if residual@residual < (radius+w)**2:
                return False
        return True

    def read(self,fid,seen,pts):
        if fid not in self.tags:
            self.tags[fid] = observed(self.frame,*seen[fid][:2],pts) if fid in seen else {}
        return self.tags[fid]

    def edges(self,fid,spec,pts,tags,variable=False):
        """Only use actual edge space left over by the driving layout. Never move the AI lanes."""
        import roads
        if spec.kind!='paved' or spec.cls not in STREETS or spec.link:
            return
        drv,n = roads.lane_layout(spec)
        margin = (spec.width-drv)*.5
        safe = (not variable and not unmarked(tags) and not tags.get('mixed') and
                not spec.median and not any(k.startswith(('bus:lanes','psv:lanes','busway','hov:lanes')) for k in tags)
                and (spec.kmh or 0)<=70 and drv>=2.65*max(n,1 if spec.oneway else 2))
        # Yerevan has municipal coloured parking zones. Do not infer a free white bay there.
        yerevan = False
        if self.cc=='AM' and safe and spec.urban:
            lat,lon,_ = self.frame.enu_to_geodetic(*((pts[0,:2]+pts[-1,:2])*.5),0.)
            yerevan = distance2(float(lat),float(lon),40.18,44.514)<15000**2
        for side in (-1,1):
            key = fid,side
            cycle,banned,parallel,fee = side_tags(tags,side)
            if banned or cycle in ('lane','opposite_lane','unmarked_lane'):
                self.banned.add(key)
            if not safe or margin<1.65:
                continue
            normal = not spec.oneway or side==-(spec.dir or 1)
            explicit = cycle in ('lane','opposite_lane') and (normal or cycle=='opposite_lane'
                        or 'cycleway:'+('left' if side>0 else 'right') in tags)
            if explicit and tags.get('bicycle') not in ('no','use_sidepath','dismount'):
                travel = -side if not spec.oneway else (spec.dir or 1)*(-1 if cycle=='opposite_lane' else 1)
                self.bikes[key] = travel
            elif (key not in self.banned and spec.urban and margin>=2.18 and parallel
                  and cycle in (None,'no') and (not yerevan or fee=='no')):
                self.park.add(key)

    def lines(self,ex,fid,spec,pts):
        import roads
        if self.cc=='UZ':
            import uzpavement
            ex=uzpavement.paint(ex,spec,self.tags.get(fid,{}))
        if unmarked(self.tags.get(fid,{})):
            return [e for e in ex if e[0].get('kind') not in ('centre','lane')]
        for side in (-1,1):
            travel = self.bikes.get((fid,side))
            if travel:
                look = dict(m='line_white',tl=6.4,p=6,layer='mark',side=side,kind='edge',rp_cycle=travel if self.profile.cycle_symbol else 0)
                ex.append((look,self.profile.cycle_width,roads.offset_polyline(pts,side*(spec.width/2-1.65))))
        return ex

    def curb(self,spots,roads,walks,box,left_hand,dirs,out):
        import parking
        eligible = [w for w in walks if (w.get('fid'),w.get('side')) not in self.banned]
        def record(fid,side,spot,away):
            if out is not None and (fid,side) in self.park:
                out[tuple(spot)] = tuple(away)
        for spot in parking.curb_spots(roads,eligible,box,left_hand,dirs,regional=record):
            if self.clear(np.asarray(spot),5.):
                spots.append(spot)


def bays(spots,candidates):
    """Decorate surviving curb spaces only, after the driveway/hydrant and petrol station filters."""
    import roads
    out = []
    if not candidates:
        return out
    # Adjacent bays share a single transverse tick. Keep isolated spaces closed at both ends.
    joined = set()
    for spot in spots or ():
        away = candidates.get(tuple(spot))
        if away is None:
            continue
        x,y = away
        outer = np.array([x,y,0.])
        direction = np.array([-y,x,0.])
        p = np.asarray(spot[:3])-outer*1.03
        a,b = p-direction*3.25,p+direction*3.25
        look = dict(m='line_white',tl=6.4,p=6,layer='mark')
        out.append(roads._chunk(look,.11,np.asarray([a,b])))
        for tip in (a,b):
            k = tuple(np.rint(tip[:2]*4).astype(int))
            if k in joined:
                continue
            joined.add(k)
            out.append(roads._chunk(look,.11,np.asarray([tip,tip+outer*.72])))
    return out


def symbols(chunks,line,side,travel):
    """On a clear, already cut piece. A short street gets one stamp, long sections repeat."""
    import furniture, roads
    length = roads._length(line)
    if length<18:
        return
    count = max(1,int(length//48))
    pts,tangents = furniture._at(line,(np.arange(count)+.5)*length/count)
    for p,t in zip(pts,tangents):
        if t@t < .98:
            continue
        normal = np.array([-t[1],t[0],0.])
        c = p+normal*(side*.79)
        fwd,left = np.r_[t*1.24*travel,0.],normal*(.585*travel)
        quad = roads.mark_poly([c+fwd+left,c+fwd-left,c-fwd-left,c-fwd+left])
        quad.update(m='bne_rp_cycle',uvq=[[0,1],[1,1],[1,0],[0,0]])
        chunks.append(quad)
