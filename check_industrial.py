from check_estates import fixture,geodesy,box,lines,context,estate,b,verify,rutransit,flat
import industrial
for lat,lon in [(55.75,37.62),(53.90,27.56),(52.23,21.01)]:
    frame=geodesy.EnuFrame(lat,lon)
    seen=set()
    for seed in range(40):
        s=fixture(seed)
        s.cls='warehouse'
        items=[(s,0,0)]
        args=frame,box,items,lines,[s.ring],[],[]
        jobs,paths,res=estate.plan(*args,[],[],context)
        assert not paths and len(res)==len(jobs)
        assert not estate.plan(*args,[[0,0,0,256,256,10]],[],context)[0]
        assert not estate.plan(*args,[],[],([],lambda xy:xy[:,0],[],None))[0]
        if not jobs:continue
        assert all(r[1]>43 for r in res)
        if not seen:
            result=rutransit.apply(None,[],lines,frame,box,flat,items,[s.ring],[],context=context)
            verify(result[0][0]);verify(result[0][0][6]);verify(result[2],True)
        for job in jobs:
            if job[0] in seen:continue
            for lite,col in [(True,False),(False,False),(False,True)]:
                verify(estate.mesh([job],[],b.Mesh,b.MATERIALS,lite,col),col)
            seen.add(job[0])
    print(lat,seen)
    assert seen==(set(industrial.SIZES) if lat>53 else set())
    if seen:
        outskirts=set()
        for seed in range(30):
            s=fixture(seed)
            s.cls='garages'
            s.front=0
            jobs,_,_=estate.plan(frame,box,[(s,0,0)],lines,[s.ring],[],[],[],[],context)
            outskirts.update(j[0] for j in jobs)
        assert outskirts=={'panels','powerbox'}
