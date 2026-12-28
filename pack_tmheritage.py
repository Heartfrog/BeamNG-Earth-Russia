"""Placement bake. Save the four Overpass JSON responses below in .runtime/.
Requires Shapely 2 only when rebuilding the database.
"""
from pathlib import Path
from shapely import Polygon,Point,LineString,STRtree
QUERIES={
'heritage':'[out:json][timeout:150];area["ISO3166-1"="TM"][admin_level=2]->.tm;(nwr(area.tm)[amenity~"^(place_of_worship|community_centre|arts_centre|theatre|grave_yard)$"];nwr(area.tm)[historic~"^(tomb|memorial|monument|caravanserai|castle|fort)$"];nwr(area.tm)[building~"^(mosque|mausoleum|caravanserai|minaret)$"];nwr(area.tm)[landuse=cemetery];nwr(area.tm)[man_made=minaret];);out center;',
'detail':'[out:json][timeout:150];area["ISO3166-1"="TM"][admin_level=2]->.tm;(way(327404494);nwr(area.tm)[landuse=cemetery];nwr(area.tm)[amenity=grave_yard];nwr(area.tm)[historic=caravanserai];nwr(area.tm)[artwork_type~"statue|sculpture"][name~"horse|bedew|akhan|atlary|ahaltek|ýanardag|коней|коня|лошад",i];nwr(area.tm)[man_made=tower]["tower:type"=minaret];);out geom;',
'extra':'[out:json][timeout:150];area["ISO3166-1"="TM"][admin_level=2]->.tm;(way(area.tm)[landuse=cemetery];way(area.tm)[amenity=grave_yard];nwr(area.tm)[historic=memorial];nwr(id:4927117121,5601100725,9907628441,259557514,348129853);)->.p;(way(around.p:12)[highway];way(around.p:12)[building];way(area.tm)[amenity~"^(place_of_worship|community_centre)$"];way(area.tm)[historic=tomb];way(area.tm)[building~"^(mosque|mausoleum|minaret)$"];);out geom;',
'sites':'[out:json][timeout:100];('+''.join(kind+'('+bbox+')['+tag+'];' for bbox in ('37.62,62.12,37.695,62.22','42.28,59.115,42.335,59.19','37.93,58.173,38.004,58.23') for kind,tag in [('nwr','historic'),('way','building'),('nwr','tourism=attraction'),('way','barrier'),('way','highway')])+');out geom;'}
import json,numpy as np, math,collections
def read(n):return json.load(open('.runtime/tm'+n+'97.json',encoding='utf8'))['elements']
geo=read('sites')
detail=read('detail')
alltm=read('heritage')
def pts(e):
 if e['type']=='relation': e=max(e['members'],key=lambda m:len(m.get('geometry',[])))
 return np.array([[p['lat'],p['lon']] for p in e.get('geometry',[e]) if 'lat' in p])
def name(e):
 t=e.get('tags',{});return t.get('name:en',t.get('name',t.get('name:ru','')))

extra=read('extra')
ways={e['id']:e for e in extra+detail+geo if e['type']!='node'}
def dims(y):return np.array([111320*math.cos(math.radians(y)),111100])
def loc(e):
 p=pts(e)[:,::-1]
 c=(p.min(0)+p.max(0))/2
 return c,(p-c)*dims(c[1])
# Rough country projection for broad-phase obstacle checks only.
def proj(ll):return np.array(ll)*[85800,111100]
obstacles=[]
for e in ways.values():
 t=e.get('tags',{})
 if not ('highway' in t or 'building' in t):continue
 p=proj(pts(e)[:,::-1])
 if len(p)<2:continue
 if 'highway' in t:
  obstacles.append(LineString(p).buffer(1.8 if t['highway'] in ('footway','path','steps') else 6))
 elif len(p)>=4:obstacles.append(Polygon(p).buffer(1))
tree=STRtree(obstacles)
def free(g):return not len(tree.query(g,predicate='intersects'))

records=[]
def add(key,c,a,w,d,h,i):
 records.append([key,*np.round(c[::-1],7),round(float(a),2),round(float(w),2),round(float(d),2),round(float(h),2),i])
for i,k,a,w,d,h in [
 (294258369,'sanjar',3,33,32,38),(301324257,'greater',116,50,37,14),
 (309097658,'lesser',-75,25,22,10),(327393110,'turabek',-1,17,29,24),
 (327404492,'tekesh',-8,21,23,28),(327404494,'kutlug',0,12,12,60),
 (19538168,'dayahatyn',-18,110,110,12)]:
 add(k,loc(ways[i])[0],a,w,d,h,i)
