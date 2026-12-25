"""Patch the shared ground sampler and the persistent terrain cache in 1.11.5."""
STAMP = '# Regional road relief v58'


def patch(server):
    def hook(name,*changes):
        path = server/name
        src = path.read_text('utf8')
        if STAMP in src:
            return
        for old,new in changes:
            if src.count(old)!=1:
                raise RuntimeError('Unexpected 1.11.5 ground sampler in '+name)
            src = src.replace(old,new)
        path.write_bytes(src.encode('utf8'))

    # Include the pre-cut sampler used to compute the deck hand-over, and let
    # the original tunnel and bridge constraints have the last word.
    anchor = 'def _block_arch_raise(tunnels, cell_fn, frame, la, lo, z, box):'
    hook('roads.py',(anchor,anchor+'  '+STAMP+"""
    if cell_fn is not None and os.environ.get('BNE_PS_FLATS') == 'russia':
        import roadrelief
        z = roadrelief.apply(frame, cell_fn, la, lo, z)"""))
    # ground_rules takes the first nine entries. Keep their positions intact.
    rules = 'repr(getattr(roadsmod, "ROADS_IN_GROUND", None))'
    db = '    db = getattr(airports, "db", None)'
    hook('blockcache.py',(db,'    import roadrelief  '+STAMP+'\n'+db),
         (rules,'('+rules+', roadrelief.cache_key())'))
