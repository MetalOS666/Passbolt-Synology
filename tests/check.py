import json, sys, subprocess, tempfile, tarfile, hashlib
from pathlib import Path
root = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
from wizard import pages
from prepare import prepare
for suffix in ('','_fre','_enu'):
    data=json.loads((root/('WIZARD_UIFILES/install_uifile'+suffix)).read_text())
    assert data==pages(suffix=='_fre')
    fields={i['subitems'][0]['key']:i['type'] for page in data[1:4] for i in page['items'] if 'subitems' in i}
    assert fields['wizard_pb_password']=='password' and fields['wizard_pb_dbadminpass']=='password' and len(fields)==9
    assert set(fields)==set('wizard_pb_'+k for k in 'port url database user password dbadminpass email first last'.split())
for f in [*(root/'scripts').iterdir(),root/'payload/run',root/'build.sh']:
    assert f.stat().st_mode & 0o111
    subprocess.run(['bash' if f.suffix=='.sh' else 'sh','-n',str(f)],check=True)
archive=root/'build/passbolt.tar.gz'
assert hashlib.sha256(archive.read_bytes()).hexdigest()=='b4a2a0f461f34bad3c0de8b47e39dbae38a4985a329c38b1be29b1eea86649f8'
with tempfile.TemporaryDirectory() as tmp, tarfile.open(archive) as tar:
    app=Path(tmp)
    for name in ['config/app.default.php','src/Command/InstallCommand.php','bin/cake.php','webroot/index.php']:
        dest=app/name
        dest.parent.mkdir(parents=True,exist_ok=True)
        dest.write_bytes(tar.extractfile('passbolt_api-5.19.0/'+name).read())
    prepare(app)
    assert '->schemaCleanup(' not in (app/'src/Command/InstallCommand.php').read_text()
    assert (app/'config/jwt').is_symlink()
    for name in ['bin/cake.php','webroot/index.php']:
        assert '/target/env.php' in (app/name).read_text()
print('OK: DSM FR/EN, shell syntax, source SHA-256, installer patch and entry points')