for i in (355784073,355784074,355784075,355784076,355784077,355784078):
 c,p=loc(ways[i])
 r=np.array(Polygon(p).minimum_rotated_rectangle.exterior.coords)
 u,v=np.diff(r,axis=0)[:2]
 add('round' if i==355784073 else 'hall' if i==355784076 else 'rooms',c+r[:4].mean(0)/dims(c[1]),math.degrees(math.atan2(u[1],u[0])),np.linalg.norm(u)*.84,np.linalg.norm(v)*.84,5 if i==355784076 else 3.5,i)

for i in [355774568,301324263,327404510]:
 c,p=loc(ways[i])
 for start,end in zip(p,p[1:]):
  L=np.linalg.norm(end-start)
  if L<3:continue
  n=math.ceil(L/18)
  for j in range(n):
   a,b=[c+(start+(end-start)*t/n)/dims(c[1]) for t in (j,j+1)]
   if free(LineString(proj([a,b])).buffer(3.7)):
    add('rampart',(a+b)*.5,math.degrees(math.atan2(*(end-start)[::-1])),L/n,5,5.8 if i==355774568 else 4.1,i)
for i,h in [(327404500,4.5),(488372031,20),(1568607825,10)]:
 c,p=loc(ways[i])
 diameter=max(3,min(13,np.ptp(p,axis=0).mean()))
 add('minaret' if i==488372031 else 'stump',c,0,diameter,diameter,h,i)
for e in extra:
 i=e['id'];t=e.get('tags',{})
 if i in {294258369,327393110,327404492,327404494} or e['type']!='way':continue
 if t.get('building')=='mosque' or (t.get('religion')=='muslim' and t.get('amenity')=='place_of_worship' and t.get('building')=='yes'):k='mosque'
 elif t.get('historic')=='tomb' and t.get('building') in ('yes','mausoleum') and t.get('religion','muslim')=='muslim' and i!=189528843:k='tomb'
 elif i in (680404283,1464030090,1537468804):k='culture'
 else:continue
 c,p=loc(e)
 poly=Polygon(p)
 if poly.area<22:continue
 r=np.array(poly.minimum_rotated_rectangle.exterior.coords)
 u,v=np.diff(r,axis=0)[:2]
 if np.linalg.norm(u)<np.linalg.norm(v):u,v=v,u
 w,d=np.linalg.norm(u),np.linalg.norm(v)
 if d<4.8 or w>150 or w/d>3.8 or poly.area<w*d*.45:continue
 scale=min(.97,(poly.area/(w*d))**.5)
 h=min(61,max(7,d*.88)) if k=='mosque' else min(26,d*1.17) if k=='tomb' else min(17,max(8,d*.46))
 # UNESCO lists the remains of Beni Makhan within Ancient Merv.
 if i==301782690 or t.get('ruins')=='yes':k,h='rooms',2.2
 add(k,c+r[:4].mean(0)/dims(c[1]),math.degrees(math.atan2(u[1],u[0])),w*scale,d*scale,h,i)
for e in alltm:
 i=e['id'];t=e['tags'];p=e.get('center',e)
 c=np.array([p['lon'],p['lat']])
 if i in (4927117121,5601100725,259557514,348129853,9907628441):add('horse',c,0,8,6,14 if i==348129853 else 10,i)
 elif t.get('memorial')=='war_memorial' or i in (6307554385,7701391685,12595284703,264408750):
  if free(Point(proj(c)).buffer(2.5)):add('memory',c,0,4,3,7,i)

used=[]
for e in detail:
 t=e.get('tags',{})
 if e['type']!='way' or (t.get('landuse')!='cemetery' and t.get('amenity')!='grave_yard') or t.get('religion','muslim')!='muslim':continue
 c,p=loc(e)
 site=Polygon(p).buffer(-3)
 if site.is_empty:continue
 step=max(19,math.sqrt(site.area/22))
 x,y,X,Y=site.bounds
 count=0
 for dx in np.arange(x+7,X,step):
  for dy in np.arange(y+6,Y,step):
   if count>=8:break
   pt=Point(dx,dy)
   if not site.contains(pt) or site.boundary.distance(pt)<7:continue
   mid=c+[dx,dy]/dims(c[1])
   q=proj(mid)
   if not free(Point(q).buffer(8)) or any(abs(a-q[0])<15 and abs(b-q[1])<15 for a,b in used):continue
   used.append(q);count+=1
   add('enclosure',mid,0,11,8,3.5,e['id'])
print(collections.Counter(e[0] for e in records))
Path('server/data/tmheritage.json').write_bytes(json.dumps({'source':'© OpenStreetMap contributors, ODbL 1.0 https://www.openstreetmap.org/copyright','sites':records},separators=(',',':')).encode())
