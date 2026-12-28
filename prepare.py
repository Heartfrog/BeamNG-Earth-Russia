"""Build an isolated server from the user's matching BeamNG.Earth download."""
import hashlib, os, shutil, zipfile
from pathlib import Path

ROOT=Path(__file__).resolve().parent
RUN=ROOT/'.runtime'
BASE='BeamNG.Earth-1.11.5-beta'
SHA='a53f1684bae436d473dc218a38cf926d2fd031548525641bb7adf7ca30bf8f35'

def stock_sign_hook(path):
    """Allow the streaming layer to leave reviewed sign types to the regional mesh."""
    text=path.read_text('utf8')
    if '# Regional sign ownership v66' in text:
        return
    signature = 'def build_tile(md, frame, tx, ty, elev, context, decks=(), left_hand=False, mph=True, country=None):'
    anchor = '    signs = supported(signs, sys_row)'
    if text.count(signature)!=1 or text.count(anchor)!=1:
        raise RuntimeError('Unexpected 1.11.5 road sign hooks')
    text=text.replace(signature,signature[:-2]+', regional_rules=()):')
    text=text.replace(anchor,"""    if regional_rules:
        sys_row = dict(sys_row, off=set(sys_row.get("off",())) | set(regional_rules))
"""+anchor)
    compile(text,str(path),'exec')
    path.write_bytes((text.rstrip()+'\n# Regional sign ownership v66\n').encode())


