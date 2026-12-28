"""Reversible Windows launcher for BeamNG.Earth Russia."""
import os,sys,json,shutil,subprocess,socket,hashlib,tempfile,zipfile,io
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
# Pre-estates releases could leave this exact file behind after an in-place update.
LEGACY_BORDER='bne_by_border.color.png'
LEGACY_SHA='e5b59b81fed12391b1161aa01b2d7e81fe6728c40ad4a6670a8bdf29197ccb6c'

def digest(path):
    with path.open('rb') as src:return hashlib.file_digest(src,'sha256').hexdigest()

def recover_border(user):
    dest=user/'mods/unpacked/beamng_earth'/REL
    path=dest/LEGACY_BORDER
    if not path.is_file() or path.is_symlink() or digest(path)!=LEGACY_SHA:return
    mat=dest/'buildings.materials.json'
    if not mat.is_file() or b'bne_by_border' in mat.read_bytes():return
    STATE.mkdir(exist_ok=True)
    backup=Path(tempfile.mkdtemp(prefix='recovered-',dir=STATE))/path.name
    shutil.copyfile(path,backup)
    if digest(backup)!=LEGACY_SHA or digest(path)!=LEGACY_SHA:
        raise RuntimeError(f'Border texture changed during backup. Kept {path}.')
    path.unlink()
    print('Recovered previous border texture. Backup:',backup)

def night_materials(added):
    """Keep the daytime materials intact and share their diffuse maps with occupied rooms."""
    import copy, uuid
    source=ASSETS/'night.json'
    if not source.exists():
        return []
    maps=set()
    for name,profile in json.loads(source.read_bytes()).items():
        key=name+'_lit'
        paths=profile['maps']
        if len(paths)!=3 or any(not f.startswith('bne_n63_') or not f.endswith('.color.png')
                               or Path(f).name!=f for f in paths):
            raise ValueError('Invalid night window paths for '+name)
        maps.update(paths)
        mat=copy.deepcopy(added[name])
        mat.update(name=key,mapTo=key,persistentId=str(uuid.uuid5(uuid.NAMESPACE_URL,'bne-night/'+key)))
        mat['Stages'][0].update(emissiveMap='/'+REL.as_posix()+'/'+paths[0],emissiveFactor=[0,0,0])
        added[key]=mat
    return sorted(maps)


def material_files(added):
    files = [key+'.color.png' for key in added]
    for key in ('bne_rd_details','bne_rd_joint','bne_rd_flaked'):
        mask = key+'_o.data.png'
        if key in added and added[key]['Stages'][0].get('opacityMap')=='/'+REL.as_posix()+'/'+mask:
            files.append(mask)
    if 'bne_tm_city' in added:
        mask='bne_tm_city_r.data.png'
        if added['bne_tm_city']['Stages'][0].get('roughnessMap')=='/'+REL.as_posix()+'/'+mask:
            files.append(mask)
    files.extend(night_materials(added))
    return files


def conflicts(dest,added,mats,files=None):
    if files is None:
        added=added.copy()
        files=material_files(added)
    names=sorted(set(added)&set(mats))
    files=sorted(f for f in files if (dest/f).exists())
    if names or files:
        raise RuntimeError(f'Conflicting files or materials in {dest}: '+', '.join(names+files)+
                           '. Kept these unchanged. Check for a pending restore in another add-on folder.')

HUD='bne_region_welcome.zip'

