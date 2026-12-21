import os,subprocess,tempfile,json
from pathlib import Path
with tempfile.TemporaryDirectory() as d:
    v=Path(d)
    (v/'ready').touch()
    (v/'settings.json').write_text('fixture')
    (v/'run').write_text('''#!/bin/sh
set -eu
[ "$1" = smtp-wizard ]
[ "$wizard_smtp_from" = example@gmail.com ]
[ "$wizard_smtp_password" = "abcd efgh ijkl mnop" ]
echo tested > called
exit "$STATUS"
''')
    (v/'run').chmod(0o755)
    env=dict(os.environ,SYNOPKG_PKGVAR=d,SYNOPKG_PKGDEST=d,SYNOPKG_OLD_PKGVER='5.19.0-0013')
    for suffix in ('_fre','_enu'):
        script='WIZARD_UIFILES/upgrade_uifile'+suffix+'.sh'
        for state in ['ready','partial']:
            flag=v/'ready'
            if state=='partial': flag.unlink()
            subprocess.run([script],env=dict(env,SYNOPKG_TEMP_LOGFILE=str(v/'ui')),check=True)
            data=json.loads((v/'ui').read_text())
            assert len(data)==1 and 'deactivate_v2' not in data[0]
            assert 'wizard_pb_url' not in str(data) and 'wizard_en_pb_url' not in str(data)
            if state=='ready':
                page=data[0]
                keep=page['items'][0]['subitems'][0]
                assert keep['key']=='wizard_smtp_auto' and keep['defaultValue'] is True
                assert 'wizard_pb_email' not in str(data)
            else:
                assert 'wizard_pb_email' in str(data)
                flag.touch()
        fields={f['key']:i['type'] for i in page['items'] for f in i['subitems']}
        assert fields['wizard_smtp_password']=='password'
        assert 'wizard_smtp_send' in fields and 'wizard_smtp_from' in fields
    for rev in range(13,29):
        subprocess.run(['scripts/preupgrade'],env=dict(env,SYNOPKG_OLD_PKGVER='5.19.0-%04d'%rev),check=True)
    subprocess.run(['scripts/postinst'],env=env,check=True)
    assert not (v/'called').exists()
    for status in ('92','0'):
        r=subprocess.run(['scripts/postinst'],env=dict(env,wizard_smtp_gmail='true',wizard_smtp_from='example@gmail.com',wizard_smtp_password='abcd efgh ijkl mnop',STATUS=status),capture_output=True)
        assert (r.returncode==0)==(status=='0')
        if status!='0': assert b'SMTP 92' in r.stderr
        assert (v/'called').read_text().strip()=='tested' and b'abcd' not in r.stderr
        (v/'called').unlink()
    assert (v/'settings.json').read_text()=='fixture'
print('SMTP upgrade OK')
