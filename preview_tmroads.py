"""Actual motorway meshes and road material/paint layouts. Independent scales."""
from check_tmroads import ASH,DES,art,strip,tile,b,Job,np
from preview_kgborder import render, Image, ImageDraw, ImageFont

def ribbon(ch,w,h):
    r=next(c for c in ch if c['m'].startswith(('bne_wear_var_rs_','bne_tm_track')))
    im=Image.open('textures/'+r['m']+'.color.png').convert('RGB').transpose(Image.Transpose.ROTATE_90)
    part=im.resize((h*4,h),Image.Resampling.LANCZOS)
    out=Image.new('RGB',(w,h))
    for i in range(0,w,h*4):out.paste(part,(i,0))
    scale=h/r['w']
    ink=ImageDraw.Draw(out)
    for c in ch:
        color={'line_white':'#fffef7','bne_rs_worn':'#e5dec7','bne_rd_flaked':'#b8b6a8'}.get(c['m'])
        if not color or len(c['n'])<2:continue
        xy=[((x-37)*scale,h*.5-(y-128)*scale) for x,y,z in c['n']]
        ink.line(xy,color,width=max(1,round(c['w']*scale)))
    return out

def sheet():
    paper=Image.new('RGB',(1440,1210),'#f5f2e9')
    d=ImageDraw.Draw(paper)
    green='#0d4940'
    def text(x,y,s,pt,color=green):
        d.text((x,y),s,font=ImageFont.truetype('segoeuib.ttf',pt),fill=color)
    d.rectangle((0,0,1440,115),green)
    text(36,12,'Aşgabat   —   Türkmenabat',45,'#fff9ed')
    text(39,77,'TURKMENISTAN     /     MOTORWAY STRUCTURES AND ROAD SURFACES',17,'#e5c380')
    text(1164,43,'BEAMNG.EARTH    /    99',20,'#ffdc91')
    for i,(kind,title,pitch) in enumerate([('toll','Toll canopy',.24),('station','Filling station',.33),
                                          ('rest','Rest pavilion',.34),('garden','Interchange planting',.55)]):
        x=24+700*(i%2);y=129+309*(i//2)
        j=Job(kind,np.zeros(2),np.array([1.,0.]),0.,art.SIZE[kind][0],seed=5)
        mesh=art.mesh(b,[j],np.zeros(2))
        im=render(mesh,1336,504,[.37,-1,pitch])
        paper.paste(im.resize((668,252),Image.Resampling.LANCZOS),(x,y))
        d.line((x+12,y+257,x+655,y+257),'#ccb990',2)
        text(x+13,y+265,'0'+str(i+1),20,'#996522')
        text(x+59,y+263,title,22)
    d.rectangle((0,756,1440,1209),'#e7e3d8')
    text(38,772,'Road samples',27)
    text(942,784,'TEXTURES AND GENERATED PAINT   /   SCALES VARY',16)
    for i,(title,desc,ch) in enumerate([('Ashgabat','Fresh asphalt',strip(ASH,'secondary',4,quality='')),
                                        ('Karakum highway','Sun-bleached asphalt',tile('asphalt','','primary',DES)[0]),
                                        ('Desert track','Windblown sand',tile('dirt','','track',DES)[0])]):
        y=829+i*123
        text(38,y+19,title,23)
        text(38,y+57,desc,19,'#6b5d46')
        paper.paste(ribbon(ch,2200,216).resize((1100,108),Image.Resampling.LANCZOS),(305,y))
    paper.save('docs/tmroads.jpg',quality=95,subsampling=0)

if __name__=='__main__':sheet()
