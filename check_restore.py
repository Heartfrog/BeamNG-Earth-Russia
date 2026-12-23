"""Launcher regression tests on a disposable user directory."""
from pathlib import Path
import tempfile,json
import launcher as app

with tempfile.TemporaryDirectory() as td:
    banner=app.welcome_zip()
    app.welcome_zip=lambda:banner
    app.ROOT=Path(td)
    app.SOURCE=app.ROOT/'empty'
    app.STATE=app.ROOT/'trial-state'
    app.ASSETS=app.ROOT/'materials'
    app.ASSETS.mkdir()
    user=app.ROOT/'user'
    dest=user/'mods/unpacked/beamng_earth'/app.REL
    dest.mkdir(parents=True)
    mat=dest/'buildings.materials.json'
    mat.write_bytes(b'{"stock":true}')
    source=app.ROOT/'textures'/app.LEGACY_BORDER
    source.parent.mkdir()
    source.write_bytes(b'previous')
    app.LEGACY_SHA=app.digest(source)
    target=dest/source.name
    assets=app.ASSETS/'materials.json'
    assets.write_bytes(b'{"bne_by_border":1}')
    app.install(user)
    source.write_bytes(b'next release')
    assets.write_bytes(b'{"bne_by_border":2}')
    mat.write_bytes(b'{"stock":true,"external":123,"bne_by_border":1}')
    app.restore()
    assert not target.exists() and json.loads(mat.read_bytes())=={'stock':True,'external':123}
    target.write_bytes(b'previous')
    app.recover_border(user)
    assert not target.exists() and next(app.STATE.glob('recovered-*/*')).read_bytes()==b'previous'
    app.install(user)
    target.write_bytes(b'local edits')
    try:app.restore()
    except RuntimeError as error:assert source.name in str(error)
    else:raise AssertionError
    assert target.read_bytes()==b'local edits' and (app.STATE/'pending.json').exists()
    target.rename(app.ROOT/'local-copy')
    app.restore()
    app.install(user)
    app.restore()
    assert list(dest.iterdir())==[mat] and not (user/'mods'/app.HUD).exists()
    hud=user/'mods'/app.HUD
    hud.write_bytes(b'pre-existing')
    try:app.install(user)
    except RuntimeError as err:assert str(hud) in str(err)
    else:raise AssertionError
    assert hud.read_bytes()==b'pre-existing' and not (app.STATE/'pending.json').exists()
    hud.unlink()
    app.install(user)
    hud.write_bytes(b'changed')
    try:app.restore()
    except RuntimeError as err:assert str(hud) in str(err)
    else:raise AssertionError
    assert hud.read_bytes()==b'changed' and (app.STATE/'pending.json').exists()
    hud.unlink()
    app.restore()
print('Update, backup, HUD conflict, edit preservation and retry passed')
