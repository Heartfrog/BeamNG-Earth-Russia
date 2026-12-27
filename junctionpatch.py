"""Install the regional junction hooks in the disposable 1.11.5 server only."""
STAMP = '# Regional junctions v64'


def patch(server):
    def hook(name, changes):
        path = server/name
        src = path.read_text('utf8')
        if STAMP in src:
            return
        for before, after in changes:
            if src.count(before) != 1:
                raise RuntimeError('Unexpected '+name+' near '+before[:56])
            src = src.replace(before, after)
        src = src.rstrip()+'\n'+STAMP+'\n'
        compile(src,str(path),'exec')
        path.write_bytes(src.encode())

    # Retain the signal and crossing evidence while the native reader has
    # already decoded the tags and transformed them to the tile frame.
    loop = '    for (cls, _, tag), p in zip(found, xy if found else ()):'
    ret = '    return {"crossings": crossings, "zebras": zebras,'
    hook('secrossings.py',[
        (loop,'    regional_nodes = []\n'+loop+'''
        if cls == "crossing":
            regional_nodes.append((float(p[0]), float(p[1]), tag))'''),
        (ret,ret+' "regional_nodes": regional_nodes, "regional_signals": signals,'),
    ])
    # A guessed crossing can sit further from the corner than a mapped one.
    # Filter it only against existing parallel bands on the same approach.
    before = '    for cw in new:\n        c = 0.5 * (np.asarray(cw["a"])'
    hook('drivefeat.py',[(before,"""    if found.get("regional_projected"):
        import regionaljunctions
        new = regionaljunctions.distinct(new,crosswalks)
"""+before)])
    keep = '                keep = tr.mask({fid: protected}, fid, line_ok)'
    hook('roads.py',[
        ('            rp.remember(crosswalks)','''            import regionaljunctions
            regionaljunctions.controls(roads,drive,crosswalks,zebras)
            rp.remember(crosswalks)'''),
        ('def section_lines(ex, feats, i, spec, pts, frame, lon, left_hand, country, ws):',
         'def section_lines(ex, feats, i, spec, pts, frame, lon, left_hand, country, ws, regional=False):'),
        ('defer_dashes=True, phase=lanesections.phase(feats, i),',
         'defer_dashes=True, phase=lanesections.phase(feats, i), regional=regional,'),
        ('section_lines(ex, *seen[fid][:2], spec, pts, frame, lon, left_hand, line_country, ws)',
         'section_lines(ex, *seen[fid][:2], spec, pts, frame, lon, left_hand, line_country, ws, regional=bool(rp))'),
        ('(sweden and lanes >= 4 and how is None)',
         '((sweden or (regional and not any(k.startswith("overtaking") for k in osm))) and lanes >= 4 and how is None)'),
        ('        sw_m = np.array([bool(has_sidewalks(s2)', '''        small_access = np.array([s.cls=="service" and s.width<=4.5 and not s.link
                                 for _,s,_,_ in roads],bool) if rp else None
        sw_m = np.array([bool(has_sidewalks(s2)'''),
        (keep,keep+'''
                if rp and look.get("kind")=="lane" and spec.cls in ("primary","secondary","tertiary") and not spec.link:
                    keep = keep & ~small_access'''),
        ('                if french_paint:              # (PR #505:', '''                if rp and look.get("kind") in ("centre","lane"):
                    # In these profiles the dashes arrive pre-split, without
                    # a "dash" key. Preserve the visible part at either cut.
                    keep_m = min(keep_m, .6)
                if french_paint:              # (PR #505:'''),
    ])
