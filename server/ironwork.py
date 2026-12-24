"""Thin two-sided strips for open infills, shared by yard panels and roadside runs."""
import math

def style(seed):
    return ('solid','rail','solid','mesh','spear','solid')[(seed//37)%6]

def panel(emit,l,r,z,h,kind,lite=False,gate=False):
    # emit receives local XYZ vertices. Clip both diagonal families to the frame.
    def bar(x,y,X,Y,w,d=0):
        n=math.hypot(X-x,Y-y)
        if n<.002:return
        dx=(Y-y)*w/(2*n);dy=(x-X)*w/(2*n)
        p=[(x+dx,d,y+dy),(X+dx,d,Y+dy),(X-dx,d,Y-dy),(x-dx,d,y-dy)]
        emit(p);emit(p[::-1])
    base=z+.09
    cap=h-(.18 if kind=='spear' else .055)
    for y in (base,cap):bar(l,y,r,y,.07,.025)
    for x in (l+.022,r-.022):bar(x,base,x,cap,.05,.021)
    if kind=='mesh':
        step=.46 if lite else .225
        for sign in (1,-1):
            for j in range(-math.ceil((cap-base)/step),math.ceil((r-l)/step)+1):
                x=l+j*step
                X=min(r,x+cap-base);x0=max(x,l)
                if X<=x0:continue
                y=base if sign==1 else cap
                bar(x0,y+sign*(x0-x),X,y+sign*(X-x),.023 if lite else .014,sign*.008)
        if gate:bar(l,base,r,cap,.054,.033)
    else:
        n=max(2,round((r-l)/(.32 if lite else .17)))
        for i in range(1,n):
            x=l+(r-l)*i/n
            bar(x,base,x,h-.035 if kind=='spear' else cap,.045)
            if kind=='spear' and not lite:
                p=[(x-.06,0,h-.1),(x,0,h+.04),(x+.06,0,h-.1),(x,0,h-.14)]
                emit(p);emit(p[::-1])
        if kind=='spear':bar(l,cap-.19,r,cap-.19,.042,.017)
        if gate:
            if kind=='vine':
                mid=(l+r)/2;cy=(base+cap)/2
                for radius in (.32,.46):
                    pts=[(mid+radius*math.cos(t*math.pi/8),cy+radius*math.sin(t*math.pi/8)) for t in range(17)]
                    for a,b in zip(pts,pts[1:]):bar(*a,*b,.043,.046)
                for side in (-1,1):
                    bar(mid,cy+.46,mid+side*.68,cy,.04,.065)
                    bar(mid,cy-.46,mid+side*.68,cy,.04,.065)
                for z in (base+.2,cap-.2):bar(l,z,r,z,.043,.035)
            elif kind=='rail':bar(l,base,r,cap,.065,.035)
            else:
                mid=(l+r)/2;cy=(base+cap)/2
                for a in [-1,1]:
                    for b in [-1,1]:bar(mid+a*.38,cy,mid,cy+b*.44,.046,.034)
