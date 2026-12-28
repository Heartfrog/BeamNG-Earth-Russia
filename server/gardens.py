"""Seeded rear-yard furnishings. Dimensions in metres, local X parallel to street."""
import random
import numpy as np
import village

def layout(s):
    if getattr(s,"md_zone",None):
        import moldova
        return moldova.layout(s)
    c,u,width,offset,angle,seed,profile,sides=s.ps_yard[:8]
    if not sides or ((getattr(s,"uz_zone",None) or getattr(s,"tm_zone",None)) and len(sides)<3):return []
    rng=random.Random(seed^0xDA4A)
    ge=(getattr(s,'ru_zone',None) or '').startswith('GE_')
    if rng.random()<(.035 if ge else .13):return []
    n=np.array([-u[1],u[0]])
    depth=sides[0][2]
    gap=depth-max((s.ring-c)@n)
    available=gap-.90
    if available<.76:return []
    if getattr(s,'tm_zone',None):
        import turkmenistan
        return turkmenistan.outbuildings(s,c,u,n,width,depth,available,seed)
    if getattr(s,'uz_zone',None) or getattr(s,'tj_zone',None):
        import tajikistan
        return tajikistan.outbuildings(s,c,u,n,width,depth,available,seed)
    if getattr(s,'kg_zone',None):
        import kyrgyzstan
        return kyrgyzstan.outbuildings(s,c,u,n,width,depth,available,seed)
    if getattr(s,'kz_zone',None):
        import kazakhstan
        return kazakhstan.outbuildings(s,c,u,n,width,depth,available,seed)
    kinds=[]
    if available>=1.32 and rng.random()<.66:
        kinds.append(rng.choice(['shed','glass']))
    if not kinds or rng.random()<.73:kinds.append('beds')
    if width>13 and available>2 and len(kinds)==2 and rng.random()<.28:
        kinds.append('glass' if kinds[0]=='shed' else 'shed')
    if ge and available>=1.32 and width>=8 and rng.random()<.74:
        kinds=['vine','beds']+(['beds'] if width>14 else [])
    rng.shuffle(kinds)
    sign=rng.choice([-1,1])
    edge=width/2-rng.uniform(.48,.95)
    result=[]
    for kind in kinds:
        w,d={'vine':(3.55,2.12),'shed':(2.32,1.78),'glass':(3.12,1.85),'beds':(rng.uniform(2.1,3.65),rng.uniform(1.1,2.15))}[kind]
        d=min(d,available)
        if edge-w< -width/2+.48:break
        x=sign*(edge-w/2)
        y=depth-.4-d/2
        if getattr(s,'ru_zone',None) in ('Coast','South'):
            if kind=='shed':kind='kitchen'
            elif kind=='glass':kind='vine'
        result.append((kind,c+u*x+n*y,u,w,d,rng.randrange(1<<24)))
        edge-=w+rng.uniform(.56,1.25)
    return result

def fit(active,frame,x0,y0,ground):
    jobs=[(s,obj) for s in active if s.ps_yard for obj in layout(s)]
    if not jobs:return
    points=[]
    for s,(kind,p,u,w,d,seed) in jobs:
        n=np.array([-u[1],u[0]])
        points.extend([p+x*u*w/2+y*n*d/2 for x,y in ((-1,-1),(1,-1),(1,1),(-1,1),(0,0))])
    xy=np.asarray(points)
    la,lo,_=frame.enu_to_geodetic(xy[:,0]+x0,xy[:,1]+y0,0.)
    zs=np.asarray(frame.geodetic_to_enu(la,lo,np.asarray(ground(la,lo),float))[2]).reshape(-1,5)
    for (s,obj),z in zip(jobs,zs):
        if not np.isfinite(z).all() or np.ptp(z)>(.14 if obj[0]=='beds' else .36):continue
        if len(s.ps_yard)==8:s.ps_yard=(*s.ps_yard,[])
        s.ps_yard[8].append((*obj,float(z.mean())))

