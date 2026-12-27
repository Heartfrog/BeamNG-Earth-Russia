"""Bridge regional pavement and paint to 1.11.5 on fresh and previously prepared installs."""
STAMP = '# Regional road continuity v61'


def patch(server):
    def hook(name,changes):
        path = server/name
        src = path.read_text('utf8')
        if STAMP in src:
            return
        for old,new in changes:
            if src.count(old)!=1:
                raise RuntimeError('Unexpected '+name+' near '+old[:48])
            src = src.replace(old,new)
        src = src.rstrip()+'\n'+STAMP+'\n'
        compile(src,str(path),'exec')
        path.write_bytes(src.encode())

    # Keep colour UVs in whole-way metres for the physics and strips. UV1
    # alone should measure from a junction cut to the next actual cut.
    hook('roadmesh.py',[
        ('float(c.get("fend_m") or END_FADE_M)))',
         'float(c.get("fend_m") or END_FADE_M), float(c.get("rs_origin",0.))))'),
        ('    s = UV[has, 1] * tl\n    strip = np.isfinite(slen)',
         '    s = UV[has, 1] * tl\n    if len(cols)>7:\n        s -= cols[7]\n    strip = np.isfinite(slen)'),
    ])
    # Use the base engine's actual lane geometry, including tapers, cutouts,
    # junction clearances and overtaking rules, for mapped local streets too.
    start = '    plan = markings.lane_plan(osm, not spec.oneway, drive, lanes, left_hand)'
    hook('roads.py',[
        (start,'    local_paint = regional and regionalpaint.mapped_lanes(spec,osm,drive,lanes)\n'+start),
        ('(cls in CENTRE_CLASSES or cls in LANE_CLASSES) else None',
         '(cls in CENTRE_CLASSES or cls in LANE_CLASSES or local_paint) else None'),
        ('if plan is None and kind == "paved" and cls in CENTRE_CLASSES',
         'if plan is None and kind == "paved" and (cls in CENTRE_CLASSES or local_paint)'),
        ('if plan is None and kind == "paved" and cls in LANE_CLASSES:',
         'if plan is None and kind == "paved" and (cls in LANE_CLASSES or local_paint):'),
        ('_paving.faded(ex,pavement_key)','_paving.faded(ex,pavement_key,spec)'),
    ])

    # Upgrade existing prepared installs as well as clean builds.
    path=server/'roads.py'
    src=path.read_text('utf8')
    old='_paving.faded(ex,pavement_key,spec)'
    new='_paving.faded(ex,pavement_key,spec,rp.cc)'
    if new not in src:
        if src.count(old)!=1:raise RuntimeError('Unexpected regional lane wear hook')
        src=src.replace(old,new)
        compile(src,str(path),'exec')
        path.write_bytes(src.encode())
