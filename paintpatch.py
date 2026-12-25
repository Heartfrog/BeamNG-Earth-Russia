"""Small checked hooks in the private 1.11.5 runtime. The installed base mod is untouched."""
from pathlib import Path

STAMP = '# Regional road paint v55\n'


def patch(root):
    changes = {}
    def apply(name, edits):
        path = Path(root)/name
        src = path.read_text('utf8')
        if STAMP in src:
            return
        for before,after in edits:
            if src.count(before)!=1:
                raise RuntimeError(f'Unexpected {name} revision near {before[:65]}')
            src = src.replace(before,after)
        compile(src,str(path),'exec')
        changes[path] = src.rstrip()+'\n'+STAMP

    apply('markings.py',[
        ('def arrows(osm, pts, two_way, drive, lanes, left_hand=False):',
         'def arrows(osm, pts, two_way, drive, lanes, left_hand=False, selector=None):'),
        ('kinds = [_arrow_kind(t) for t in toks]', 'kinds = [(selector or _arrow_kind)(t) for t in toks]'),
        ('or not any(k in ("left", "right") for k in kinds):',
         'or (not selector and not any(k in ("left", "right") for k in kinds)):'),
    ])
    apply('parking.py',[
        ('def curb_spots(roads, walks, box, left_hand=False, directions=None):',
         'def curb_spots(roads, walks, box, left_hand=False, directions=None, regional=None):'),
        ('round(math.degrees(dmath.atan2(h[1], h[0])) % 360.0, 1)])',
         'round(math.degrees(dmath.atan2(h[1], h[0])) % 360.0, 1)])\n'
         '            if regional is not None:\n                regional(fid,side,out[-1],away)'),
    ])
    apply('roads.py',[
        ('               drive=None):','               drive=None, curb_paint=None):'),
        ('    line_country = country                      # (designs.context)',
         '''    import regionalpaint as _rp
    rp = _rp.region(frame,own_box) if roads and not left_hand else None
    line_country = rp.cc if rp else country        # (designs.context)'''),
        ('        for cw in crosswalks:                   # crosswalks and stop lines',
         '''        if rp:
            rp.add_mapped(roads,crosswalks,zebras,wexact)
            rp.remember(crosswalks)
        for cw in crosswalks:                   # crosswalks and stop lines'''),
        ('                look = junctions.STOP_LINE if cw.get("stop") else cw.get("look", crosswalk_look)',
         '''                if rp and rp.crossing(chunks,cw,mid):
                    continue
                look = junctions.STOP_LINE if cw.get("stop") else cw.get("look", crosswalk_look)'''),
        ('        tags = lane_tags(*seen[fid][:2]) if fid in seen else None\n        if not tags or spec.kind != "paved" or fid in jinternal:',
         '''        tags = rp.read(fid,seen,pts) if rp else (lane_tags(*seen[fid][:2]) if fid in seen else None)
        if not tags or spec.kind != "paved" or fid in jinternal or (rp and _rp.unmarked(tags)):'''),
        ('        for centre, t, kind_ in markings.arrows(tags, lane_pts, not spec.oneway, drv, nl, left_hand):\n'
         '            corners, uv = markings.arrow_quad(centre, t, kind_)',
         '''        if rp and spec.oneway and spec.dir == -1:
            lane_pts = lane_pts[::-1].copy()
        for centre, t, kind_ in markings.arrows(tags, lane_pts, not spec.oneway, drv, nl, left_hand,
                                                selector=_rp.arrow_kind if rp else None):
            if rp and not rp.clear(centre,2.5):
                continue
            corners, uv, arrow_mat = _rp.arrow_quad(centre,t,kind_,rp)'''),
        ('chunks.append({"m": markings.ARROW_MATERIAL, "w": 0.0, "tl": 4.0',
         'chunks.append({"m": arrow_mat, "w": 0.0, "tl": 4.0'),
        ('           lane_growth=None):\n    """The sidewalk','           lane_growth=None, regional=False):\n    """The sidewalk'),
        ('    st = markings.style(country, lon)\n    import roadmarkings',
         '''    st = markings.style(country, lon)
    if regional:
        import regionalpaint
        st = regionalpaint.style(st,spec,country)
    import roadmarkings'''),
        ('        ex = extras(spec, pts, lon, left_hand, line_country, lane_tags(*seen[fid][:2]) if fid in seen else None, ws,\n'
         '                    sh, defer_dashes=True, phase=phase) if fid not in jinternal or fid in whole else []',
         '''        tags = rp.read(fid,seen,pts) if rp else (lane_tags(*seen[fid][:2]) if fid in seen else None)
        if rp:
            rp.edges(fid,spec,pts,tags,ws is not None or sh is not None or fid in jinternal or fid in ring_dir)
        ex = extras(spec, pts, lon, left_hand, line_country, tags, ws,
                    sh, defer_dashes=True, phase=phase, regional=bool(rp)) if fid not in jinternal or fid in whole else []'''),
        ('        if not ex:\n            continue\n        if fid in seen:',
         '''        if not ex and not (rp and rp.bikes):
            continue
        if fid in seen:'''),
        ('        ex = rampmerges.trim(fid, ex, merge_layouts)',
         '''        if rp:
            ex = rp.lines(ex,fid,spec,pts)
        ex = rampmerges.trim(fid, ex, merge_layouts)'''),
        ('                            chunks.append(_chunk(look, w, c))',
         '''                            chunks.append(_chunk(look, w, c))
                            if look.get("rp_cycle"):
                                _rp.symbols(chunks,c,side,look["rp_cycle"])'''),
        ('            park.extend(parking.curb_spots(roads, walks, own_box, left_hand, dirs))',
         '''            if rp:
                rp.curb(park,roads,walks,own_box,left_hand,dirs,curb_paint)
            else:
                park.extend(parking.curb_spots(roads, walks, own_box, left_hand, dirs))'''),
    ])
    for path,src in changes.items():
        path.write_bytes(src.encode())
