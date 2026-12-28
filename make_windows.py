"""Bake RGB light masks from the same tile layouts as the regional facade kits."""
from pathlib import Path
import json
import random
import numpy as np
from PIL import Image

ROOT=Path(__file__).resolve().parent
OUT=ROOT/'textures'
CONFIG=ROOT/'server/ps_assets/night.json'
NAMES={}


class Sheet:
    def __init__(self,key,nits=108,rate=.52,grid=4,aliases=(),office=False):
        self.key=key
        self.grid=grid
        self.random=random.Random('windows/'+key)
        self.maps=np.zeros((3,grid*256,grid*256,3),np.uint8)
        self.cells=set()
        self.nits=nits
        self.rate=rate
        self.aliases=aliases
        self.office=office
        self.index=0

    def room(self,tile,rect=(20,22,492,482),cols=2,bars=(),*,arch=False,level=1.):
        # Coordinates in a 512-unit cell. No daytime image is changed or sampled.
        self.cells.add(tile)
        r=self.random
        self.index+=1
        x,y,X,Y=rect
        a,b,c,d=[int(round(v/2)) for v in rect]
        h,w=d-b,c-a
        v,u=np.mgrid[:h,:w]
        u=(u+.5)/w
        v=(v+.5)/h
        tint=r.choice([(255,196,129),(255,225,181),(247,176,105),(237,226,205),(255,203,147),
                       (186,211,241)] if not self.office else [(177,210,244),(212,224,236),(255,226,185)])
        # Soft upper light and darker curtain folds, sill and interior silhouettes.
        light=(.75+.18*np.cos(v*3.4)+.09*np.cos(u*7.4+r.random()*6))
        light*=level*r.uniform(.68,1.)
        if r.random()<.65:
            curtain=u<r.uniform(.12,.43) if r.random()<.5 else u>r.uniform(.57,.88)
            light*=np.where(curtain,.55+.10*np.cos(u*83),1.)
        if r.random()<.44:
            light[v<r.uniform(.12,.43)]*=.43
        for j in range(r.randrange(1,5)):
            left=r.random()
            light[(u>left)&(u<left+r.uniform(.06,.32))&(v>r.uniform(.70,.94))]*=.37
        if arch:
            light[((u-.5)*2)**2+(np.minimum(v-.44,0)/.44)**2>1]=0
        for j in range(1,cols):
            light[np.abs(u-j/cols)<max(.65/w,4/(X-x))]=0
        for line in bars:
            light[np.abs(v-(line-y)/(Y-y))<max(.65/h,5/(Y-y))]=0
        rgb=np.clip(light[:,:,None]*tint,0,255)
        y0,x0=divmod(tile,self.grid)
        dest=self.maps[:,y0*256+b:y0*256+d,x0*256+a:x0*256+c]
        # Each successive map retains a subset of the evening rooms.
        last=(self.index+sum(map(ord,self.key)))%6
        dest[0]=rgb
        if last<(3 if self.office else 4):dest[1]=rgb*.88
        if last<(1 if self.office else 2):dest[2]=rgb*.74

    def panes(self,tile,nx,ny,bottom=.90,fill=.58):
        for row in range(ny):
            for col in range(nx):
                if self.random.random()>fill and (col,row)!=(0,0):continue
                self.room(tile,(col*512/nx+6,row*512/ny+5,(col+1)*512/nx-6,(row+bottom)*512/ny-4),1)

    def save(self):
        base='bne_n63_'+self.key
        # A few regional kits have just one glazed cell. Dim it in stages
        # instead of switching off the entire neighbourhood at once.
        for i in (1,2):
            if not self.maps[i].any():
                self.maps[i]=self.maps[i-1]*.45
        maps=[]
        for step,data in enumerate(self.maps):
            file=base+('_evening','_late','_dawn')[step]+'.color.png'
            size=len(data)//2
            Image.fromarray(data).resize((size,size),Image.Resampling.BOX).save(OUT/file,optimize=True)
            maps.append(file)
        for name in (self.key,*self.aliases):
            NAMES['bne_'+name]=dict(grid=self.grid,cells=sorted(self.cells),rate=self.rate,nits=self.nits,maps=maps)


