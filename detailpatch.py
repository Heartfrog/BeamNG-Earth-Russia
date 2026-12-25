"""Apply after the v57 pavement and v58 terrain patches on fresh or reused runtimes."""
STAMP = '# Regional road details v59'


def patch(path):
    src = path.read_text('utf8')
    if STAMP in src:
        return
    anchor = '    if roads:                                   # puddles (roadwear.puddle_chunks)'
    if src.count(anchor)!=1:
        raise RuntimeError('Unexpected 1.11.5 road wear hook')
    src = src.replace(anchor,"""    if paving.tier>=2:
        import roaddetail
        if walks is None:
            import railways
            rail_cuts = railways.walk_cut_lines(frame,cells,own_box)
        roaddetail.add(paving,rp,chunks,tr,rail_cuts,drive,bridge_out,wexact)
"""+anchor)
    compile(src,str(path),'exec')
    path.write_bytes((src.rstrip()+'\n'+STAMP+'\n').encode())
