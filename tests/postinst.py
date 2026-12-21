import os,tempfile,subprocess,json
from pathlib import Path
with tempfile.TemporaryDirectory() as d:
    p=Path(d)
    f=p/'run'
    f.write_text("""#!/bin/sh
set -eu
[ "$1" = install ]
[ -z "${wizard_pb_dbadminpass:-}${wizard_pb_password:-}" ]
[ "$pb_dbadminpass$pb_password" = 'dummy $! &*' ]
[ "$pb_url" = https://test.invalid ]
""")
    f.chmod(0o755)
    for locale in ['','_fre','_enu']:
        pages=json.loads(Path('WIZARD_UIFILES/install_uifile'+locale).read_text())
        secrets=[i['subitems'][0]['key'] for i in pages[2]['items'] if i['type']=='password']
        assert len(secrets)==2
        env=dict(SYNOPKG_PKGDEST=d,SYNOPKG_TEMP_LOGFILE=str(p/'msg'),wizard_pb_url='https://test.invalid',wizard_smtp_skip='true')
        for k in secrets:
            subprocess.run(['scripts/postinst'],env={**env,k:'dummy $! &*'},check=True)
        for k in secrets:
            english=dict(env,wizard_lang_en='true',wizard_en_pb_url='https://test.invalid',
                         wizard_pb_url='unused',wizard_pb_password='unused')
            english[k.replace('wizard_pb_', 'wizard_en_pb_')]='dummy $! &*'
            subprocess.run(['scripts/postinst'],env=english,check=True)
        assert subprocess.run(['scripts/postinst'],env=env).returncode==1
        assert (p/'msg').read_text().startswith('PB15B')
print('OK postinst')
