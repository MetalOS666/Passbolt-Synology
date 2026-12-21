from pathlib import Path
import tempfile,subprocess,os,json
with tempfile.TemporaryDirectory() as d:
    v=Path(d)
    f=v/'run'
    f.write_text('#!/bin/sh\necho "$@" > "$SYNOPKG_PKGVAR/called"\n')
    f.chmod(0o755)
    marker=v/'called'
    env=dict(os.environ,SYNOPKG_PKGVAR=d,SYNOPKG_PKGDEST=d,SYNOPKG_TEMP_LOGFILE=d+'/form')
    for suffix in ['','_fre','_enu']:
        ui=Path('WIZARD_UIFILES/install_uifile'+suffix+'.sh')
        def read():
            subprocess.run([ui],env=env,check=True)
            return json.loads((v/'form').read_text())
        assert read()==json.loads(ui.with_suffix('').read_text())
        (v/'backups').mkdir(exist_ok=True)
        a=v/'backups/passbolt-example.pbn'
        a.write_text('fixture')
        assert 'wizard_life_restore' in str(read()[0])
        (v/'settings.json').write_text('fixture')
        (v/'ready').touch()
        assert 'wizard_life_reuse' in str(read()[0])
        (v/'settings.json').unlink(); (v/'ready').unlink(); a.unlink()
        choices=json.loads(Path('WIZARD_UIFILES/uninstall_uifile'+suffix).read_text())[0]['items']
        assert [x['defaultValue'] for x in choices[0]['subitems']]==[True,False,False]
        assert all(i['type']=='password' for i in choices[-3:])
    for status in ['UPGRADE','','INSTALL','UNINSTALL']:
        for action in ['keep','backup','purge','missing']:
            e=dict(env,SYNOPKG_PKG_STATUS=status,**{'wizard_life_'+action:'true'})
            subprocess.run(['scripts/preuninst'],env=e,check=True)
            if status=='UNINSTALL' and action in ('backup','purge'):
                assert marker.read_text().strip()=='lifecycle '+action
                marker.unlink()
            else: assert not marker.exists()
    for action in ['restore','reuse']:
        subprocess.run(['scripts/postinst'],env=dict(env,SYNOPKG_PKG_STATUS='INSTALL',**{'wizard_life_'+action:'true'}),check=True)
        assert marker.read_text().strip()=='lifecycle '+action
        marker.unlink()
print('OK DSM wizard and hook dispatch')
