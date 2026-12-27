"""Optional offline placement replay. Save QUERY's Overpass response in .runtime/uztestborder.json."""
from check_kzborder import rb,np,json,Path
QUERY='[out:json][timeout:155];node(id:245023861,246166609,1286092405,2011951033,2012215859,2616919020,2711477153,3412554861,299721196,836925419,1412716246,1827188518,1924890140,3771350646,4478342959,5278985648,6294079686,8544829778,13248119088,13887242916,295127654,639365275,1784938457,1823897808,1835228764,2500828759,5445382952,5445521603,5643769095,6375651633,4351191542,5225035053,973970702,1990934509,5098498339,7028262931)->.sites;(.sites;way(around.sites:205)["highway"~"^(motorway|primary|secondary|tertiary|unclassified|trunk|residential|service)$"];way(around.sites:190)[building];);out geom;'

from validate_tj_sites import reproduce

if __name__=='__main__':
    features=json.loads(Path('.runtime/uztestborder.json').read_bytes())['elements']
    pins={e['id']:(e['lat'],e['lon']) for e in features if e['type']=='node'}
    rows=json.loads(Path('server/data/uz_crossings.json').read_bytes())
    assert all(pins[k]==(y,x) for y,x,cc,name,k in rows)
    total=0
    for lat,lon,cc,name in rb.PAIRED_HOSTS['UZ']:
        jobs=[j for j in reproduce(lat,lon,features) if j[2]=='UZ-'+cc]
        print(name,cc,len(jobs),[round(np.linalg.norm(j[0]-200)) for j in jobs])
        total+=bool(jobs)
    print('Sites with room on flat test terrain and approximate widths',total)
    assert total==len(rows)
