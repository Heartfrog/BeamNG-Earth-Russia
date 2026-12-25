"""Generate the small repeating crosswalk strips, combined arrows and bicycle stamp."""
import json, uuid, random
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent


def generate():
    path = ROOT/'server/ps_assets/materials.json'
    materials = json.loads(path.read_bytes())
    rng = random.Random(550)
    def save(name, im):
        key = 'bne_rp_'+name
        # Small irregularities in the paint survive the nearest mip levels.
        pixels = im.load()
        for _ in range(im.width*im.height//10):
            x,y = rng.randrange(im.width),rng.randrange(im.height)
            r,g,b,a = pixels[x,y]
            pixels[x,y] = (int(.83*r),int(.83*g),int(.83*b),a)
        im.save(ROOT/f'textures/{key}.color.png')
        stage = dict(baseColorMap=f'/levels/beamng_earth/art/shapes/beamngEarth/{key}.color.png',
                     baseColorFactor=[1,1,1,1],roughnessFactor=.87,metallicFactor=0)
        mat = dict(name=key,mapTo=key,version=1.5,persistentId=str(uuid.uuid5(uuid.NAMESPACE_URL,key)),
                   Stages=[stage],**{'class':'Material'})
        if name in ('arrows','cycle'):
            mat.update(alphaTest=True,alphaRef=100)
        materials[key] = mat

    white = '#eae8dd'
    for suffix, colour in [('yellow','#e5b338'),('red','#be4738')]:
        im = Image.new('RGBA',(128,64),white)
        ImageDraw.Draw(im).rectangle((0,32,127,63),fill=colour)
        save(suffix,im)
    # White bicycle without a generic coloured panel or direction chevron.
    im = Image.new('RGBA',(256,480),(234,232,221,0))
    d = ImageDraw.Draw(im)
    for cx in (61,195):
        d.ellipse((cx-46,302,cx+46,434),outline=white,width=12)
    for points in [[(61,368),(91,238),(118,368),(61,368)],
                   [(118,368),(167,254),(96,254)],[(195,368),(162,199),(184,199)],
                   [(91,238),(86,215)],[(63,215),(107,215)]]:
        d.line(points,fill=white,width=12,joint='curve')
    d.ellipse((105,350,131,386),fill=white)
    save('cycle',im.crop((0,156,256,476)).resize((256,512),Image.Resampling.LANCZOS))

    im = Image.new('RGBA',(1024,512),(235,234,223,0))
    d = ImageDraw.Draw(im)
    for i,(left,right,straight) in enumerate([(1,0,1),(0,1,1),(1,1,0),(1,1,1)]):
        x = 128+256*i
        d.rectangle((x-11,88 if straight else 306,x+11,462),fill=white)
        if straight:
            d.polygon([(x-44,150),(x,32),(x+44,150),(x,121)],fill=white)
        for s in ([-1] if left else [])+([1] if right else []):
            d.line([(x,327),(x+s*52,229),(x+s*78,229)],fill=white,width=21,joint='curve')
            d.polygon([(x+s*54,182),(x+s*115,229),(x+s*54,276),(x+s*69,229)],fill=white)
    save('arrows',im)
    path.write_bytes((json.dumps(materials,indent=2,ensure_ascii=False)+'\n').encode())


if __name__=='__main__':
    generate()
