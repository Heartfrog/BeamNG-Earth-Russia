"""Rebuild the four regional street furniture swatches."""
from pathlib import Path
import json,uuid
import numpy as np
from PIL import Image

root=Path(__file__).resolve().parent
name='bne_district_furniture'
rng=np.random.default_rng(34)
img=np.repeat(np.array([[48,57,59],[158,91,50],[255,234,177],[174,142,84]]),64,axis=0)
rgb=img+rng.normal(0,3,(128,256,1))
rgb[:,64:128]+=rng.normal(0,9,(128,1,1))
Image.fromarray(rgb.clip(0,255).astype('uint8')).save(root/'textures'/(name+'.color.png'))
path=root/'server/ps_assets/materials.json'
mats=json.loads(path.read_bytes())
base=mats['bne_highway_markers']
stage=dict(base['Stages'][0],baseColorMap=base['Stages'][0]['baseColorMap'].replace(base['name'],name))
mats[name]=dict(base,name=name,mapTo=name,Stages=[stage],persistentId=str(uuid.uuid5(uuid.NAMESPACE_URL,name)))
path.write_bytes((json.dumps(mats,ensure_ascii=False,indent=2)+'\n').encode('utf8'))
