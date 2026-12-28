"""Country-gated cosmetic pavement. The physics material always belongs to the base road."""
from functools import lru_cache

import numpy as np

import furniture
import regionalpaint
import roads
import roadwear

PREFIX = 'bne_wear_var_rs_'
LOCAL = {'residential','service','unclassified','living_street','unknown','track'}
MAJOR = {'motorway','trunk','primary'}
ROUGH = {'bad','very_bad','horrible','very_horrible','impassable'}
STONE = {'sett':'setts','paving_stones':'pavers','cobblestone':'cobbles',
         'cobblestone:flattened':'setts','unhewn_cobblestone':'cobbles'}
CONCRETE = {'concrete','slabs','broken','broken2'}
AGED = {'poor','poor2','broken','broken2'}


def select(spec, raw, condition, tier, outer, roll, alt):
    """Respect the resolved kind first. Recover subtypes lost when several mapped classes merge."""
    if not tier or roads.terrain_surface(spec) or spec.link or spec.cls in ('runway','taxiway','raceway'):
        return None
    src = str(raw or '').strip().lower()
    surface = str(spec.surf or '').strip().lower()
    if src in ('grass','grass_paver','rock','metal','sand','wood','mud','snow','ice','concrete:lanes'):
        return None
    if spec.kind in ('gravel','dirt'):
        return 'gravel' if spec.kind=='gravel' else 'earth'
    if spec.kind=='cobble':
        return STONE.get(src,STONE.get(surface,'cobbles'))
    if spec.kind!='paved':
        return None
    local = spec.cls in LOCAL
    major = spec.cls in MAJOR
    rough = condition in ROUGH
    good = condition in ('excellent','good')
    middle = condition=='intermediate'
    if surface=='concrete' or (not surface and src in ('concrete','concrete:plates')):
        plates = src=='concrete:plates'
        # A poured motorway remains concrete. A mapped plate does not imply disrepair.
        if tier>=2 and not good and (plates or local or rough):
            damage = 1. if rough else (.62 if middle else .32) if outer and local else .10
            if roll<damage:
                return 'broken2' if alt<.5 else 'broken'
        return 'slabs' if plates or (local and outer and not good) else 'concrete'
    if surface not in ('','paved','asphalt','bituminous','chipseal','asphalt:lanes'):
        return None
    # Don't let a short map split or driveway fade a whole urban
    # carriageway from dark to light and back within a few metres.
    if spec.urban and (major or (spec.lanes or 0)>=3) and (good or middle):
        return 'standard'
    if condition=='excellent':
        return 'new' if tier>=2 else 'standard'
    if good or tier<2:
        return 'standard'
    poor = 'poor2' if alt<.5 else 'poor'
    if rough:
        return poor
    if middle:
        if outer and local and roll<.22:
            return poor
        return 'repaired' if roll<.68 else 'weathered'
    if major or not local or (spec.lanes or 0)>=3:
        # Don't change the appearance of a through road at every split in the map.
        return 'standard'
    if outer:
        if roll<.12:
            return poor
        if roll<.42:
            return 'repaired'
        if roll<.75:
            return 'weathered'
    return 'standard'


@lru_cache(None)
def centres(cc):
    import russian, heritage, georgia, belarus, ukraine
    areas = [(y,x,{'centre':4500,'city':3000,'town':1650}[kind])
             for iso,_,y,x,kind in regionalpaint.data()[0] if iso==cc]
    if cc in ('RU','BY','UA','GE'):
        old = {'RU':heritage,'BY':belarus,'UA':ukraine,'GE':georgia}[cc]
        areas.extend((y,x,r*1000) for y,x,r in old.CENTRES)
        areas.extend((y,x,r*100) for y,x,r in russian.HUBS)
    return areas


def repeat_length(fid):
    return round(20.+4.*furniture._h01(fid,'surface-length'),3)


def variant(key,fid,n):
    if n==0:
        return key
    return key.rstrip('2')+('2' if furniture._h01(fid,n,'repeat')<.5 else '')


