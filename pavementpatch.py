"""Install the v57 ground surface hooks after paintpatch in the isolated 1.11.5 runtime."""
STAMP = '# Regional road surfaces v57\n'


def patch(path):
    src = path.read_text('utf8')
    if STAMP in src:
        return
    def edit(before,after):
        nonlocal src
        if src.count(before)!=1:
            raise RuntimeError('Unexpected roads.py revision near '+before[:60])
        src = src.replace(before,after)

    init = """    import regionalpaint as _rp
    rp = _rp.region(frame,own_box) if roads and not left_hand else None
"""
    edit(init,'')
    anchor = '    strip_ends = _strip_open_ends(roads, rings, seen, near, rough) if DIRT_STRIPS else {}'
    edit(anchor,init+"""    import regionalpavement as _paving
    paving = _paving.Tile(frame,rp,seen,wear)
"""+anchor)
    edit('        look = look_of(spec, fid)\n        if look.get("aspect"):',
         '        look = paving.strip(look_of(spec,fid),fid,spec,pts)\n        if look.get("aspect"):')
    anchor = '        tags = rp.read(fid,seen,pts) if rp else (lane_tags(*seen[fid][:2]) if fid in seen else None)\n        if rp:'
    edit(anchor,"""        pavement_key = None
        if (paving.tier and fid not in jinternal and fid not in lot_aisles and fid not in ring_dir
                and not (v3_on and spec.cls in roadsurf3.V3_CLASSES)):
            pavement_key = paving.paved(fid,spec,pts,ws,box,tr,straight_of)
"""+anchor)
    edit('            ex = rp.lines(ex,fid,spec,pts)',
         '            ex = rp.lines(_paving.faded(ex,pavement_key),fid,spec,pts)')
    anchor = '    if wear and roads:                          # road wear'
    edit(anchor,'    if paving.chunks:\n        chunks[:0] = paving.chunks\n'+anchor)
    edit('aisles=lot_aisles, skip=jinternal, leaves=leaves,',
         'aisles=lot_aisles, skip=set(jinternal)|paving.skip_wear, leaves=leaves,')
    compile(src,str(path),'exec')
    path.write_bytes((src.rstrip()+'\n'+STAMP).encode())