def uzbek_windows():
    # Same six window tiles as the Kyrgyz sheet, occupying the left half of an 8 x 4 atlas.
    src=NAMES['bne_kg_homes']
    targets=[]
    cells=set()
    for t in src['cells']:
        x,y=t%4,t//4
        cells.update((x+16*y,x+16*y+8))
    for old,period in zip(src['maps'],('evening','late','dawn')):
        path='bne_n63_uz_homes_'+period+'.color.png'
        layer=Image.new('RGB',(1024,1024))
        with Image.open(OUT/old) as source:
            layer.paste(source.resize((512,1024),Image.Resampling.NEAREST))
        layer.save(OUT/path,optimize=True)
        targets.append(path)
    NAMES['bne_uz_homes']=dict(src,grid=8,cells=sorted(cells),maps=targets)


def ashgabat_windows():
    s=Sheet('tm_city',138,1.,office=True)
    for t in range(6):
        if t<4:s.panes(t,4,4,.76,.58)
        else:
            for x in range(6,506,125):
                for y in range(6,506,125):
                    if s.random.random()<.55:s.room(t,(x+24,y+13,x+101,y+101),3,(y+38,))
    s.room(6,(69,73,443,496),7,(250,410),arch=True)
    # Continuous gold light strips, lit signs and blue-green glass reveals.
    for t in (0,1,2,3,4,5,10,11,12,13):
        s.cells.add(t)
        y,x=divmod(t,4)
        cell=s.maps[:,256*y:256*y+256,256*x:256*x+256]
        for frame,level in zip(cell,(1.,.68,.36)):
            gold=np.array([240,185,86])*level
            if t==11:frame[:]=gold
            elif t==10:frame[:]=gold*.38
            else:
                frame[4:8]=gold
                frame[-8:-4]=gold
                frame[:,4:7]=frame[:,-7:-4]=gold if t>=4 else np.array([60,185,215])*level
                if t in (12,13):frame[10:-10,10:-10]=gold*.24
    s.save()