def stretches(run,key,tl,fid):
    """Switch between long weathering patterns only at whole repeats of the same material."""
    if key.rstrip('2') not in ('poor','broken'):
        yield key,run
        return
    first,last = int(run[0,3]//tl),int(run[-1,3]//tl)
    s = run[:,3]
    start = run[0]
    current = variant(key,fid,first)
    for n in range(first+1,last+1):
        next_key = variant(key,fid,n)
        if current==next_key or n*tl>=s[-1]-.001:
            continue
        cut = np.array([np.interp(n*tl,s,col) for col in run.T])
        if cut[3]-start[3]>.001:
            yield current,np.vstack([start,run[(s>start[3]) & (s<cut[3])],cut])
        start,current = cut,next_key
    yield current,np.vstack([start,run[s>start[3]]])


# Tunable art direction for missing-condition local roads. These weights describe
# scenery, not measured national road quality. Never infer a different material.
def exposure(cc,lat,lon):
    if cc=='RU':
        return 1.24 if lat>=61 or (lon>102 and lat>48) else 1.
    if cc=='BY':
        return .94
    if cc=='UA':
        return 1.25 if lon<25 and lat<49.6 else 1.07
    if cc=='GE':
        return 1.23 if lat>42.48 else 1.
    if cc=='AM':
        return 1.18 if lat>40.55 or lat<39.55 else 1.
    if cc=='AZ':
        return 1.12 if lat>40.95 or lon<47.2 else 1.
    if cc=='KZ':
        return 1.16 if lat>51.5 or (lat<44 and lon>76) else 1.
    if cc=='KG':
        return 1.22 if lat<42.4 or lon>77 else 1.02
    return 1.


@lru_cache(None)
def survey(cc):
    import json
    from pathlib import Path
    rows = json.loads((Path(__file__).parent/'data/roadcondition.json').read_bytes())
    return tuple(r[1:] for r in rows if r[0]==cc)


def adjusted(cc,lat,lon,roll,outer):
    weight = exposure(cc,lat,lon) if outer else 1.
    # Only the vicinity of a surveyed window. Taper to the regional baseline.
    for y,x,r,count,bad in survey(cc):
        d = regionalpaint.distance2(lat,lon,y,x)**.5
        if d<r:
            target = min(1.45,.78+1.7*bad/count)
            weight += (target-weight)*(1-d/r)*min(1.,count/80)
            break
    return roll/(roll+(1-roll)*weight)


class Tile:
    def __init__(self, frame, plan, seen, setting, ark_box=None):
        self.frame = frame
        self.cc = plan.cc if plan else None
        self.tier = roadwear.tier_of(setting) if plan else 0
        if plan is None and ark_box is not None and setting:
            import arkadag
            if arkadag.tile(frame,ark_box):
                self.cc='TM'
                self.tier=roadwear.tier_of(setting)
        self.national=plan is not None
        self.seen = seen
        self.selected = {}
        self.priority = {}
        self.joined = {}
        self.skip_wear = set()
        self.chunks = []
        self.detail = []
        self.centres = centres(plan.cc) if self.tier and plan else ()

    def connect(self,network,straight_of,stems_of,excluded):
        """Assign one surface to a crossing, independently of feature order."""
        if not self.tier:
            return
        import junctions
        rows = {f:(s,p) for f,s,p,_ in network}
        rank = {}
        keys = {}
        for f,(sp,p) in rows.items():
            if sp.kind not in ('paved','cobble') or sp.link or f in excluded:
                continue
            key = self.material(f,sp,p)
            if not key:
                continue
            keys[f] = key
            rank[f] = (roads.LINE_RANK.get(sp.cls,1),round(sp.width,1))
        # Keep a split crossing's opposite arms together. At equal class
        # and width, use the same tie-break on both sides of the junction.
        order = {}
        for f in keys:
            if f in order:
                continue
            group = {f}
            todo = [f]
            while todo:
                for other in straight_of.get(todo.pop(),()):
                    if other not in group and rank.get(other)==rank[f]:
                        group.add(other)
                        todo.append(other)
            score = (*rank[f],any(keys[g]!='standard' for g in group),min(map(str,group)))
            for g in group:
                order[g] = score
        levels = {score:i for i,score in enumerate(sorted(set(order.values())))}
        self.priority = {f:levels[score] for f,score in order.items()}
        self.levels = np.array([self.priority.get(f,len(levels)) for f,_,_,_ in network])
        self.stems = {f:branches & keys.keys() for f,branches in stems_of.items() if f in keys}
        # A side road can end on a vertex in the middle of an unsplit way.
        # Native line priority only detects this for lower road classes.
        if len(keys)>1:
            ids = list(keys)
            paths = [rows[f][1][:,:2] for f in ids]
            low = np.array([p.min(0) for p in paths]) - junctions.NODE_TOL
            high = np.array([p.max(0) for p in paths]) + junctions.NODE_TOL
            for branch,path in zip(ids,paths):
                for pt in path[[0,-1]]:
                    if any(np.min(np.linalg.norm(rows[g][1][[0,-1],:2]-pt,axis=1))<.8
                           for g in straight_of.get(branch,()) if g in keys):
                        continue
                    for i in np.flatnonzero(((low<=pt)&(pt<=high)).all(1)):
                        f = ids[i]
                        if f==branch or rank[f][0]!=rank[branch][0]:
                            continue
                        if (np.min(np.linalg.norm(paths[i][[0,-1]]-pt,axis=1))>rows[branch][0].width/2
                                and roads._off_line(pt,paths[i])<=junctions.NODE_TOL):
                            self.stems.setdefault(f,set()).add(branch)
        self.parents = {}
        for f,branches in self.stems.items():
            for branch in branches:
                self.parents.setdefault(branch,set()).add(f)
        # Disable end fades only at actual, matching continuations.
        # Neither the tile edge nor an unrelated road counts as a join.
        for f,key in keys.items():
            if key=='standard':
                continue
            ends = rows[f][1][[0,-1],:2]
            linked = np.zeros(2,bool)
            for other in straight_of.get(f,()):
                if other not in keys or keys[other].rstrip('2')!=key.rstrip('2'):
                    continue
                p = rows[other][1][[0,-1],:2]
                linked |= (np.linalg.norm(ends[:,None]-p,axis=2)<=junctions.NODE_TOL*1.5).any(1)
            self.joined[f] = linked

    def surface_mask(self,tr,straight_of,fid):
        keep = tr.mask(straight_of,fid,tr.fids!=fid)
        if fid not in self.priority:
            return keep
        # The higher-ranked carriageway runs through. At T junctions the
        # stem always yields, including two streets of the same class.
        mask = tr.mask(self.stems,fid,self.levels>=self.priority[fid])
        if fid in self.parents:
            for other in self.parents[fid]:
                mask[tr.index[other]] = True
        return keep & mask

    def material(self,fid,spec,points):
        if not self.tier:
            return None
        if fid in self.selected:
            return self.selected[fid]
        raw,quality = '', ''
        source = fid
        if fid in self.seen:
            f,i,_ = self.seen[fid]
            raw = roads._map_surface_value(f,i)
            # A base way can become several feature IDs at minor intersections.
            record = f.attrs.get('src_record')
            if record is not None:
                import railtags
                source = railtags.way_id(str(record[i])) or fid
            smooth = f.attrs.get('osm_smoothness')
            if smooth is not None:
                quality = str(smooth[i]).lower().strip()
                if quality in ('none','nan','unknown'):
                    quality = ''
        if self.cc=='TM' and not self.national:
            import arkadag
            key=arkadag.surface(self.frame,points,spec,raw,quality) if self.tier>=2 else None
            self.selected[fid]=key
            return key
        outer = not spec.urban
        roll = furniture._h01(source,'pavement')
        if spec.cls in LOCAL and (spec.urban or not quality):
            # Approximate outskirts, using the full feature rather than a clipped tile centroid.
            a,b = (points[0,:2]+points[-1,:2])*.5
            lat,lon,_ = self.frame.enu_to_geodetic(a,b,0.)
            outer = outer or not any(regionalpaint.distance2(float(lat),float(lon),y,x)<r*r
                                     for y,x,r in self.centres)
            if not quality:
                roll = adjusted(self.cc,float(lat),float(lon),roll,outer)
        if self.cc=='MD' and self.tier>=2 and not quality and source!=fid:
            import mdpavement
            quality=mdpavement.index()[1].get(str(source),'')
        key = select(spec,raw,quality,self.tier,outer,
                     roll,furniture._h01(source,'repairs'))
        if self.cc=='MD' and self.tier>=2:
            import mdpavement
            key=mdpavement.select(self.frame,points,spec,source,key,quality,roll,raw)
        if self.cc=='TM' and self.tier>=2:
            import tmpavement
            key=tmpavement.select(self.frame,points,spec,source,key,quality,roll,raw)
        if self.cc=='TJ' and self.tier>=2:
            import tjpavement
            key=tjpavement.select(self.frame,points,spec,source,key,quality,roll)
        if self.cc=='UZ' and self.tier>=2:
            import uzpavement
            key=uzpavement.select(self.frame,points,spec,source,key,quality,roll,raw)
        self.selected[fid] = key
        return key

    def strip(self, look, fid, spec, points):
        # Keep the existing unpaved ribbon, including its corner rounding and end fades.
        if self.tier and look.get('aspect'):
            key = self.material(fid,spec,points)
            if key=='sand':return dict(look,m='bne_tm_track',tl=18.)
            if key in ('gravel','earth'):
                return dict(look,m=PREFIX+key,tl=round(17.+6*furniture._h01(fid,'rut'),3))
        return look

    def paved(self, fid, spec, pts, ws, box, tr, straight_of):
        if not self.tier or spec.kind not in roads.BUILT or len(pts)<2:
            return None
        key = self.material(fid,spec,pts)
        if not key:
            return None
        width = float(spec.width if ws is None else min(spec.width,np.min(ws)))-.18
        if width<2.2 or not np.isfinite(width):
            return None
        length = furniture._arclen(pts)
        joined = self.joined.get(fid,(False,False))
        if length[-1]<7 and not (all(joined) and length[-1]>=1.):
            return None
        # Standard asphalt belongs to the base renderer. Keep sites for the
        # small details without laying another translucent road over it.
        if key=='standard':
            if self.tier>=2 and spec.kind=='paved' and ws is None and not spec.link:
                self.detail.append((fid,spec,pts,key))
            return key
        # Read past the tile boundary so a nearby cut can fade all the way
        # to the junction without restarting the UV phase at a tile seam.
        x,y,X,Y = box
        pieces = roads.clip_polyline(np.column_stack((pts[:,:3],length)),x-12,y-12,X+12,Y+12)
        if not pieces:
            return None
        keep = self.surface_mask(tr,straight_of,fid)
        cuts = roads._RoadCuts(tr,keep,tr.half+.35)
        stone = key in ('setts','cobbles','pavers')
        repeats = max(1,round(width/(4.6 if stone else 6.6)))
        tl = (width/repeats)*4 if stone else repeat_length(fid)
        tl = round(tl,3)
        start = len(self.chunks)
        for piece in pieces:
            for run in roads.cut_outside(piece,cuts,.75,1. if all(joined) else 5.):
                fade_start = not (joined[0] and run[0,3]<.01)
                fade_end = not (joined[1] and length[-1]-run[-1,3]<.01)
                for variant,band in stretches(run,key,tl,fid):
                    if len(band)<2 or band[-1,3]-band[0,3]<.002:
                        continue
                    look = dict(m=PREFIX+variant,tl=tl,layer='edge',p=5)
                    ch = roads._chunk(look,width,roads.densify(roads.simplify(band[:,:3])))
                    ch.update(wear=1,tu=repeats,s0=round(float(band[0,3]),3),s1=round(float(band[-1,3]),3),
                              slen=round(float(run[-1,3]-run[0,3]),3),feather=0,
                              rs_origin=round(float(run[0,3]),3),fends=[int(fade_start),int(fade_end)],fend_m=6.)
                    self.chunks.append(ch)
        if start==len(self.chunks):
            return None
        if self.cc=='TM' and (not self.national or key=='new'):
            self.skip_wear.add(fid)
            return key
        if self.tier>=2 and spec.kind=='paved' and ws is None and not spec.link:
            self.detail.append((fid,spec,pts,key))
        # A regional replacement supplies its own wear. Standard asphalt and
        # roads without a replacement still get the player's stock overlays.
        if (self.cc=='MD' and key=='new') or key in CONCRETE or roadwear.SURFACE_V2 or roadwear.STRIPS_ON:
            self.skip_wear.add(fid)
        return key


def faded(ex,key,spec,cc=None):
    # Keep native high-contrast separators on through streets. Only distress
    # some centre dashes on worn, lower-speed two-lane roads.
    if key=='new':
        # Mark layer above the variation ribbon, retaining dash phase and cut geometry.
        return [(dict(look,layer='mark',rs_fresh=True,p=max(6,look.get('p',0))),max(width,.15 if spec.cls=='motorway' else .135),pts)
                if look.get('kind') in ('lane','centre','edge') and look.get('m')=='line_white'
                else (look,width,pts) for look,width,pts in ex]
    if cc=='TM' and key in ('repaired','weathered','poor','poor2') and not spec.urban and spec.cls!='motorway':
        return [(dict(look,m='bne_rs_worn',layer='mark') if look.get('kind') in ('centre','lane')
                 and look.get('dash') and look['m']=='line_white' else look,width,pts) for look,width,pts in ex]
    if cc=='UZ' and key in ('weathered','repaired','poor','poor2'):
        return [(dict(look,m='bne_rs_worn',layer='mark') if look.get('kind') in ('centre','lane')
                 and look.get('dash') and look['m']=='line_white' else look,width,pts) for look,width,pts in ex]
    weathered=cc=='TJ' and key=='weathered' and spec.cls in ('secondary','tertiary')
    if (key not in AGED and not weathered) or spec.cls in MAJOR or roads.lane_layout(spec)[1]>2:
        return ex
    return [(dict(look,m='bne_rs_worn',layer='mark') if look.get('kind')=='centre' and look.get('dash')
             and look['m']=='line_white' else look,width,pts) for look,width,pts in ex]
