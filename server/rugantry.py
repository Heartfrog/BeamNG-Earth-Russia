"""Overhead alternatives for an existing, tile-owned Russian direction sign."""
import logging
import numpy as np
import throughsigns, exitsigns as ex, dirsigns as ds
from busstationsign import merge

LOG=logging.getLogger('earthd.gantry')

def site(q,d,pav,decks,height):
    rows=[pav[i] for i in ex._near_rows(pav,q,4)]
    hit=ex._nearest(q,rows)
    if not hit or hit[0]>2.5:return
    _,_,sp,_,_,_,c,t=hit
    width=float(sp.width)
    if sp.link or sp.cls not in ('motorway','trunk','primary'):return
    minimum={'motorway':6.,'trunk':6.5,'primary':9.}[sp.cls]
    if width<(minimum if sp.oneway else max(10.5,minimum)) or width>32:return
    v=t*(sp.dir or 1) if sp.oneway else ex._travel(hit,d)
    if v@d<.96 or ex._on_deck(c,decks,width/2+4):return
    right=np.array([v[1],-v[0]])
    def support(side):
        for gap in (1.35,1.9,2.6):
            offset=side*(width/2+gap)
            foot=c+right*offset+v*.5
            if ex._clear(foot,1.,ex._outlines(pav)):return offset
    a,b=support(-1),support(1)
    if b is None:return
    if a is None:
        if not sp.oneway or width>12:return
        a=-width/2+.15
        poles=[b]
    else:poles=[a,b]
    bases=[height(c+right*i+v*.5) for i in poles]
    levels=[height(c+right*i) for i in np.linspace(-width/2,width/2,7)]
    if not np.isfinite(levels+bases).all() or np.ptp(levels)>1.6 or np.ptp(levels+bases)>3:return
    return c,v,width,a,b,poles,bases,max(levels)+6.1,sp.oneway

def draw(plan,faces,origin):
    c,v,width,a,b,poles,bases,bottom,oneway=plan
    m=throughsigns.Mesh([*origin,0.])
    m.centre=np.r_[c,bottom];m.face=np.r_[-v,0.];m.right=np.array([v[1],-v[0],0.])
    materials=[ds.METAL]
    room=width*.94 if oneway else width*.49
    gap=.34
    scale=min(1.65,(room-gap*(len(faces)-1))/sum(f[2] for f in faces))
    total=sum(f[2]*scale for f in faces)+gap*(len(faces)-1)
    left=(0 if oneway else width*.25)-total/2
    for key,_,w,h in faces:
        w*=scale;h*=scale
        materials.append(key)
        m.box((-.13,left,0),(-.02,left+w,h),0)
        m.rectangle(w,0,h,0,len(materials)-1,left+w/2)
        left+=w+gap
    r=.23 if len(poles)==2 else .35
    for x,z in zip(poles,bases):
        z-=bottom
        m.box((-.5-r,x-r,z-.36),(-.5+r,x+r,1.12),0)
        m.box((-.88,x-r,1.02),(-.12,x+r,1.14),0)
        m.box((-.56-r,x-r-.07,z-.46),(-.44+r,x+r+.07,z+.4),0)
    for depth in (-.19,-.81):
        for z in (.12,.98):
            m.box((depth-.06,a,z-.06),(depth+.06,b,z+.06),0)
    # Alternating diagonals on two sides of a shallow box truss.
    first_bar=len(m.mi)
    xs=np.linspace(a,b,int(np.ceil((b-a)/1.35))+1)
    for j,x in enumerate(xs):
        z=.12 if j%2 else .98
        m.box((-.82,x-.04,z-.04),(-.18,x+.04,z+.04),0)
        if j:
            for depth in (-.19,-.81):
                m.bar((depth,xs[j-1],1.1-z),(depth,x,z),.045)
    # throughsigns.bar uses the stock metal index 2. Remap only its triangles.
    m.mi[first_bar:]=[0]*(len(m.mi)-first_bar)
    return np.asarray(m.p),np.asarray(m.t),np.asarray(m.uv),materials,np.asarray(m.mi)

class Gantries:
    def __init__(self,frame,box,elev,pav,decks):
        self.frame,self.origin,self.pav,self.decks=frame,box[:2],pav,decks
        self.height=lambda p:ex._ground_z(frame,elev,p)
        self.mesh=None;self.faces={};self.sites=[]

    def add(self,q,d,make):
        try:
            if any(np.linalg.norm(q-p)<160 for p in self.sites):return False
            plan=site(q,d,self.pav,self.decks,self.height)
            if plan is None:return False
            faces=make(plan[2] if plan[-1] else plan[2]/2)
            mesh=draw(plan,faces,self.origin)
            self.mesh=merge(self.mesh,mesh)
            self.faces.update({key:path for key,path,_,_ in faces})
            self.sites.append(q)
            lat,lon,_=self.frame.enu_to_geodetic(*plan[0],0.)
            LOG.info('RU gantry %.5f %.5f width %.1f posts %d panels %d',lat,lon,plan[2],len(plan[5]),len(faces))
            return True
        except Exception:
            LOG.warning('Gantry unavailable, retaining roadside panel',exc_info=True)
            return False

    def junction(self,b,flat,style,kind,out,vfs,config):
        def panels(room):
            def face(rows):
                keys=sorted({key for _,marks,_ in rows for key,_ in marks})
                return ds._face(out,vfs,style,keys,kind,rows,config)
            turns=sorted(set(row[0] for row in flat))
            if len(turns)==2 and room>=9.5:
                pair=[face([row for row in flat if row[0]==t]) for t in turns]
                if sum(f[2] for f in pair)<=room:return pair
            return [face(flat)]
        return self.add(b[4:6],b[2:4],panels)
