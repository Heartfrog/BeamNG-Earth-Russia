"""Regional advance signs for simple, mapped major roundabouts."""
import hashlib,json,roundaboutnames,math
from pathlib import Path
import numpy as np
import islands,roads,dirsigns as ds,exitsigns as ex

def boards(md,frame,tx,ty,pav,profile,places=None):
    ring=islands.ring_fids(pav)
    if not ring:return
    connected=islands.ring_approaches(pav,ring)
    if len(connected)<3:return
    def key(fid):return str(fid).split(':',2)[-1] if str(fid).startswith('osm:w') else str(fid)
    keys=list(roads.cells_of_tile(frame,tx,ty,margin=215))
    routes=ds._route_rows(md,keys,{key(f) for f in connected})
    points=list(roundaboutnames.landmarks(md,keys,frame,profile)) if md is not None else []
    # Keep separate circles separate, including two in the same tile.
    segments=[p[[0,-1],:2] for fid,sp,p,w in pav if fid in ring]
    while segments:
        ends=segments.pop()
        while True:
            hit=next((j for j,s in enumerate(segments) if np.min(np.linalg.norm(ends[:,None]-s,axis=2))<1.5),None)
            if hit is None:break
            ends=np.vstack((ends,segments.pop(hit)))
        arms=[]
        for fid,sp,p,w in pav:
            if fid not in connected or len(p)<2:continue
            start,end=np.min(np.linalg.norm(p[[0,-1],None,:2]-ends,axis=2),axis=1)<1.5
            if start==end:continue
            line=p if start else p[::-1]
            point=ex._station(line,24)
            if not point:continue
            tip,_,length=point
            ray=tip[:2]-line[0,:2]
            if np.linalg.norm(ray)<4:continue
            direction=(sp.dir or 1)*(1 if start else -1) if sp.oneway else 0
            refs=[]
            for net,ref,a,b in routes.get(key(fid),()):
                if min(a,b)>.05 and start or max(a,b)<.95 and end:continue
                if net and net[:2].isalpha() and net[2:3]==':' and net[:2].upper()!=profile.code:continue
                if profile.code in ('GE','AM','AZ','KZ','KG','TJ','UZ','TM','MD'):
                    import georgia,amguides,azguides,kzguides,kgguides,tjguides,uzguides,tmguides,mdguides
                    refs.extend((mdguides if profile.code=='MD' else tmguides if profile.code=='TM' else uzguides if profile.code=='UZ' else tjguides if profile.code=='TJ' else kgguides if profile.code=='KG' else kzguides if profile.code=='KZ' else azguides if profile.code=='AZ' else amguides if profile.code=='AM' else georgia).routes(ref,net))
                    continue
                code=profile.parse(ref,net)
                if code:refs.append(code)
            arms.append((sp,line,length,ray/np.linalg.norm(ray),direction,min(refs,key=profile.shield,default=''),fid))
        if len(arms)<3:continue
        names=roundaboutnames.labels(md,frame,ends,arms,profile,points,places)
        for sp,line,length,outgoing,way,_,_ in arms:
            if sp.cls not in (('primary','trunk','motorway','secondary') if profile.code=='MD' else ('primary','trunk','motorway')) or way>0 or length<50 or sp.link:continue
            ahead=-outgoing
            departures=[]
            for _,other,_,ray,d,ref,fid in arms:
                if other is line or d<0:continue
                along=ray@ahead
                if along<-.85:continue
                angle=math.degrees(math.atan2(ray@[ahead[1],-ahead[0]],along))
                departures.append((angle,ref,names.get(fid,'')))
            departures.sort()
            if not 2<=len(departures)<=3:continue
            if not any(ref or name for _,ref,name in departures):continue
            angles=[a for a,_,_ in departures]
            if min(np.diff(angles))<30:continue
            # Three roads total give two choices. Also support three outbound choices.
            if len(angles)==3:
                if not (angles[0]<-30 and abs(angles[1])<46 and angles[2]>30):continue
                sides=(-1,0,1)
            elif abs(angles[0])<39 and angles[1]>39:sides=(0,1)
            elif abs(angles[1])<39 and angles[0]<-39:sides=(-1,0)
            elif angles[0]<-24 and angles[1]>24:sides=(-1,1)
            else:continue
            exits=[(side,ref,name) for side,(_,ref,name) in zip(sides,departures)]
            q,v,_=ex._station(line,min(95,length-10))
            if -v@ahead>.88:yield q[:2],-v,sp,exits