def build():
    NAMES.clear()
    s=Sheet('ps5_flats',122,.55,8)
    for row in range(4):
        for j,(x,y,X,Y,n) in enumerate([(130,112,380,337,2),(124,110,387,339,2),(96,111,416,338,3),
                                        (175,184,337,378,2),(198,190,263,253,1),(76,112,259,439,2)]):
            s.room(row*8+j,(x,y,X,Y),n,(165,) if j in (0,2,5) else ())
        s.room(row*8+5,(295,115,423,308),1,(165,))
    for t in [38,39,49]:s.room(t,(131,111,377,336),2,(165,))
    for t,n in [(32,4),(44,2),(45,4),(46,4),(56,3),(57,3),(59,3),(60,2)]:
        s.room(t,(27,35,485,476),n,(142,),level=.63)
    s.save()
    s=Sheet('ps6_village',97,.56)
    for t in (12,13):s.room(t,(45,44,466,463),t-10,(148,))
    for t in (14,15):s.room(t,(49,60,460,250),2,(132,),level=.55)
    s.save()
    s=Sheet('metro',112,.51)
    for t in range(4,16):
        s.room(t,(26,35,486,473 if t<8 else 340),2 if t%2==0 and t<12 else 3,(127,),level=.74 if t>=8 else 1.)
    s.save()
    s=Sheet('pale',117,.85)
    for t in range(14):
        for j in range(9):
            if s.random.random()>.56:continue
            x,y=16+160*(j%3),16+160*(j//3)
            box=(x+36,y+27,x+124,y+124) if t<4 else (x+9,y+32,x+151,y+112)
            s.room(t,box,2 if t<4 else 3)
    s.save()
    s=Sheet('ps5_shops',58,.85,aliases=('by_ps5_shops','ua_ps5_shops','ge_ps5_shops'))
    for j in range(4):
        for i in range(3):
            for k in range(3):
                x=38+k*149
                s.room(j*4+i,(x,175,x+128,444),1,(322,),level=.71)
    s.save()
    s=Sheet('business',82,.78,aliases=('by_business','ua_business','ge_business'),office=True)
    for t in range(4):s.panes(t,8,4,.84,.46)
    s.room(4,(24,30,485,475),4,(119,),level=.64)
    s.room(5,(133,132,367,477),2,level=.76)
    s.save()
    s=Sheet('arcade',78,.70,8,aliases=('by_arcade','ua_arcade','ge_arcade'))
    # The shop sheet uses 4 columns and 8 rows. Each half occupies one square.
    for t in [50,51,52,53,54,55,56,57,58,59]:s.room(t,(30,42,480,465),2,(128,),level=.81)
    s.save()
    s=Sheet('heritage',107,.51)
    for t in (3,4,5,6,7,8,10,11):
        s.room(t,(89,83,420,421 if t<6 else 477),3,(195,327) if t<6 else (255,387),arch=t>=6)
    s.save()
    s=Sheet('works',106,.48)
    for t in (1,2,3):s.room(t,(41,42,468,463),3 if t!=1 else 2,(146,))
    s.panes(6,8,5,.92,.31)
    s.save()
    s=Sheet('region',97,.51)
    for t in [7,8]:s.room(t,(43,48,464,465),2,(256,))
    s.room(10,(28,55,484,451),4,(341,),level=.71)
    s.save()
    s=Sheet('ge_homes',105,.52)
    for t,n in [(8,2),(9,3),(10,2),(11,2),(12,5)]:
        s.room(t,(24,27,487,318 if t==11 else 485),n,(117,))
    s.save()
    s=Sheet('ge_coast',91,.70,office=True)
    for t in [0,1,2,3,4,5,6,8,14,15]:
        s.panes(t,8 if t>=14 else 6 if t==8 else 4,4 if t>=14 else 1,.67 if t in (4,5,6,15) else .89)
    s.save()
    s=Sheet('am_homes',110,.53,aliases=('az_homes','kz_homes','kg_homes'))
    for t in (4,5,6,8,9):
        s.room(t,(23,28,483,480),4 if t>=8 else 3 if t==5 else 2,(150,) if t in (5,9) else (367,) if t==8 else ())
    s.room(10,(51,50,460,258),2,level=.6)
    s.save()
    s=Sheet('am_heritage',100,.51)
    for i in range(4):s.room(i+12,(24,35,486,473),[4,2,3,4][i],(144,335) if not i else (144,))
    s.save()
    s=Sheet('az_baku',86,.72,aliases=('kz_astana',),office=True)
    for t,n in [(2,1),(3,4),(6,8)]:s.panes(t,6,n,.82,.46)
    s.room(4)
    s.room(5,cols=3,bars=(150,))
    s.save()
    for key,cells in [('kz_south',[4,6,8,9]),('kg_city',[8]),('kg_south',[4]),('kg_issyk',[4,8]),('kz_culture',[15])]:
        s=Sheet(key,101,.54)
        for t in cells:s.room(t,cols=4 if t>=8 or key=='kg_south' else 2,bars=(367,) if t>=8 else ())
        s.save()
    s=Sheet('az_industry',68,.55,office=True)
    s.panes(4,8,4,.94,.45)
    s.save()
    uzbek_windows()
    # Same window UVs. Reuse all three night masks without copying textures.
    NAMES['bne_tm_homes']=NAMES['bne_uz_homes']
    NAMES['bne_md_homes']=NAMES['bne_uz_homes']
    NAMES['bne_md_east']=NAMES['bne_md_homes']
    NAMES['bne_md_north']=NAMES['bne_md_homes']
    s=Sheet('uz_tashkent',88,.64,office=True)
    for t in range(6):s.panes(t,4,4,.8,.45)
    s.save()
    ashgabat_windows()
    CONFIG.write_text(json.dumps(NAMES,indent=2)+'\n','utf8')
    print(len(NAMES),'window materials')


if __name__=='__main__':build()
