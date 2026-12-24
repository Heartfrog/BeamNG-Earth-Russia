"""Seeded detail for Russian residential streets. No new roadside spawn points."""
import zlib
import russian

def roll(fid,salt):
    return zlib.crc32(f'{salt}/{fid}'.encode())%100

def species(zone,fid):
    n=roll(fid,'grove')
    if zone=='GE_Highland':return 'fir' if n<41 else 'pine' if n<66 else 'deciduous'
    if zone in ('GE_Adjara','GE_West'):return 'oak' if n<23 else 'deciduous'
    if zone in ('GE_Tbilisi','GE_East'):return 'poplar' if n<36 else 'pine' if n<49 else 'deciduous'
    if zone=='Polissia':return 'pine' if n<39 else 'birch' if n<62 else 'oak' if n<80 else 'deciduous'
    if zone=='Carpathians':return 'fir' if n<38 else 'pine' if n<53 else 'deciduous'
    if zone in ('Dnipro','Petrykivka','Podillia'):return 'oak' if n<27 else 'poplar' if n<49 else 'deciduous'
    if zone=='BlackSea':return 'poplar' if n<32 else 'deciduous'
    if zone=='Belarus':return 'birch' if n<34 else 'oak' if n<52 else 'poplar' if n<74 else 'deciduous'
    if zone in ('North','Karelia','Siberia'):
        return 'birch' if n<36 else 'pine' if n<57 else 'fir' if n<68 else 'deciduous'
    if zone in ('South','Coast'):
        return 'poplar' if n<33 else 'oak' if n<53 else 'deciduous'
    if zone in ('Pacific','Sakhalin'):
        return 'birch' if n<24 else 'pine' if n<42 else 'poplar' if n<57 else 'deciduous'
    return 'birch' if n<31 else 'poplar' if n<53 else 'oak' if n<60 else 'deciduous'

def plant(rows,generated,frame,box):
    if not generated:return
    lat,lon,_=frame.enu_to_geodetic((box[0]+box[2])/2,(box[1]+box[3])/2,0.)
    zone=russian.zone(float(lat),float(lon))
    for row in rows:
        if row[0]!='deciduous':continue
        fid=generated.get(tuple(row[1:5]))
        if fid is not None:row[0]=species(zone,fid)

def paving(walk):
    # Preserve mapped surfaces, plaza treatments, medians and tactile markings.
    if (walk.get('fid') is None or 'pts' not in walk or walk.get('town_mat',1)!=1
        or any(walk.get(k) for k in ('surface','brick','mat','median','europe'))):return
    n=roll(walk['fid'],'pavement')
    if n<24:return 'slabs'
    if n<38:return 'light_asphalt'

def drying_rack(block,k,detail):
    # The posts share the courtyard pad. The lightweight lines and washing are visual only.
    for x in (-2.35,2.35):
        block(x-.12,x+.12,.92,1.16,.04,.25,2,11)
        block(x-.045,x+.045,.995,1.085,.25,2.02,4)
        block(x-.055,x+.055,.41,1.67,2.02,2.1,4)
    if not detail:return
    for y in (.48,1.04,1.60):
        block(-2.30,2.30,y-.012,y+.012,2.055,2.075,1)
    if (k//100)%3==0:return
    for i,(x,y,w,h) in enumerate([(-2,.48,.68,.91),(-1.12,.48,1.14,1.28),(.25,1.60,.85,1.01),(1.32,1.60,.53,.74)]):
        c=(0,6,0,5,2,8)[(k//1000+i)%6]
        block(x,x+w,y-.018,y+.018,2.06-h,2.05,c)
        block(x,x+w,y-.023,y+.023,2.12-h,2.16-h,0 if c else 6)