def draw(m,objects,lite,materials):
    colors=[(255,255,255),(155,142,128),(163,214,215),(220,240,240),(104,68,40),(76,126,46),(123,161,54),(55,102,57),(98,110,103)]
    tokens=[(materials.index(village.MAT),(*col,255)) for col in colors]
    faces=[]
    for kind,c,u,w,d,seed,z in objects:
        rng=random.Random(seed)
        def pt(x,y,h):return (c[0]+x*u[0]-y*u[1],c[1]+x*u[1]+y*u[0],z+h)
        def quad(p,i,t=8):
            uv=[((t%4+.06+.88*x)/4,1-(t//4+.94-.88*y)/4) for x,y in ((0,0),(1,0),(1,1),(0,1))]
            faces.append((p,uv,i))
        def box(x,y,W,D,h,H,i,t=8):
            low=[pt(x,y,h),pt(x+W,y,h),pt(x+W,y+D,h),pt(x,y+D,h)]
            high=[(a,b,Z+H-h) for a,b,Z in low]
            for k in range(4):quad([low[k-1],low[k],high[k],high[k-1]],i,t)
            quad(high,i,t)
        a,b=w/2,d/2
        if kind in ('kitchen','vine'):
            for xx in (-a,a-.1):
                for yy in (-b,b-.1):box(xx,yy,.1,.1,-.19,2.06,4)
            if kind=='kitchen':
                box(-a,b-.15,w,.15,-.18,2.06,1)
                box(-a,b-.58,w,.55,-.15,.9,1)
                box(-a-.06,-b-.06,w+.12,d+.12,2.06,2.24,1,6)
                box(-a+.15,b-.53,.33,.32,.9,2.64,4)
            else:
                for i in range(6):
                    box(-a+w*i/6,-b,w/6-.02,d,2.02,2.16+rng.random()*.16,rng.choice([5,6,7]))
                for xx in (-a,a-.16):box(xx,-b,.16,d,.9,2.04,5)
        elif kind=='shed':
            box(-a,-b,w,d,-.22,1.91,1,rng.choice([0,1,2,3]))
            tile=rng.choice([6,7,11])
            box(-a-.095,-b-.1,w+.19,d+.2,1.91,2.04,1,tile)
            if not lite:
                quad([pt(x,-b-.022,h) for x,h in [(-.91,0),(-.08,0),(-.08,1.76),(-.91,1.76)]],1,15)
                quad([pt(x,-b-.027,h) for x,h in [(.18,.91),(.91,.91),(.91,1.51),(.18,1.51)]],0,12)
                for x in [-a,a-.07]:box(x,-b-.04,.07,.05,-.12,1.91,8)
        elif kind=='glass':
            # Frosted polycarbonate tunnel with external hoops and an end door.
            profile=[(-b,-.21),(-b,1.15),(-.72*b,1.69),(-.24*b,1.92),(.24*b,1.92),(.72*b,1.69),(b,1.15),(b,-.21)]
            for (y,h),(Y,H) in zip(profile,profile[1:]):
                quad([pt(-a,y,h),pt(a,y,h),pt(a,Y,H),pt(-a,Y,H)],2)
                if not lite:
                    for x in [-a,-a/3,a/3,a-.045]:
                        quad([pt(X,V*1.014,Z+.014) for X,V,Z in [(x,y,h),(x+.045,y,h),(x+.045,Y,H),(x,Y,H)]],8)
            for side in [-1,1]:
                x=a*side
                for j in range(3):
                    q=[pt(x,*profile[k]) for k in (j,-1-j,-2-j,j+1)]
                    quad(q if side==1 else q[::-1],3)
                if not lite:
                    q=[pt(x+side*.018,y,h) for y,h in [(-.39,0),(.39,0),(.39,1.63),(-.39,1.63)]]
                    quad(q if side==1 else q[::-1],2,14)
        else:
            rows=max(2,round(d/.54))
            for i in range(rows):
                y=-b+i*d/rows
                box(-a,y,w,d/rows-.105,-.1,.105,4)
                color=rng.choice([5,6,7])
                if rng.random()<.12:continue
                h=rng.uniform(.20,.39)
                mid=y+d/rows*.5-.05
                for side in [-1,1]:
                    q=[pt(-a+.1,mid+side*.13,.105),pt(a-.1,mid+side*.13,.105),pt(a-.17,mid,h),pt(-a+.17,mid,h)]
                    quad(q if side==-1 else q[::-1],color)
    if faces:
        p,uv,ids=zip(*faces)
        m.quads(np.array(p,float),np.array(uv,float),np.array(ids,np.int64),tokens)
