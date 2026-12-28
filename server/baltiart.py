"""Industrial and commercial bays. All walls follow the original footprint."""
import numpy as np
import moldova,mdnorth,mdcityart
COLORS='ffffff f4ead5 be9250 517674 313d48 615d56 c09e79 a56850 9aaba7 ddc39b 6795ac 383b3d ebe6d9 78513f b1aca2 45646a 964d3a dbba87 cdb798 7c938a'.split()
class Kit(mdcityart.Kit):
    def flush(self,m,mats):moldova.tj.Kit.flush(self,m,mats,COLORS,mdnorth.MAT)

def industrial(a,L,base,top,main,form,k):
    h=top-base
    brick=form in ('mill','workshop')
    count=max(1,round(L/(5.35+k%3*.63)))
    w=L/count
    shade=(7,16,6)[k//7%3] if brick else (14,8,9)[k//11%3]
    floors=min(5,max(1,round(h/(3.75 if form=='mill' else 5.9))))
    H=h/floors
    for i in range(count):
        x=i*w;X=x+w;c=x+.5*w
        roll=(k//101+37*i)%31
        for j in range(floors):
            z=base+j*H
            a.panel(x,X,0,z,z+H,29 if brick else 3,shade)
            if w<2:continue
            loading=not j and main and (i==count//2 or form=='depot' and i%3==0)
            if loading:
                D=min(w*.4,2.6)
                cap=z+min(H*.86,4.45)
                if a.lite:
                    a.panel(c-D,c+D,.08,z+.01,cap,26,(3,5,15,11)[roll%4])
                    continue
                a.box(c-D,c+D,.02,.17,z+.01,cap,26,(3,5,15,11)[roll%4])
                a.box(c-.048,c+.048,.17,.225,z+.02,cap,7,11)
                a.box(c-D-.11,c+D+.11,.01,.75,cap,cap+.16,7,5,True)
                if not a.lite and w>3:
                    for sign in (-1,1):
                        a.panel(c+sign*D*.5-.45,c+sign*D*.5+.45,.2,cap-.85,cap-.39,4,8)
            elif form=='depot':
                a.panel(x+.32,X-.32,.048,z+H*.55,z+H*.83,25,14)
            else:
                a.panel(x+.43,X-.43,.06,z+H*.21,z+H*.83,25 if roll%6 or form=='hall' else 26,0 if roll%4 else 8)
                if not a.lite:a.box(x+.31,X-.31,.02,.21,z+H*.19,z+H*.21,7,14)
                if roll%4==0 and not a.lite:a.panel(x+.35,X-.35,.03,z+.03,z+.17*H,15,14)
        if w>2 and not a.lite:
            a.block(x+.17,.17,.38,.38,base,top+.12,14 if not brick or form=='mill' else 7,28 if not brick else 29)
        if i%3==0 and not a.lite:a.block(X-.22,.22,.092,.17,base-.22,top,5)
    a.block(L/2,.16,L,.36,top-.33,top+.18,14)
    if main and L>=12:
        a.box(L*.5-2.9,L*.5+2.9,.02,.21,top+.12,top+1.33,24 if form=='depot' else 23)
        for x in (L*.5-2.55,L*.5+2.55):a.block(x,.02,.135,.15,top-.08,top+1.32,11)

def shops(a,L,base,top,n,main,form,k):
    count=max(1,round(L/(4.8+k%3*.3)))
    w=L/count;H=(top-base)/n
    wide=form=='department'
    accent=(15,16,19,2)[k//11%4]
    for i in range(count):
        x=i*w;X=x+w
        for f in range(n):
            z=base+H*f
            a.panel(x,X,0,z,z+H,28 if wide else 3,1 if wide else (14,9,8)[k%3])
            if w<2:continue
            if not f and (main or L>=9):
                entrance=i%3==1 or i==count//2
                if entrance:
                    a.panel(x+.18,x+w*.29,.04,z+.23,z+.68*H,8)
                    a.panel(x+w*.29,x+w*.71,.055,z+.06,z+.68*H,10)
                    a.panel(x+w*.71,X-.18,.04,z+.23,z+.68*H,8)
                else:a.panel(x+.21,X-.21,.05,z+.28,z+.68*H,8,8 if (i+k)%5 else 0)
                sign=(12,13,16,17,18,19)[(i+k)%6]
                if a.lite:
                    a.panel(x+.04,X-.04,.14,z+.69*H,z+.91*H,sign)
                    continue
                a.box(x+.04,X-.04,.06,.41,z+.69*H,z+.91*H,sign)
                a.box(x,X,.025,.86,z+H*.91,z+H*.962,7,accent,True)
                if not wide and (k+i)%3 and not a.lite:
                    q=[a.pt(*p) for p in [(x+.1,.88,z+.593*H),(X-.1,.88,z+.593*H),
                                          (X-.1,.05,z+.68*H),(x+.1,.05,z+.68*H)]]
                    a.q(q,11,accent);a.q(q[::-1],7,14)
                    a.panel(x+.1,X-.1,.88,z+.593*H-.14,z+.593*H,7,accent)
                if wide:a.block(x+.065,.62,.29,.31,base-.2,z+H*.926,14,28)
            elif wide and i in (0,count-1) and count>=4:
                a.box(x+.08,X-.08,.05,.42,z,z+H-.06,30+k%2)
            else:
                a.panel(x+.22,X-.22,.045,z+.18*H,z+.81*H,8)
                if a.lite:continue
                a.box(x+.16,X-.16,.01,.27,z+.09*H,z+.18*H,7,accent)
                if wide or form=='gallery':
                    for u in (.1,.5,.9):a.block(x+w*u,.32,.19,.56,z,z+H,1)
    a.block(L/2,.22,L,.48,top-.11,top+.24,1)
    if wide:a.block(L/2,.33,L,.48,top+.22,top+.62,accent)

def roof(a,s,r,top,k):
    import geurban
    if len(r)!=4 or not geurban.rectangle(r):return
    edges=np.roll(r,-1,axis=0)-r
    lengths=np.linalg.norm(edges,axis=1)
    i=int(lengths.argmax());L=lengths[i];D=min(lengths)
    if D<6 or L<11:return
    a.wall(r.mean(0),edges[i]/L)
    if s.north_form=='mill':
        a.block(-L*.28,0,L*.3,D*.64,top,top+3.75,7,29)
        for sign in (-1,1):
            x,X=-L*.4,-L*.16
            a.panel(x if sign==1 else X,X if sign==1 else x,sign*(D*.32+.05),top+.86,top+3.05,25)
        a.block(-L*.28,0,L*.3+.45,D*.64+.43,top+3.75,top+4,5)
    if s.north_form in ('workshop','hall','depot'):
        for x in np.linspace(-L*.32,L*.32,max(2,min(7,round(L/9)))):
            a.block(x,0,3.22,D*.56,top,top+1.36,14)
            a.panel(x-1.56,x+1.56,D*.28+.03,top+.18,top+1.25,25)
            a.block(x,0,3.53,D*.56+.33,top+1.36,top+1.55,5)
    if s.north_form in ('workshop','mill') and L>21 and k//11%4:
        x,y=L*.36,-D*.28
        h=min(19,L*.46)
        a.turn(x,y,[(top,1.04,7),(top+h*.62,.7,16),(top+h*.7,.68,1),(top+h*.8,.63,16),
                    (top+h*.9,.59,1),(top+h,.57,16),(top+h+.23,.6,11)],12)
    if s.north_form in ('gallery','department'):
        a.block(0,0,4.6,3.2,top,top+1.43,14,26)
        a.block(0,0,4.9,3.5,top+1.43,top+1.64,5)

def draw(m,s,r,z0,top,lite,mats):
    a=Kit(lite);k=moldova.shared.seed(s)
    base=top-s.height
    edges=np.roll(r,-1,axis=0)-r
    Ls=np.linalg.norm(edges,axis=1)
    front=s.front if s.front in range(len(r)) and Ls[s.front]>5 else int(Ls.argmax())
    for j,(p,u,L) in enumerate(zip(r,edges,Ls)):
        if L<.015:continue
        a.wall(p,u/L)
        a.panel(0,L,0,z0,base,28,5)
        if s.north_form in ('arcade','gallery','department'):
            shops(a,L,base,top,s.floors,j==front,s.north_form,k+j)
        else:industrial(a,L,base,top,j==front,s.north_form,k+j)
    roof(a,s,r,top,k)
    a.flush(m,mats)