def face(arms,out,vfs,profile):
    import georgia,amguides,azguides,kzguides,kgguides,tjguides,uzguides,tmguides,mdguides
    language=mdguides if profile.code=='MD' else tmguides if profile.code=='TM' else uzguides if profile.code=='UZ' else tjguides if profile.code=='TJ' else kgguides if profile.code=='KG' else kzguides if profile.code=='KZ' else azguides if profile.code=='AZ' else amguides if profile.code=='AM' else georgia
    style=profile.style
    if profile.code=='MD':arms=[(s,r,mdguides.local(n,style.get('east'))) for s,r,n in arms]
    from PIL import Image,ImageFont,ImageDraw
    import imagery
    colors={ref:style['plates'][profile.shield(ref)[1]][1] for _,ref,_ in arms if ref}
    payload=json.dumps([arms,colors,style['board']['road']]).encode()
    if profile.code=='MD':payload+=str(mdguides.SHIELD_REV).encode()
    if style.get('kaa'):payload+=b'kaa1'
    if profile.code=='KG':payload+=b'kg1'
    if profile.code=='KZ':payload+=b'kz3'
    elif profile.code in ('GE','AM','AZ'):payload+=b'ge2'
    key='bne_dir_'+profile.code.lower()+'_ring_'+hashlib.sha1(payload).hexdigest()[:14]
    path=Path(out)/(key+'.dds')
    if not path.exists():
        im=Image.new('RGB',(1024,1024),tuple(style['board']['road']['bg']))
        g=ImageDraw.Draw(im)
        g.rounded_rectangle((12,12,1011,1011),44,outline='white',width=14)
        g.line((512,934,512,723),'white',34)
        g.arc((340,398,684,742),112,450,'white',34)
        g.polygon([(460,751),(396,727),(433,686)],'white')
        for side,ref,label in arms:
            if side:
                x=512+side*395
                g.line((512+side*152,570,x,570),'white',34)
                g.polygon([(x+side*42,570),(x-side*25,520),(x-side*25,620)],'white')
                cx,cy=(512+side*284,375) if profile.code in ('GE','AM','AZ','KZ','KG','TJ','UZ','TM','MD') else (512+side*262,398)
            else:
                g.line((512,415,512,290),'white',34)
                g.polygon([(512,245),(462,315),(562,315)],'white')
                cx,cy=512,(177 if profile.code in ('GE','AM','AZ','KZ','KG','TJ','UZ','TM','MD') else 161) if label else 111
            if profile.code in ('KZ','KG','TJ','UZ','TM','MD') and side:
                cy=432
                if label:(uzguides.local_pair if style.get('kaa') else language.pair)(g,cx,311 if ref else 365,label,358,124)
            elif label and profile.code in ('GE','AM','AZ','KZ','KG','TJ','UZ','TM','MD'):
                (uzguides.local_pair if style.get('kaa') else language.pair)(g,cx,(253 if ref else 313) if side else (71 if ref else 122),
                             label,371 if side else 885,85 if ref and not side else 134)
            elif label:
                width=426 if side else 906
                y=(286 if ref else 354) if side else (62 if ref else 132)
                font=ImageFont.truetype(ds.FONTS[1],68)
                lines=[label]
                if side and font.getlength(label)>width and ' ' in label:
                    cut=min((i for i,c in enumerate(label) if c==' '),key=lambda i:abs(i-len(label)/2))
                    lines=[label[:cut],label[cut+1:]]
                    y-=49
                longest=max(font.getlength(part) for part in lines)
                size=min(58 if len(lines)>1 else 68,int(68*width/max(1,longest)))
                font=ImageFont.truetype(ds.FONTS[1],max(1,size))
                for i,part in enumerate(lines):
                    g.text((cx,y+60*i),part,'white',font=font,anchor='mm')
            if ref:
                color=colors[ref]
                half=48 if profile.code in ('GE','AM','AZ','KZ','KG','TJ','UZ','TM','MD') and label else 59
                width=127 if profile.code in ('KZ','KG','TJ','UZ','TM','MD') and side else 159
                if profile.code=='MD':
                    if ref[0] in 'MR':
                        half=(70 if side else 58) if label else (74 if side else 72)
                        if not side and not label:cy=132
                    mdguides.plate(g,cx,cy,width,half,ref,style)
                    continue
                g.rounded_rectangle((cx-width,cy-half,cx+width,cy+half),14,fill=tuple(color),outline='white',width=7)
                if profile.code in ('GE','AM','AZ','KZ','KG','TJ','UZ','TM','MD'):
                    georgia.text(g,(cx,cy-4),ref,width*2-36,68 if half==48 else 80)
                    continue
                font=ImageFont.truetype(ds.FONTS[1],86)
                if font.getlength(ref)>290:
                    font=ImageFont.truetype(ds.FONTS[1],int(86*290/font.getlength(ref)))
                g.text((cx,cy),ref,'white',font=font,anchor='mm')
        imagery.write_dds(str(path),np.asarray(im))
    size=3.65 if any(name for _,_,name in arms) else 2.85
    return key,vfs+'/'+path.name,size,size
