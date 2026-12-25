"""Contact sheet of the generated pavement textures in their road direction."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from make_pavement import PREFIX

ROOT = Path(__file__).resolve().parent
sheet = Image.new('RGB',(1600,1360),'#efeee7')
d = ImageDraw.Draw(sheet)


def label(x,y,s,pt=24,colour='#183239',bold=True):
    d.text((x,y),s,fill=colour,font=ImageFont.truetype('arialbd.ttf' if bold else 'arial.ttf',pt))


def crop(key,y,x0,y0,w,h):
    im = Image.open(ROOT/f'textures/{PREFIX}{key}.color.png').convert('RGBA')
    width = im.width
    height = round(width*h/w)
    tile = im.crop((0,y,width,y+height)).resize((w,h),Image.Resampling.LANCZOS)
    sheet.paste(tile,(x0,y0),tile)


def render():
    label(48,25,'Road surfaces',48)
    label(48,90,'Generated texture samples   /   Detail varies with the road material and condition',24,bold=False)
    label(1289,48,'BEAMNG.EARTH    /    57',20,'#137065')
    for i,(key,off,title) in enumerate([('broken',905,'Fractured concrete slabs'),('poor',470,'Failing asphalt'),
                                       ('repaired',850,'Utility cuts and repairs')]):
        x = 48+i*508
        crop(key,off,x,146,486,462)
        label(x,624,title,28)
    samples = [('new','Fresh asphalt'),('standard','Standard asphalt'),('weathered','Weathered asphalt'),
               ('concrete','Highway concrete'),('slabs','Older slab road'),('setts','Stone setts'),('cobbles','Cobbles'),
               ('pavers','Decorative pavers'),('gravel','Gravel'),('earth','Compacted earth')]
    for i,(key,title) in enumerate(samples):
        x,y = 48+i%5*304,697+i//5*313
        crop(key,100 if key!='slabs' else 702,x,y,286,247)
        label(x,y+259,title,23)
    label(49,1306,'Albedos shown before lighting, traffic wear and lane markings',20,'#475858',False)
    sheet.save(ROOT/'docs/road-surfaces.png')


if __name__=='__main__':
    render()
