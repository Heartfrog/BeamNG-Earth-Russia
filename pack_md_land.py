"""Pack OSM tagged land, floodplain corridors and fruit/vine row outlines in spatial pages."""
from collections import defaultdict,Counter
from pathlib import Path
import json,zlib,struct,gzip,sys
import numpy as np
from PIL import Image,ImageDraw
sys.path[:0]=['server','.runtime/server']
import mdnorth

def pack():
    tiles=defaultdict(list)
    plots=defaultdict(list)
    counts=Counter()
    bit={name:1<<i for i,name in enumerate('avoid water wood vineyard orchard farm sun known park lawn cliff rock prut dniester river gagauzia'.split())}
    def xy(points):return np.rint((np.asarray(points)-[26.,45.])*[6600,9600]).astype('i')
    def register(k,p,holes=(),width=0):
        x,y=np.maximum(0,(p.min(0)-width)//256)
        X,Y=np.minimum([112,138],(p.max(0)+width)//256)
        for row in range(y,Y+1):
            for col in range(x,X+1):
                tiles[row*120+col].append((bit[k],p,holes,width))
    for ring in mdnorth.read('south_estates')[0][0]:register('gagauzia',xy(ring))
    with gzip.open('.runtime/md_green.json.gz','rt') as f:
        for line in f:
            kind,fid,pts,holes=json.loads(line)
            counts[kind]+=1
            p=xy(pts)
            width={'river':10,'prut':147,'dniester':148,'cliff':3}.get(kind)
            if width:
                for start in range(0,len(p)-1,32):
                    q=p[start:start+33]
                    register(kind,q,width=width)
                    if width>10:register('river',q,width=39)
                continue
            if kind=='farm' and (fid*2654435761%100)<(26 if pts[0][1]<46.78 else 13 if pts[0][1]>47.57 else 8):
                kind='sun'
            register(kind,p,[xy(h) for h in holes])
            # Engine row builder expects a single ring. Leave fields with holes to native placement.
            if kind in ('vineyard','orchard') and not holes and np.ptp(p,axis=0).min()>=2:
                lo,hi=p.min(0),p.max(0)
                if (hi-lo).max()>560:continue
                mid=(hi+lo)//512
                plots[int(mid[1]*120+mid[0])].append([kind,abs(fid)*2+(fid<0),np.rint(np.array(pts)*1e6).astype(int).tolist()])
    print(counts,len(tiles),sum(map(len,plots.values())),flush=True)
    buf=bytearray()
    index={'pages':{},'plots':{}}
    def store(key,table,b):
        start=len(buf)
        buf.extend(zlib.compress(b,6))
        index[table][str(key)]=[start,len(buf)]
    for key,features in tiles.items():
        offset=np.array([key%120,key//120])*256
        out=Image.new('I',(256,256))
        draw=ImageDraw.Draw(out)
        # Composite separate bits and cut only the current polygon's holes.
        bits=defaultdict(list)
        for m,p,h,w in features:bits[m].append((p,h,w))
        result=np.zeros((256,256),'<u2')
        for m,group in bits.items():
            out.paste(0,(0,0,256,256))
            for p,h,w in group:
                pts=(p-offset).ravel().tolist()
                if w:draw.line(pts,m,width=w,joint='curve')
                elif not h:draw.polygon(pts,m)
                else:
                    temp=Image.new('1',(256,256));d=ImageDraw.Draw(temp)
                    d.polygon(pts,1)
                    for ring in h:d.polygon((ring-offset).ravel().tolist(),0)
                    out.paste(m,(0,0,256,256),temp)
            result|=np.asarray(out,dtype='<u2')
        if result.any():store(key,'pages',result.tobytes())
    for key,fields in plots.items():store(key,'plots',json.dumps(fields,separators=(',',':')).encode())
    head=json.dumps(index,separators=(',',':')).encode()
    Path('server/data/md_land.bin').write_bytes(struct.pack('<I',len(head))+head+buf)
    print(len(buf))
if __name__=='__main__':pack()