def build():
    marker=RUN/'base-version'
    if not marker.exists() or marker.read_text()!=SHA:
        archive=next((d/(BASE+'.zip') for d in (ROOT,Path.home()/'Downloads') if (d/(BASE+'.zip')).is_file()),None)
        if not archive:raise SystemExit('Place '+BASE+'.zip alongside Start Russia.cmd or in Downloads.')
        with archive.open('rb') as f:
            if hashlib.file_digest(f,'sha256').hexdigest()!=SHA:
                raise SystemExit('The base ZIP does not match the supported 1.11.5 beta. No game files changed.')
        with zipfile.ZipFile(archive) as z:
            for info in z.infolist():
                if info.is_dir() or not info.filename.startswith(BASE+'/'):continue
                rel=info.filename[len(BASE)+1:]
                if not rel.startswith(('server/','local_models/','mod/beamng_earth/lua/')) and rel not in ('VERSION','apppaths.py'):continue
                target=RUN/rel
                if not target.resolve().is_relative_to(RUN.resolve()):raise ValueError(rel)
                target.parent.mkdir(parents=True,exist_ok=True)
                with z.open(info) as data,target.open('wb') as out:shutil.copyfileobj(data,out)
        marker.write_text(SHA)
    # Request Belarusian alternatives on fresh Overture road and locality cells.
    # Existing cache entries remain usable through the primary name fallback.
    data=RUN/'server/overture.py'
    source=data.read_text('utf8')
    # Keep the locality table schema identical when old and new cells meet.
    localized=(source.replace('population, {_NAME}, ',
                        r"""population, CASE WHEN country='BY' THEN coalesce(nullif(names.common['be'],''),names.\"primary\") ELSE names.\"primary\" END AS name, """)
               .replace('subtype, class, subclass, {_NAME}, {_SRC_OWN}',
                        "subtype, class, subclass, {_NAME}, names.common['be'] AS name_be, {_SRC_OWN}")
               .replace('"subclass", "name", "src_dataset", "src_record"',
                        '"subclass", "name", "name_be", "src_dataset", "src_record"',1))
    # Upgrade both stock and previously prepared Belarus runtimes exactly once.
    if "AS name_uk" not in localized:
        localized=(localized.replace("names.common['be'] AS name_be,", "names.common['be'] AS name_be, names.common['uk'] AS name_uk,")
                   .replace('"name_be", "src_dataset"', '"name_be", "name_uk", "src_dataset"')
                   .replace("CASE WHEN country='BY'",r"""CASE WHEN country='UA' THEN coalesce(nullif(names.common['uk'],''),names.\"primary\") WHEN country='BY'"""))
    if "AS name_ka" not in localized:
        localized=(localized.replace("names.common['uk'] AS name_uk,", "names.common['uk'] AS name_uk, names.common['ka'] AS name_ka,")
                   .replace('"name_uk", "src_dataset"', '"name_uk", "name_ka", "src_dataset"')
                   .replace("CASE WHEN country='UA'",r"""CASE WHEN country='GE' THEN coalesce(nullif(names.common['ka'],''),names.\"primary\") WHEN country='UA'"""))
    if "WHEN country='AM'" not in localized:
        localized=localized.replace("CASE WHEN country='GE'",r"""CASE WHEN country='AM' THEN coalesce(nullif(names.common['hy'],''),names.\"primary\") WHEN country='GE'""")
    if "AS name_az" not in localized:
        localized=(localized.replace("names.common['ka'] AS name_ka,", "names.common['ka'] AS name_ka, names.common['az'] AS name_az,")
                   .replace('"name_ka", "src_dataset"', '"name_ka", "name_az", "src_dataset"')
                   .replace("CASE WHEN country='AM'",r"""CASE WHEN country='AZ' THEN coalesce(nullif(names.common['az'],''),names.\"primary\") WHEN country='AM'"""))
    if "AS name_kk" not in localized:
        localized=(localized.replace("names.common['az'] AS name_az,", "names.common['az'] AS name_az, names.common['kk'] AS name_kk, names.common['ru'] AS name_ru,")
                   .replace('"name_az", "src_dataset"', '"name_az", "name_kk", "name_ru", "src_dataset"'))
    if "AS name_ky" not in localized:
        localized=(localized.replace("names.common['kk'] AS name_kk,", "names.common['kk'] AS name_kk, names.common['ky'] AS name_ky,")
                   .replace('"name_kk", "name_ru", "src_dataset"', '"name_kk", "name_ky", "name_ru", "src_dataset"'))
    if "AS name_tg" not in localized:
        localized=(localized.replace("names.common['ky'] AS name_ky,", "names.common['ky'] AS name_ky, names.common['tg'] AS name_tg,")
                   .replace('"name_ky", "name_ru", "src_dataset"', '"name_ky", "name_tg", "name_ru", "src_dataset"'))
    if "AS name_uz" not in localized:
        localized=(localized.replace("names.common['tg'] AS name_tg,", "names.common['tg'] AS name_tg, names.common['uz'] AS name_uz, names.common['kaa'] AS name_kaa,")
                   .replace('"name_tg", "name_ru", "src_dataset"', '"name_tg", "name_uz", "name_kaa", "name_ru", "src_dataset"'))
    if "AS name_tk" not in localized:
        localized=(localized.replace("names.common['kaa'] AS name_kaa,", "names.common['kaa'] AS name_kaa, names.common['tk'] AS name_tk,")
                   .replace('"name_kaa", "name_ru", "src_dataset"', '"name_kaa", "name_tk", "name_ru", "src_dataset"'))
    if localized!=source:data.write_text(localized,'utf8')
    # Town entry and exit plates share the base game's pole, shape and exit slash.
    entry=RUN/'server/townentry.py'
    original=entry.read_text('utf8')
    if "georgia.entry_lines" not in original:
        patched=original.replace("        lines = split_scripts(name)", """        lines = split_scripts(name)
        if country=='GE' and os.environ.get('BNE_PS_FLATS')=='russia':
            import georgia
            paired=georgia.entry_lines(name,local)
            if paired:lines,local=paired,''""")
        patched=patched.replace("    key = name if not local else name +", """    if country=='GE' and os.environ.get('BNE_PS_FLATS')=='russia':name='ge-pair1/'+name
    key = name if not local else name +""")
        if patched!=original:entry.write_text(patched,'utf8')
    # Keep the base vegetation masks, map layers, provenance and tile serialization.
    vegetation=RUN/'server/vegetation.py'
    original=vegetation.read_text('utf8')
    if 'amland.landscape(' not in original:
        key='        return ident\n\n    def _folder'
        anchor='        if natural.VEG_ON:              # (the sources, natural.S_*'
        if key not in original or anchor not in original:
            raise RuntimeError('Unsupported BeamNG.Earth vegetation module')
        patched=original.replace(key,"        if os.environ.get('BNE_PS_FLATS')=='russia':ident['amland']=1\n"+key)
        patched=patched.replace(anchor,"""        if (lon1>43.4 and lon0<46.7 and lat1>38.8 and lat0<41.35
                and os.environ.get('BNE_PS_FLATS')=='russia'):
            try:
                import amland
                tree,scatter,edge,planted,hedges,rows,bales=amland.landscape(
                    bounds,None if getattr(self._tl,"short",False) else lu,chm,blocked,paved,road,orchard,vines,lc,
                    tree,scatter,edge,planted,hedges,rows,bales)
            except Exception:
                self._short()
                log.exception('Armenian vegetation skipped')
"""+anchor)
        scatter='        sandy = np.flatnonzero(free & (u < pr + pb)'
        if scatter not in patched:raise RuntimeError('Unsupported vegetation scatter module')
        patched=patched.replace(scatter,"""        if (lon1>43.4 and lon0<46.7 and lat1>38.8 and lat0<41.35
                and os.environ.get('BNE_PS_FLATS')=='russia'):
            import amland
            amland.scatter_rates(lon,lat,cls,free,u,pb,pr)
"""+scatter)
        vegetation.write_text(patched,'utf8')
    # This also upgrades existing prepared installations with the Armenian hook.
    original=vegetation.read_text('utf8')
    if 'azland.landscape(' not in original:
        anchor='        if natural.VEG_ON:              # (the sources, natural.S_*'
        scatter='        sandy = np.flatnonzero(free & (u < pr + pb)'
        if anchor not in original or scatter not in original:raise RuntimeError('Unsupported vegetation module')
        patched=original.replace("ident['amland']=1","ident.update(amland=1,azland=1)")
        patched=patched.replace(anchor,"""        if (lon1>44.6 and lon0<51 and lat1>38.3 and lat0<42
                and os.environ.get('BNE_PS_FLATS')=='russia'):
            try:
                import azland
                tree,scatter,edge,planted,hedges,rows,bales=azland.landscape(
                    bounds,None if getattr(self._tl,'short',False) else lu,chm,blocked,paved,road,orchard,vines,lc,
                    tree,scatter,edge,planted,hedges,rows,bales)
            except Exception:
                self._short()
                log.exception('Azerbaijani vegetation skipped')
"""+anchor)
        patched=patched.replace(scatter,"""        if (lon1>44.6 and lon0<51 and lat1>38.3 and lat0<42
                and os.environ.get('BNE_PS_FLATS')=='russia'):
            import azland
            azland.scatter_rates(lon,lat,cls,free,u,pb,pr)
"""+scatter)
        vegetation.write_text(patched,'utf8')
    # Apply to both clean and previously prepared 1.11.5 runtimes.
    original=vegetation.read_text('utf8')
    if 'kzland.landscape(' not in original:
        patched=original
        def upgrade(old,new):
            nonlocal patched
            if patched.count(old)!=1:raise RuntimeError('Unsupported vegetation hook '+old[:48])
            patched=patched.replace(old,new)
        upgrade('ident.update(amland=1,azland=1)','ident.update(amland=1,azland=1,kzland=1)')
        anchor='        near_water = np.zeros(h.shape, bool) if _in_box('
        upgrade(anchor,"""        kz_region=(lon1>46.4 and lon0<87.5 and lat1>40.5 and lat0<55.6
                   and os.environ.get('BNE_PS_FLATS')=='russia')
        near_water = np.zeros(h.shape, bool) if kz_region or _in_box(""")
        anchor='        if orchard.any():'
        upgrade(anchor,"""        if kz_region:
            import kzland
            tree,lcls=kzland.canopy(tree,lcls,code,near_water[jj,ii],
                                    self._heights if self.dem is not None else None)
"""+anchor)
        anchor='        if natural.VEG_ON:              # (the sources, natural.S_*'
        upgrade(anchor,"""        if kz_region:
            tree,scatter,edge,planted,hedges,rows,bales=kzland.landscape(
                bounds,None if getattr(self._tl,'short',False) else lu,chm,blocked,paved,road,orchard,vines,lc,
                tree,scatter,edge,planted,hedges,rows,bales)
"""+anchor)
        anchor='        sandy = np.flatnonzero(free & (u < pr + pb)'
        upgrade(anchor,"""        if (lon1>46.4 and lon0<87.5 and lat1>40.5 and lat0<55.6
                and os.environ.get('BNE_PS_FLATS')=='russia'):
            import kzland
            kzland.scatter_rates(lon,lat,cls,free,u,pb,pr)
"""+anchor)
        # Keep near species and the matching distant crowns even with natural trees disabled.
        upgrade('        table[g] = c\n','''        table[g] = c
    table[G_BIRCH]=G_DECIDUOUS_CLUMP
    table[G_PINE]=table[G_FIR]=G_CONIFER_CLUMP
''')
        # The packed path records only NZ group indices by default. Carry extra species
        # to tile_groups as well, without altering the header of ordinary tiles.
        upgrade('if NZ_IDS[0] <= v <= NZ_IDS[-1]', 'if NZ_IDS[0] <= v')
        upgrade('    have = {int(g) for g in used}', '''    have = {int(g) for g in used}
    if have and max(have)>=len(names):
        names=list(GROUPS[:max(have)+1])''')
        vegetation.write_text(patched,'utf8')
    original=vegetation.read_text('utf8')
    if 'kgland.landscape(' not in original:
        patched=original
        def kg_hook(old,new):
            nonlocal patched
            if patched.count(old)!=1:raise RuntimeError('Unsupported Kyrgyz vegetation hook '+old[:48])
            patched=patched.replace(old,new)
        kg_hook('azland=1,kzland=1)', 'azland=1,kzland=1,kgland=1)')
        kg_hook('        near_water = np.zeros(h.shape, bool) if kz_region or', '''        kg_region=(lon1>69.1 and lon0<80.4 and lat1>39.1 and lat0<43.3
                   and os.environ.get('BNE_PS_FLATS')=='russia')
        near_water = np.zeros(h.shape, bool) if kg_region or kz_region or''')
        # Both canopy hooks need the original pixel indices. KG only adjusts species and size.
        anchor='        if kz_region:\n            import kzland'
        kg_hook(anchor,'''        if kg_region:
            import kgland
            kg_heights=self._heights if self.dem is not None else None
            kgland.canopy(tree,lcls,code,near_water[jj,ii],kg_heights)
'''+anchor)
        anchor='        if natural.VEG_ON:              # (the sources, natural.S_*'
        kg_hook(anchor,'''        if kg_region:
            planted,hedges=kgland.landscape(
                bounds,None if getattr(self._tl,'short',False) else lu,chm,blocked,paved,road,orchard,vines,lc,
                tree,scatter,edge,planted,hedges,rows,bales,kg_heights,near_water)
'''+anchor)
        anchor='        sandy = np.flatnonzero(free & (u < pr + pb)'
        kg_hook(anchor,'''        if (lon1>69.1 and lon0<80.4 and lat1>39.1 and lat0<43.3
                and os.environ.get('BNE_PS_FLATS')=='russia'):
            import kgland
            kgland.scatter_rates(lon,lat,cls,free,u,pb,pr)
'''+anchor)
        compile(patched,str(vegetation),'exec')
        vegetation.write_text(patched,'utf8')
    original=vegetation.read_text('utf8')
    if 'pamirland.sparse(' not in original:
        anchor='        if natural.VEG_ON:              # (the sources, natural.S_*'
        if original.count(anchor)!=1:raise RuntimeError('Unsupported vegetation layer hook')
        patched=original.replace('kzland=1,kgland=1)', 'kzland=1,kgland=1,pamir=1)')
        patched=patched.replace(anchor,'''        if (lon1>70.24 and lon0<75.18 and lat1>36.65 and lat0<39.49
                and os.environ.get('BNE_PS_FLATS')=='russia'):
            import pamirland
            scatter=pamirland.sparse(scatter,751)
            edge=pamirland.sparse(edge,752)
'''+anchor)
        compile(patched,str(vegetation),'exec')
        vegetation.write_text(patched,'utf8')
    original=vegetation.read_text('utf8')
    if 'tjland.landscape(' not in original:
        patched=original
        def tj_hook(old,new):
            nonlocal patched
            if patched.count(old)!=1:raise RuntimeError('Unsupported Tajik vegetation hook '+old[:48])
            patched=patched.replace(old,new)
        tj_hook('kgland=1,pamir=1)','kgland=1,pamir=1,tjland=1)')
        anchor='        road_cells = []\n        clump_roads = []'
        tj_hook(anchor,'''        tj_region=(lon1>67.2 and lon0<75.3 and lat1>36.5 and lat0<41.2
                   and os.environ.get('BNE_PS_FLATS')=='russia')
        if tj_region:
            tj_water=np.zeros(h.shape,bool)
            tj_stream=np.zeros(h.shape,bool)
'''+anchor)
        anchor='                road_cells.append(c2.layers.get("roads"))'
        tj_hook(anchor,'''                if tj_region:
                    _mask_near(c2.layers.get("water"),tj_water,chm,43.)
                    _mask_near(c2.layers.get("water"),tj_stream,chm,2.)
'''+anchor)
        anchor='        if kg_region:\n            import kgland'
        tj_hook(anchor,'''        if tj_region:
            import tjland
            tj_heights=self._heights if self.dem is not None else None
            tjland.canopy(tree,lcls,code,tj_water[jj,ii],tj_heights)
'''+anchor)
        anchor='        if natural.VEG_ON:              # (the sources, natural.S_*'
        tj_hook(anchor,'''        if tj_region:
            planted=tjland.landscape(bounds,lu,chm,blocked|tj_stream,paved,road,orchard,vines,lc,
                tree,scatter,edge,planted,hedges,rows,bales,
                None if getattr(self._tl,'short',False) else tj_heights,tj_water,clump_roads,extra)
'''+anchor)
        compile(patched,str(vegetation),'exec')
        vegetation.write_text(patched,'utf8')
    original=vegetation.read_text('utf8')
    if 'fergana.orchards(' not in original:
        anchor='        if natural.VEG_ON:              # (the sources, natural.S_*'
        if original.count(anchor)!=1 or original.count('pamir=1,tjland=1)')!=1:
            raise RuntimeError('Unsupported Uzbek orchard hook')
        patched=original.replace('pamir=1,tjland=1)','pamir=1,tjland=1,uzland=1)')
        patched=patched.replace(anchor,'''        if lon1>55.9 and lon0<73.25 and lat1>37 and lat0<45.7 and os.environ.get('BNE_PS_FLATS')=='russia':
            import fergana
            fergana.orchards(planted,lu,rows)
'''+anchor)
        compile(patched,str(vegetation),'exec')
        vegetation.write_text(patched,'utf8')
    original=vegetation.read_text('utf8')
    if 'uzland.landscape(' not in original:
        patched=original
        def uz_hook(old,new):
            nonlocal patched
            if patched.count(old)!=1:raise RuntimeError('Unsupported Uzbekistan vegetation hook '+old[:48])
            patched=patched.replace(old,new)
        if 'aral.thin(' in patched:
            uz_hook('''            if lon0<67 and lat1>40:
                import aral
                scatter=aral.thin(scatter,861)
                edge=aral.thin(edge,862)''','')
            uz_hook('tjland=1,uzland=1,aral=1)','tjland=1,uzland=1)')
        uz_hook('tjland=1,uzland=1)','tjland=1,uzland=2,aral=1)')
        anchor='        road_cells = []\n        clump_roads = []'
        uz_hook(anchor,'''        uz_region=(lon1>55.9 and lon0<73.25 and lat1>37. and lat0<45.7
                   and os.environ.get('BNE_PS_FLATS')=='russia')
        if uz_region:
            uz_water=np.zeros(h.shape,bool)
            uz_stream=np.zeros(h.shape,bool)
'''+anchor)
        anchor='                road_cells.append(c2.layers.get("roads"))'
        uz_hook(anchor,'''                if uz_region:
                    _mask_near(c2.layers.get("water"),uz_water,chm,39.)
                    _mask_near(c2.layers.get("water"),uz_stream,chm,3.)
'''+anchor)
        anchor='        if tj_region:\n            import tjland'
        uz_hook(anchor,'''        if uz_region:
            import uzland
            uz_heights=self._heights if self.dem is not None else None
            uzland.canopy(tree,lcls,code,uz_water[jj,ii],uz_heights)
'''+anchor)
        anchor='            fergana.orchards(planted,lu,rows)'
        uz_hook(anchor,anchor+'''
            planted,rows,scatter,edge,bales=uzland.landscape(
                bounds,lu,chm,blocked|uz_stream,paved,road,orchard,vines,lc,
                tree,scatter,edge,planted,hedges,rows,bales,
                None if getattr(self._tl,'short',False) else uz_heights,uz_water,clump_roads,extra)''')
        compile(patched,str(vegetation),'exec')
        vegetation.write_text(patched,'utf8')
    original=vegetation.read_text('utf8')
    if 'uzland.scatter_rates(' not in original:
        anchor='            kgland.scatter_rates(lon,lat,cls,free,u,pb,pr)'
        farm='            fergana.orchards(planted,lu,rows)'
        if original.count(anchor)!=1 or original.count(farm)!=1:
            raise RuntimeError('Unsupported Uzbek field and shrub hook')
        patched=original.replace(anchor,anchor+'''
        if lon1>55.9 and lon0<67 and lat1>40 and lat0<45.7 and os.environ.get('BNE_PS_FLATS')=='russia':
            import uzland
            uzland.scatter_rates(lon,lat,cls,free,u,pb,pr)''')
        patched=patched.replace(farm,farm+'\n            hedges=uzland.field_edges(hedges)')
        compile(patched,str(vegetation),'exec')
        vegetation.write_text(patched,'utf8')
    original=vegetation.read_text('utf8')
    if 'karakum.sparse(' not in original:
        anchor='            uzland.scatter_rates(lon,lat,cls,free,u,pb,pr)'
        if original.count(anchor)!=1:raise RuntimeError('Unsupported Karakum vegetation hook')
        patched=original.replace(anchor,anchor+'''
        if lon1>53 and lon0<63.4 and lat1>38.6 and lat0<41.7 and os.environ.get('BNE_PS_FLATS')=='russia':
            import karakum
            karakum.sparse(lon,lat,cls,free,pb,pr)''')
        compile(patched,str(vegetation),'exec')
        vegetation.write_text(patched,'utf8')
    original=vegetation.read_text('utf8')
    if 'tmland.landscape(' not in original:
        patched=original
        def tm_hook(old,new):
            nonlocal patched
            if patched.count(old)!=1:raise RuntimeError('Unsupported Turkmen vegetation hook '+old[:48])
            patched=patched.replace(old,new)
        tm_hook('uzland=2,aral=1)','uzland=2,aral=1,tmland=1)')
        anchor='        road_cells = []\n        clump_roads = []'
        tm_hook(anchor,'''        tm_region=(lon1>52 and lon0<66.9 and lat1>35.1 and lat0<43
                   and os.environ.get('BNE_PS_FLATS')=='russia')
        if tm_region:
            import tmland
            tm_region=tmland.intersects((lon0,lat0,lon1,lat1))
        if tm_region:
            tm_stream=np.zeros(h.shape,bool)
            tm_heights=self._heights if self.dem is not None else None
'''+anchor)
        anchor='                road_cells.append(c2.layers.get("roads"))'
        tm_hook(anchor,'''                if tm_region:
                    _mask_near(c2.layers.get("water"),tm_stream,chm,3.)
'''+anchor)
        anchor='        if uz_region:\n            import uzland'
        tm_hook(anchor,'''        if tm_region:
            tmland.canopy(tree,lcls,code,tm_heights)
'''+anchor)
        anchor="                None if getattr(self._tl,'short',False) else uz_heights,uz_water,clump_roads,extra)"
        tm_hook(anchor,anchor+'''
        if tm_region:
            planted,scatter,edge,hedges,bales=tmland.landscape(
                bounds,lu,chm,blocked|tm_stream,paved,road,orchard,vines,lc,
                tree,scatter,edge,planted,hedges,rows,bales,
                None if getattr(self._tl,'short',False) else tm_heights,clump_roads,extra)''')
        compile(patched,str(vegetation),'exec')
        vegetation.write_text(patched,'utf8')
    original=vegetation.read_text('utf8')
    if 'mdorchards.landscape(' not in original:
        anchor='        if natural.VEG_ON:              # (the sources, natural.S_*:'
        if original.count(anchor)!=1 or original.count('uzland=2,aral=1,tmland=1)')!=1:
            raise RuntimeError('Unsupported northern Moldova vegetation hook')
        original=original.replace('uzland=2,aral=1,tmland=1)','uzland=2,aral=1,tmland=1,mdnorth=1,mdcentral=1)')
        patched=original.replace(anchor,'''        if (lon1>26.55 and lon0<29.24 and lat1>47.57 and lat0<48.55
            and os.environ.get('BNE_PS_FLATS')=='russia' and not getattr(self._tl,'short',False)):
            import mdorchards
            planted=mdorchards.landscape(bounds,chm,blocked|road|paved|orchard|vines,lc,planted,
                (tree,scatter,edge,hedges,rows,bales,*extra),self._heights if self.dem is not None else None)
'''+anchor)
        compile(patched,str(vegetation),'exec')
        vegetation.write_text(patched,'utf8')
    # Upgrade previously prepared Moldova runtimes as well as fresh installs.
    original=vegetation.read_text('utf8')
    if 'mdsteppe.supplement(' not in original:
        anchor='        if natural.VEG_ON:              # (the sources, natural.S_*:'
        if original.count(anchor)!=1 or original.count('mdnorth=1')!=1:
            raise RuntimeError('Unsupported southern Moldova vegetation hook')
        original=original.replace('mdnorth=1)','mdnorth=1,mdcentral=1)').replace(
            'mdnorth=1,mdcentral=1)','mdnorth=1,mdcentral=1,mdsouth=1)')
        patched=original.replace(anchor,'''        if (lon1>27.65 and lon0<30.15 and lat1>45.4 and lat0<46.78
            and os.environ.get('BNE_PS_FLATS')=='russia' and not getattr(self._tl,'short',False)):
            import mdsteppe
            rows,tree,scatter,edge,bales=mdsteppe.supplement(bounds,chm,blocked|road|paved|orchard,
                vines,rows,tree,scatter,edge,bales,self._heights if self.dem is not None else None)
'''+anchor)
        compile(patched,str(vegetation),'exec')
        vegetation.write_text(patched,'utf8')
    original=vegetation.read_text('utf8')
    if 'mdland.landscape(' not in original:
        start=original.index('        if (lon1>26.55 and lon0<29.24 and lat1>47.57')
        end=original.index('        if natural.VEG_ON:              # (the sources, natural.S_*:',start)
        patched=original[:start]+'''        if md_region and not getattr(self._tl,'short',False):
            import mdorchards,mdsteppe
            md_heights=self._heights if self.dem is not None else None
            md_busy=blocked|road|paved|md_water
            planted=mdorchards.landscape(bounds,chm,md_busy|orchard|vines,lc,planted,
                (tree,scatter,edge,hedges,rows,bales,*extra),md_heights,list(mdland.fields(bounds,'orchard')))
            rows,tree,scatter,edge,bales=mdsteppe.supplement(bounds,chm,md_busy|orchard,
                vines,rows,tree,scatter,edge,bales,md_heights,list(mdland.fields(bounds,'vineyard')))
            planted,hedges,bales=mdland.landscape(bounds,chm,md_busy,orchard,vines,lc,tree,
                scatter,edge,hedges,rows,bales,planted,extra,md_heights,clump_roads)
'''+original[end:]
        for old,new in [
            ('mdsouth=1)','mdsouth=1,mdland=1)'),
            ('        road_cells = []', '''        md_region=(lon1>26.55 and lon0<30.22 and lat1>45.4 and lat0<48.55
                   and os.environ.get('BNE_PS_FLATS')=='russia')
        if md_region:
            import mdland
            md_water=np.zeros(h.shape,bool)
        road_cells = []'''),
            ('                road_cells.append(c2.layers.get("roads"))','''                if md_region:
                    _mask_near(c2.layers.get("water"),md_water,chm,3.)
                road_cells.append(c2.layers.get("roads"))'''),
            ('            tmland.canopy(tree,lcls,code,tm_heights)','''            tmland.canopy(tree,lcls,code,tm_heights)
        if md_region:
            mdland.canopy(tree,code)''')]:
            if patched.count(old)!=1:raise RuntimeError('Unsupported Moldovan vegetation hook '+old[:55])
            patched=patched.replace(old,new)
        compile(patched,str(vegetation),'exec')
        vegetation.write_text(patched,'utf8')
    import paintpatch
    paintpatch.patch(RUN/'server')
    import pavementpatch
    pavementpatch.patch(RUN/'server/roads.py')
    import reliefpatch
    reliefpatch.patch(RUN/'server')
    import detailpatch
    detailpatch.patch(RUN/'server/roads.py')
    import continuitypatch
    continuitypatch.patch(RUN/'server')
    import junctionpatch
    junctionpatch.patch(RUN/'server')
    pavementpatch.connect(RUN/'server/roads.py')
    pavementpatch.uz_widths(RUN/'server/roads.py')
    pavementpatch.arkadag(RUN/'server/roads.py')
    pavementpatch.turkmenistan(RUN/'server/roads.py')
    pavementpatch.fresh_paint(RUN/'server')
    stock_sign_hook(RUN/'server/roadsigns.py')
    for src in (ROOT/'server').rglob('*'):
        if src.is_file() and src.suffix in ('.py','.bin','.json'):
            dst=RUN/src.relative_to(ROOT)
            dst.parent.mkdir(parents=True,exist_ok=True)
            if not dst.exists() or src.read_bytes()!=dst.read_bytes():shutil.copyfile(src,dst)

if __name__=='__main__':build()