def welcome_zip():
    data=io.BytesIO((ROOT/'welcome.dat').read_bytes())
    with zipfile.ZipFile(data,'a',zipfile.ZIP_DEFLATED) as z:
        z.write(ROOT/'bneWelcome.lua','lua/ge/extensions/bneWelcome.lua')
        z.write(ASSETS/'night.json','bneWelcome/windows.json')
        z.writestr('scripts/bneWelcome/modScript.lua',"setExtensionUnloadMode('bneWelcome', 'manual')\n")
    return data.getvalue()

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
            original=json.loads(old)
            added={k:v for k,v in json.loads((STATE/'trial.json').read_bytes()).items() if k not in original}
            for k,v in added.items():
                if k in other and other[k]!=v:raise RuntimeError('Test material changed externally. Check trial-state.')
            if set(added)&set(other):
                for k in added:other.pop(k,None)
                replace(mat,json.dumps(other,ensure_ascii=False,indent=2).encode())
    changed=[]
    for file in state['files']:
        target=dest/file
        if not target.exists():continue
        expected=state.get('hashes',{}).get(file)
        source=ROOT/'textures'/file
        if expected is None and source.is_file():expected=digest(source)
        actual=digest(target)
        if file==LEGACY_BORDER and actual==LEGACY_SHA and actual!=expected:
            continue  # main backs up the unreferenced legacy file after restoration
        if not target.is_symlink() and expected and actual==expected:target.unlink()
        else:changed.append(file)
    if state.get('hud'):
        hud=dest.parents[len(REL.parts)+1]/HUD
        if hud.exists():
            if not hud.is_symlink() and digest(hud)==state['hud']:hud.unlink()
            else:changed.append(str(hud))
    if changed:
        raise RuntimeError('Kept modified files and pending recovery record. Move these files to a backup folder before retrying Restore: '+', '.join(changed))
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
    files=material_files(added)
    conflicts(dest,added,mats,files)
    hud=user/'mods'/HUD
    if hud.exists():raise RuntimeError(f'Existing welcome mod kept at {hud}. Restore its original add-on first.')
    banner=welcome_zip()
    hashes={name:digest(ROOT/'textures'/name) for name in files}
    raw=json.dumps(mats|added,indent=2,ensure_ascii=False).encode()
    STATE.mkdir(exist_ok=True)
    (STATE/'original.json').write_bytes(old)
    (STATE/'trial.json').write_bytes(raw)
    with (STATE/'pending.json').open('x') as f:json.dump(dict(dest=str(dest),files=files,hud=hashlib.sha256(banner).hexdigest(),hashes=hashes,backup=hashlib.sha256(old).hexdigest()),f)
    with hud.open('xb') as f:f.write(banner)
    for name in files:
        with (dest/name).open('xb') as f:f.write((ROOT/'textures'/name).read_bytes())
    replace(mat,raw)
def command(user,cache,extra=()):
    return [sys.executable,'-u',str(RUNTIME/'server/earthd.py'),'--user-dir',str(user),'--cache-dir',str(cache),
            '--buildings','on','--near-visual','detail','--deshadow','full','--trees','on','--airports','on',
            '--sea','on','--gas-stations','on','--telemetry','off','--cache-cap','4',*extra]

def server_environment(user,base,times=()):
    """Use the matching server's migration, dependency and override rules for this launch only."""
    import experimental, srvrestart
    settings=experimental.read_settings(user)
    env=dict(base)
    experimental.apply(env,user,settings)
    srvrestart.apply_ground(env,settings)
    srvrestart.apply_ground_source(env,settings)
    return srvrestart.supervisor_env(env,settings,base,times)


def supervise(user,cache,log,extra=()):
    import time, srvrestart
    base=os.environ.copy()
    limit=srvrestart.Limiter()
    def report(message):
        print(message,flush=True)
        log.write((message+'\n').encode('utf8'))
        log.flush()
    while True:
        env=server_environment(user,base,limit.times)
        view=json.loads(env[srvrestart.START_ENV])
        enabled=[sid for sid,on in view['values'].items() if on is True]
        report('Experimental features enabled | '+(', '.join(enabled) or 'none'))
        if view['fixed']:
            report('Environment overrides | '+', '.join(view['fixed']))
        with subprocess.Popen(command(user,cache,extra),cwd=RUNTIME,env=env,
                              stdout=subprocess.PIPE,stderr=subprocess.STDOUT) as proc:
            try:
                for line in proc.stdout:
                    log.write(line)
                    log.flush()
                    print(line.decode('utf8','replace').rstrip(),flush=True)
                code=proc.wait()
            except KeyboardInterrupt:
                try:
                    proc.wait(timeout=20)
                except subprocess.TimeoutExpired:
                    proc.terminate()
                    proc.wait()
                return 0
        if not srvrestart.wants_restart(code):
            return code
        if not limit.allow(time.time()):
            report('World server restart limit reached. Stopping.')
            return code
        report('Restarting the world server with the latest saved settings.')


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
    recover_border(USER)
    if mode=='restore':
        dest=USER/'mods/unpacked/beamng_earth'/REL
        mat=dest/'buildings.materials.json'
        if mat.is_file():conflicts(dest,json.loads((ASSETS/'materials.json').read_bytes()),json.loads(mat.read_bytes()))
        print('No pending material changes remain.')
        return
    os.environ.update(BNE_PS_FLATS='russia',BNE_TELEMETRY='off',PYTHONUTF8='1')
    import prepare
    prepare.build()
    sys.path.insert(0,str(RUNTIME/'server'))
    try:
        install(USER)
        print('Regional Scenery | Wait for earthd listening. Then launch BeamNG.drive through Steam.',flush=True)
        with (ROOT/'server.log').open('wb') as log:
            return supervise(USER,ROOT/'.cache',log)
    finally:restore()
if __name__=='__main__':sys.exit(main())
