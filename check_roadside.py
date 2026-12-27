"""Exercise road decal masks, lamp bases and shared Ukrainian road sign rules."""
import json
from pathlib import Path
from unittest.mock import patch
from PIL import Image
from check_roadpaint import JP, np, geodesy, elev
import furniture, roadsigns, rusigns, signstream

UA = geodesy.EnuFrame(50.39406,30.49313)


def decals():
    mats = json.loads(Path('server/ps_assets/materials.json').read_bytes())
    for key in ('bne_rd_details','bne_rd_joint','bne_rd_flaked'):
        stage = mats[key]['Stages'][0]
        colour = np.asarray(Image.open('textures/'+key+'.color.png'))
        mask = np.asarray(Image.open(Path('textures')/Path(stage['opacityMap']).name))
        assert mask.shape==colour[:,:,:3].shape
        assert np.all(mask==colour[:,:,3:4])
        if key=='bne_rd_details':
            tyre = mask[4:508,1024:1536,0]  # UVs inset four texels from adjacent cells
            assert not tyre[:,128:384].any()
            assert tyre[:,65:95].max()>80 and tyre[:,414:460].max()>80
    print('All three opacity maps match the procedural alpha, including the clear strip between tyres')


def lamps():
    line = np.array([[0.,128.,0.],[256.,128.,0.]])
    box = (0.,0.,256.,256.)
    clear = furniture.RoadClearance([(5.,line)],[],bounds=box)
    rows = [['eu_lamp_steel',x,y,0.,270.,1.,9.,0.] for x,y in [(20.,132.6),(80.,128.),(130.,134.5)]]
    rows.append(['bench',44.,120.,0.,0.,1.,1.,0.])
    keep = furniture.regional_lamps(rows,UA,box,clear,lambda x,y:np.array([.1]))
    assert len(keep)==3 and keep[-1]==rows[-1] and keep[1]==rows[2]
    assert 133.4<keep[0][2]<135. and keep[0][3]==.1
    assert all(clear.clear(row,.30) for row in keep[:-1])
    assert len(furniture.lamp_lenses(keep))==4
    assert furniture.regional_lamps(rows,JP,box,clear) is rows
    print('Shift near the kerb, omit impossible posts, keep lights paired and leave excluded tiles alone')


def signs():
    names = ['reg.no_entry','info.crossing_right','info.parking']
    test = np.array([[30.+i*40,20.,0.,1.,rusigns.RULES.index(key),0.,30.+i*40,18.,1.,i,0.]
                     for i,key in enumerate(names)],float)
    sites,_ = rusigns.select(test,(0,0,256,256),[],[],[])
    assert [rusigns.RULES[int(row[4])] for row in sorted(sites,key=lambda r:r[0])]==names[:2]
    with patch.object(roadsigns,'place',return_value=test), patch.object(roadsigns,'table',wraps=roadsigns.table) as tables:
        for rules,expected in ((tuple(rusigns.SYSTEM['only']),names[2:]),((),names)):
            mesh = signstream._rsigns(None,UA,0,0,elev,None,[],False,False,'UA',rules)
            assert mesh is not None
            assert [rusigns.RULES[int(row[4])] for row in tables.call_args.args[0]]==expected
    print('One regional sign source for crossing and no-entry, stock parking and stock-only fallback')


if __name__=='__main__':
    decals()
    lamps()
    signs()
