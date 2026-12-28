"""Choose destinations for individual outbound arms. Local coordinates in metres."""
import logging
import numpy as np
import exitsigns as ex, russian
log=logging.getLogger('earthd.roundabout')

LANDMARKS={
    'MD':('GARA','AUTOGARĂ','STADION','SPITAL','PORT'),
    'TM':('WOKZAL','AWTOWOKZAL','STADION','HASSAHANA','DEŇIZ MENZILI'),
    'UZ':('VOKZAL','AVTOVOKZAL','STADION','SHIFOXONA','BANDARGOH'),
    'TJ':('ИСТГОҲИ РОҲИ ОҲАН','АВТОВОКЗАЛ','ВАРЗИШГОҲ','БЕМОРХОНА','БАНДАР'),
    'KG':('ТЕМИР ЖОЛ БЕКЕТИ','АВТОБЕКЕТ','СТАДИОН','ООРУКАНА','ПОРТ'),
    'KZ':('ТЕМІРЖОЛ ВОКЗАЛЫ','АВТОВОКЗАЛ','СТАДИОН','АУРУХАНА','ПОРТ'),
    'AZ':('Dəmiryol vağzalı','Avtovağzal','Stadion','Xəstəxana','Liman'),
    'RU':('ВОКЗАЛ','АВТОВОКЗАЛ','СТАДИОН','БОЛЬНИЦА','ПОРТ'),
    'BY':('ВАКЗАЛ','АЎТАВАКЗАЛ','СТАДЫЁН','БАЛЬНІЦА','ПОРТ'),
    'AM':('Կայարան','Ավտոկայան','Մարզադաշտ','Հիվանդանոց','Նավահանգիստ'),
    'GE':('სადგური','ავტოსადგური','სტადიონი','საავადმყოფო','პორტი'),
    'UA':('ВОКЗАЛ','АВТОВОКЗАЛ','СТАДІОН','ЛІКАРНЯ','ПОРТ')}
CATEGORIES={'train_station':0,'railway_station':0,'bus_station':1,'stadium':2,
            'hospital':3,'ferry_terminal':4,'airport':5,'airport_terminal':5,'international_airport':5}

def landmarks(md,keys,frame,profile):
    labels=LANDMARKS.get(profile.code,('',)*5)+(profile.airport,)
    seen=set()
    for key in keys:
        try:
            f=md.cell(key,layers=('places',),kind='prefetch').layers.get('places')
            if f is None or 'basic_category' not in f.attrs:continue
            xy=None
            for i in np.flatnonzero(np.isin(f.attrs['basic_category'],list(CATEGORIES))):
                if f.ids[i] in seen:continue
                seen.add(f.ids[i])
                if 'confidence' in f.attrs and not float(f.attrs['confidence'][i] or 0)>=.75:continue
                if 'operating_status' in f.attrs and 'closed' in str(f.attrs['operating_status'][i]).lower():continue
                if xy is None:xy=f.xy_in(frame)
                p=xy[f.coord_off[f.ring_off[f.part_off[i]]],:2]
                label=labels[CATEGORIES[f.attrs['basic_category'][i]]]
                import armenia
                ll=tuple(map(float,frame.enu_to_geodetic(*p,0.)[:2]))
                if label and (russian.borders().at(*ll) if profile.code in ('KZ','AZ','KG','TJ','UZ','TM','MD') else 'AM' if armenia.zone(*ll) else russian.country(*ll))==profile.code:
                    yield p,label
        except Exception:log.debug('No landmark cell for roundabout',exc_info=True)

def posted(md,frame,ends,profile):
    import ruguides
    if not getattr(md,'highway_signs',None):return {}
    y,x=ends.mean(0)[::-1]
    lat,lon,_=frame.enu_to_geodetic(x,y,0.)
    tags={}
    try:
        for obj in md.highway_signs.tags.query(lon-.01,lat-.005,lon+.01,lat+.005,{'exit'}):
            a=obj.get('exit') or {}
            if not a.get('ramp_id') or len(a.get('ramp',()))<2:continue
            line=ex._xy(frame,a['ramp'])
            if np.linalg.norm(ends-line[0],axis=1).min()>15:continue
            hit=ex._station(line,20)
            names,_=ruguides.posted(a.get('label',{}),profile)
            if hit and names:tags.setdefault(str(a['ramp_id']),[]).append((hit[1],names[0]))
    except Exception:log.debug('No exit records for roundabout',exc_info=True)
    return tags

def labels(md,frame,ends,arms,profile,points,places):
    result={}
    tags=posted(md,frame,ends,profile)
    outbound=[a for a in arms if a[4]>=0]
    for _,line,_,ray,_,_,fid in outbound:
        matches={name for d,name in tags.get(str(ex._way_id(fid)),()) if ray@d>.85}
        if len(matches)==1:result[fid]=matches.pop()
    # A mapped facility must front the actual outbound segment. Reject a close parallel exit.
    choices=[]
    for p,label in points:
        if np.linalg.norm(p-ends.mean(0))>650:continue
        nearest=[]
        for sp,line,_,ray,_,_,fid in outbound:
            hit=ex._nearest(p,[(fid,sp,line,sp.width)])
            if hit:nearest.append((hit[0],fid,(hit[6]-line[0,:2])@ray))
        nearest.sort()
        if not nearest:continue
        dist,fid,along=nearest[0]
        if along<35 or dist>55 or (len(nearest)>1 and nearest[1][0]<dist+20):continue
        choices.append((dist+along*.08,fid,label))
    for _,fid,label in sorted(choices):result.setdefault(fid,label)
    if not hasattr(places,'array') or not len(places.array):return result
    # A town is a directional hint, not a routing claim. Use only long, consistent departures.
    data=places.array
    xy=np.column_stack(frame.geodetic_to_enu(data[:,1],data[:,0],0.)[:2])
    delta=xy-ends.mean(0)
    dist=np.linalg.norm(delta,axis=1)
    eligible=np.flatnonzero((data[:,3]>=1)&(dist>1300)&(dist<42000))
    rays=[];ids=[]
    for sp,line,length,ray,_,_,fid in outbound:
        if length<80 or sp.cls not in ('motorway','trunk','primary','secondary','tertiary'):continue
        vec=ex._station(line,350)[0][:2]-line[0,:2]
        if np.linalg.norm(vec)<70:continue
        vec=vec/np.linalg.norm(vec)
        if vec@ray<.93:continue
        rays.append(vec);ids.append(fid)
    if not rays:return result
    ranked=[]
    for i in eligible:
        score=np.asarray(rays)@(delta[i]/dist[i])
        j=int(score.argmax())
        if score[j]<.98 or np.count_nonzero(score>.95)>1:continue
        name=profile.town(places.names[i])
        if places.cc[i]==profile.code and name:
            ranked.append((dist[i]*(1+20*(1-score[j])),ids[j],name))
    for _,fid,name in sorted(ranked):result.setdefault(fid,name)
    return result
