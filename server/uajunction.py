"""Regional advance signs for simple, mapped major roundabouts."""
import hashlib,json
from pathlib import Path
import numpy as np
import islands,roads,dirsigns as ds,exitsigns as ex

def boards(md,frame,tx,ty,pav,profile):
    ring=islands.ring_fids(pav)
    if not ring:return
    connected=islands.ring_approaches(pav,ring)
    if len(connected)<3:return
    def key(fid):return str(fid).split(':',2)[-1] if str(fid).startswith('osm:w') else str(fid)
    routes=ds._route_rows(md,roads.cells_of_tile(frame,tx,ty,margin=215),{key(f) for f in connected})
    if not routes:return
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
                code=profile.parse(ref,net)
                if code:refs.append(code)
            arms.append((sp,line,length,ray/np.linalg.norm(ray),direction,min(refs,key=profile.shield,default='')))
        for sp,line,length,outgoing,way,_ in arms:
            if sp.cls not in ('primary','trunk','motorway') or way>0 or length<50 or sp.link:continue
            ahead=-outgoing
            exits={}
            for _,other,_,ray,d,ref in arms:
                if other is line or d<0:continue
                along=ray@ahead
                if along<-.52:continue
                side=0 if along>.76 else (1 if ray@[ahead[1],-ahead[0]]>0 else -1)
                if side in exits:break
                exits[side]=ref
            else:
                if len(exits)<2 or not any(exits.values()):continue
                q,v,_=ex._station(line,min(95,length-10))
                if -v@ahead>.88:yield q[:2],-v,sp,sorted(exits.items())

def face(arms,out,vfs,profile):
    style=profile.style
    from PIL import Image,ImageFont,ImageDraw
    import imagery
    colors={ref:style['plates'][profile.shield(ref)[1]][1] for _,ref in arms if ref}
    payload=json.dumps([arms,colors,style['board']['road']]).encode()
    key='bne_dir_'+profile.code.lower()+'_ring_'+hashlib.sha1(payload).hexdigest()[:14]
    path=Path(out)/(key+'.dds')
    if not path.exists():
        im=Image.new('RGB',(1024,1024),tuple(style['board']['road']['bg']))
        g=ImageDraw.Draw(im)
        g.rounded_rectangle((12,12,1011,1011),44,outline='white',width=14)
        g.line((512,934,512,723),'white',34)
        g.arc((340,398,684,742),112,450,'white',34)
        g.polygon([(460,751),(396,727),(433,686)],'white')
        for side,ref in arms:
            if side:
                x=512+side*395
                g.line((512+side*152,570,x,570),'white',34)
                g.polygon([(x+side*42,570),(x-side*25,520),(x-side*25,620)],'white')
                cx,cy=512+side*313,327
            else:
                g.line((512,415,512,234),'white',34)
                g.polygon([(512,192),(462,262),(562,262)],'white')
                cx,cy=512,111
            if ref:
                color=colors[ref]
                g.rounded_rectangle((cx-159,cy-59,cx+159,cy+59),14,fill=tuple(color),outline='white',width=7)
                font=ImageFont.truetype(ds.FONTS[1],86)
                if font.getlength(ref)>290:
                    font=ImageFont.truetype(ds.FONTS[1],int(86*290/font.getlength(ref)))
                g.text((cx,cy),ref,'white',font=font,anchor='mm')
        imagery.write_dds(str(path),np.asarray(im))
    return key,vfs+'/'+path.name,2.85,2.85
