"""Read only nearby OSM address columns through the mod's rate-limited block cache."""
import osmtags
class Source(osmtags.OsmTags):
    DIR='ru_addresses'
    def __init__(self,raw,fetcher):
        super().__init__(raw,fetcher,'https://data.openstreetmap.us/layercake/addresses.parquet')
    def read(self,key):
        kind='background'
        _,remote=self.version(kind)
        path='osm/addresses.parquet'
        files={path:remote}
        con,proto,_=self._reader._connect(files,kind)
        try:
            uri=f"'{proto}://{path}'"
            groups=self._groups(con,uri,remote,kind)
            a,b,c,d=key.bounds()
            ids=self._candidates(groups,(a,b,c,d))
            if not ids:return []
            if len(ids)>24:raise ValueError("Address query too broad")
            self._reader._fetch(files,{path:[r for i in ids for col in ('bbox','addr:street','addr:housenumber')
                                            for r in groups[i]['cols'][col]]},kind)
            where=' OR '.join(f"file_row_number BETWEEN {groups[i]['first']} AND {groups[i]['first']+groups[i]['n']-1}" for i in ids)
            return con.execute(f"""SELECT bbox.xmin,bbox.ymin,"addr:street","addr:housenumber"
                FROM read_parquet({uri},file_row_number=true) WHERE ({where}) AND
                bbox.xmin >= {a} AND bbox.xmin < {c} AND bbox.ymin >= {b} AND bbox.ymin < {d}""").fetchall()
        finally:con.close()

import asyncio,json,logging,os,time
from pathlib import Path
from functools import lru_cache
import mapcells
log=logging.getLogger('earthd.ruaddress')

def path(cache,key):
    return Path(cache)/'ru_plates_v1'/f'{key.x}_{key.y}.json'

def keys(frame,box):
    x,y,X,Y=box
    a,b,_=frame.enu_to_geodetic(x-90,y-90,0.)
    c,d,_=frame.enu_to_geodetic(X+90,Y+90,0.)
    return mapcells.cells_for_bbox(float(a),float(b),float(c),float(d))

def stamp(cache,frame,box):
    if not cache or os.environ.get('BNE_PS_FLATS')!='russia':return None
    import russian
    import azguides,kzguides,kgguides,tjguides,uzguides,tmguides,mdguides
    if not mdguides.interior(frame,box) and not tmguides.interior(frame,box) and not uzguides.interior(frame,box) and not tjguides.interior(frame,box) and not kgguides.interior(frame,box) and not kzguides.interior(frame,box) and not russian.interior(frame,box) and not azguides.interior(frame,box):return None
    return tuple(str(k) for k in keys(frame,box) if path(cache,k).is_file())

@lru_cache(48)
def load(file):
    return json.loads(file.read_bytes())

def save(cache,key,rows):
    import staging
    file=path(cache,key)
    file.parent.mkdir(parents=True,exist_ok=True)
    tmp=staging.tmp_for(str(file))
    Path(tmp).write_text(json.dumps(rows,ensure_ascii=False),encoding='utf8')
    staging.replace(tmp,str(file))

class Queue:
    """Single background reader. Refresh only the road tiles affected by new data."""
    def __init__(self,server):
        from concurrent.futures import ThreadPoolExecutor
        self.server=server
        md=server.mapdata
        self.cache=md.cache_dir
        self.source=Source(md.raw_dir,md.fetcher)
        self.pool=ThreadPoolExecutor(1,thread_name_prefix='ru-addresses')
        self.done=set();self.pending={};self.retry=0

    def fetch(self,key):
        import russian
        import azerbaijan,kazakhstan,kyrgyzstan,tajikistan,uzbekistan,turkmenistan
        cc='TM' if turkmenistan.zone(*key.center()) else 'UZ' if uzbekistan.zone(*key.center()) else 'TJ' if tajikistan.zone(*key.center()) else 'KG' if kyrgyzstan.zone(*key.center()) else 'KZ' if kazakhstan.zone(*key.center()) else 'AZ' if azerbaijan.zone(*key.center()) else russian.country(*key.center())
        if not cc:return 0
        if path(self.cache,key).exists():return 0
        rows=[r for r in self.source.read(key) if r[2] and r[3]]
        if rows:
            codes=russian.borders().codes_at([(r[1],r[0]) for r in rows])
            rows=[r for r,c in zip(rows,codes) if c==cc]
        save(self.cache,key,rows)
        log.info('OSM addresses %s count %d',key,len(rows))
        return len(rows)

    def want(self,conn,aid,tiles,anchor):
        if time.monotonic()<self.retry:return
        loop=asyncio.get_running_loop()
        geo=getattr(conn.roads,'geo',False)
        for tile in tiles:
            for key in self.server.fuel_cells(aid,anchor.frame,tile,geo):
                import russian
                import azerbaijan,kazakhstan,kyrgyzstan,tajikistan,uzbekistan,turkmenistan
                if key in self.done or not (turkmenistan.zone(*key.center()) or uzbekistan.zone(*key.center()) or tajikistan.zone(*key.center()) or kyrgyzstan.zone(*key.center()) or kazakhstan.zone(*key.center()) or russian.contains(*key.center()) or azerbaijan.zone(*key.center())):continue
                if key not in self.pending:
                    if len(self.pending)>=6:continue
                    self.pending[key]=set()
                    self.pool.submit(self.fetch,key).add_done_callback(
                        lambda f,k=key:loop.call_soon_threadsafe(self.ready,k,f))
                self.pending[key].add((conn,aid))

    def ready(self,key,f):
        waiting=self.pending.pop(key,set())
        try:n=f.result()
        except Exception as e:
            self.retry=time.monotonic()+180
            log.warning('OSM addresses unavailable %s: %s',key,e)
            return
        self.done.add(key)
        if not n:return
        for conn,aid in waiting:
            anchor=self.server.anchors.get(aid)
            tr=getattr(conn,'roads',None)
            geo=getattr(tr,'geo',False)
            if anchor and tr and (geo or tr.aid==aid):
                current=tr.sent|tr.building if geo else tr.sent
                changed={t for t in current if key in self.server.fuel_cells(aid,anchor.frame,t,geo)}
                if changed:tr.again(changed)
