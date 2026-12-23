"""Replay a drive through actual packaged polygons using LuaJIT (dev dependency lupa)."""
import io,json,zipfile,subprocess
from lupa.luajit21 import LuaRuntime
import launcher
lua=LuaRuntime()
z=zipfile.ZipFile(io.BytesIO(launcher.welcome_zip()))
assert z.testzip() is None
g=lua.globals()
def read(path):
    key=path.lstrip('/')
    if key in z.NameToInfo:return lua.table_from(json.loads(z.read(key)),recursive=True)
g.jsonReadFile=read
g.jsonEncode=json.dumps
messages=[]
g.be=lua.table(executeJS=lambda obj,js:messages.append(js))
api=lua.table(ready=lambda:True)
g.beamngEarth_api=api
mod=lua.execute(z.read('lua/ge/extensions/bneWelcome.lua'))
def drive(lat,lon,label,flag):
    api.pose=lambda:lua.table(lat=lat,lon=lon)
    n=len(messages)
    mod.onUpdate(.7)
    assert len(messages)==n
    for _ in range(4):mod.onUpdate(.7)
    assert len(messages)==n+1,(label,len(messages))
    msg=messages[-1]
    assert json.dumps(label) in msg and read('/bneWelcome/f'+flag+'.json').png in msg,msg.split(')\n(')[-1][:85]
    print(label,flag)
drive(55.75,37.62,'Russia','RU')
drive(55.80,38.45,'Moscow Oblast','RU-MOS')
drive(55.75,37.62,'Moscow','RU-MOW')
drive(54.78,32.04,'Smolensk Oblast','RU-SMO')
drive(54.51,30.42,'Belarus','BY')
drive(53.90,27.56,'Minsk','BY-HM')
drive(53.99,28.68,'Minsk Region','BY-MI')
drive(52.10,23.68,'Brest Region','BY-BR')
drive(52.23,21.01,'Poland','PL')
drive(40.71,-74.01,'United States','US')
drive(40.73,-74.17,'New Jersey','US-NJ')
subprocess.run(['node','-'],input="""
let shown,timeout;
global.document={getElementById:()=>null,createElement:()=>({style:{},appendChild(){},remove(){shown=null}}),
createTextNode:s=>s,body:{appendChild:el=>shown=el}};
global.setTimeout=(fn,ms)=>{if(ms!==5000) throw Error(); timeout=fn};
"""+messages[-1]+"""
if(!shown||shown.id!=='bne-arrival')throw Error();timeout();if(shown)throw Error();
""",text=True,check=True)
print('Boundary, flag, debounce and five-second HUD tests passed')
