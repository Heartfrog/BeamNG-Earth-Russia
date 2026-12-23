"""Reversible Windows launcher for BeamNG.Earth Russia."""
import os,sys,json,shutil,subprocess,socket,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parent
REL=Path('levels/beamng_earth/art/shapes/beamngEarth')
RUNTIME=ROOT/'.runtime'
SOURCE=RUNTIME/'mod/beamng_earth'
ASSETS=ROOT/'server/ps_assets'
STATE=ROOT/'trial-state'
USER=Path.home()/'AppData/Local/BeamNG/BeamNG.drive/current'
def replace(path,data):
    temp=path.with_name(path.name+'.ps5-new')
    with temp.open('xb') as f:f.write(data)
    os.replace(temp,path)
def restore():
    record=STATE/'pending.json'
    if not record.exists():return
    state=json.loads(record.read_bytes())
    dest=Path(state['dest'])
    mat=dest/'buildings.materials.json'
    old=(STATE/'original.json').read_bytes()
    if hashlib.sha256(old).hexdigest()!=state['backup']:raise RuntimeError('Backup changed. Kept all files.')
    if mat.read_bytes()!=old:
        if mat.read_bytes()==(STATE/'trial.json').read_bytes():replace(mat,old)
        else:
            # Keep unrelated edits, never silently overwrite another version.
            other=json.loads(mat.read_bytes())
            added=json.loads((ASSETS/'materials.json').read_bytes())
            for k,v in added.items():
                if k in other and other[k]!=v:raise RuntimeError('Test material changed externally. Check trial-state.')
            if set(added)&set(other):
                for k in added:other.pop(k,None)
                replace(mat,json.dumps(other,ensure_ascii=False,indent=2).encode())
    for file in state['files']:
        target=dest/file
        if target.exists() and target.read_bytes()==(ROOT/'textures'/file).read_bytes():target.unlink()
    record.unlink()
    print('Original material list restored.')
def install(user):
    client=user/'mods/unpacked/beamng_earth'
    for f in ('lua/ge/extensions/beamngEarth/roads.lua','lua/ge/extensions/beamngEarth.lua'):
        if (SOURCE/f).is_file() and (SOURCE/f).read_bytes().replace(b'\r',b'')!=(client/f).read_bytes().replace(b'\r',b''):
            raise RuntimeError('Installed client differs from 1.11.5. Stopped before changing it.')
    dest=client/REL
    mat=dest/'buildings.materials.json'
    old=mat.read_bytes()
    mats=json.loads(old)
    added=json.loads((ASSETS/'materials.json').read_bytes())
    files=[key+'.color.png' for key in added]
    if set(added)&set(mats) or any((dest/f).exists() for f in files):raise RuntimeError('Test files already exist. Use Restore first.')
    raw=json.dumps(mats|added,indent=2,ensure_ascii=False).encode()
    STATE.mkdir(exist_ok=True)
    (STATE/'original.json').write_bytes(old)
    (STATE/'trial.json').write_bytes(raw)
    with (STATE/'pending.json').open('x') as f:json.dump(dict(dest=str(dest),files=files,backup=hashlib.sha256(old).hexdigest()),f)
    for name in files:
        with (dest/name).open('xb') as f:f.write((ROOT/'textures'/name).read_bytes())
    replace(mat,raw)
def command(user,cache,extra=()):
    return [sys.executable,'-u',str(RUNTIME/'server/earthd.py'),'--user-dir',str(user),'--cache-dir',str(cache),
            '--buildings','on','--near-visual','detail','--deshadow','full','--trees','on','--airports','on',
            '--sea','on','--gas-stations','on','--telemetry','off','--cache-cap','4',*extra]
def main():
    mode=sys.argv[1] if len(sys.argv)>1 else 'start'
    if mode not in ('start','restore'):raise ValueError(mode)
    with socket.socket() as probe:
        try:probe.bind(('127.0.0.1',47613))
        except OSError:raise RuntimeError('Earth server port busy. Close the regular Earth server before testing.')
    if os.name=='nt':
        tasks=subprocess.check_output(['tasklist.exe','/FO','CSV','/NH'],text=True,errors='replace')
        if any(x.lower().startswith('"beamng.drive') for x in tasks.splitlines()):
            raise RuntimeError('Exit BeamNG.drive before switching materials.')
    prior=ROOT.parent/'outputs/NeighbourhoodTest/trial-state/pending.json'
    if mode!='restore' and prior.exists():sys.exit('Stop NeighbourhoodTest and wait for its material restoration first.')
    restore()
    if mode=='restore':print('No pending material changes remain.');return
    os.environ.update(BNE_PS_FLATS='russia',BNE_TELEMETRY='off',PYTHONUTF8='1')
    import prepare
    prepare.build()
    try:
        install(USER)
        print('BeamNG.Earth Russia and Belarus:',mode,'| Wait for earthd listening. Then launch BeamNG.drive directly through Steam.',flush=True)
        with (ROOT/'server.log').open('wb') as log:
            with subprocess.Popen(command(USER,ROOT/'.cache'),cwd=RUNTIME,stdout=subprocess.PIPE,stderr=subprocess.STDOUT) as proc:
                try:
                    for line in proc.stdout:
                        log.write(line);log.flush()
                        print(line.decode('utf8','replace').rstrip(),flush=True)
                except KeyboardInterrupt:
                    try:proc.wait(timeout=20)
                    except subprocess.TimeoutExpired:proc.terminate()
                else:return proc.wait()
    finally:restore()
if __name__=='__main__':sys.exit(main())
