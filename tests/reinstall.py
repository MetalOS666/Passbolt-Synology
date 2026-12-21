import os,subprocess,tempfile,json,shutil
from pathlib import Path
php=shutil.which("php") or "build/mac/php"
with tempfile.TemporaryDirectory() as d:
    p=Path(d)
    env=dict(os.environ,SYNOPKG_PKGVAR=d,SYNOPKG_TEMP_LOGFILE=d+'/form',SYNOPKG_PKGDEST=d,SYNOPKG_PKG_STATUS='UPGRADE',SYNOPKG_OLD_PKGVER='5.19.0-0025')
    (p/'run').write_text('#!/bin/sh\n[ "$1" = install ] && [ "$pb_url" = https://passbolt.example.org ] && [ "$pb_port" = 18080 ]\n')
    (p/'run').chmod(0o755)
    for suffix in ['','_fre','_enu']:
        subprocess.run(['scripts/preupgrade'],env=env,check=True)
        subprocess.run(['WIZARD_UIFILES/upgrade_uifile'+suffix+'.sh'],env=env,check=True)
        data=json.loads((p/'form').read_text())
        assert len(data)==4 and data[0]['items'][1]['subitems'][0]['key']=='wizard_pb_url'
        subprocess.run(['scripts/postinst'],env=dict(env,wizard_pb_url='https://passbolt.example.org',wizard_pb_port='18080',wizard_pb_dbadminpass='fixture',wizard_smtp_skip='true'),check=True)
    code=Path('payload/setup.php').read_text().split("$port = port('port');")[0]+'echo $url;'
    for value,expected in [('https://passbolt.example.org','https://passbolt.example.org'),(' HTTPS://Passbolt.example.org/\u00a0','https://passbolt.example.org'),('passbolt.example.org','https://passbolt.example.org'),('https://passbolt.example.org:8443/','https://passbolt.example.org:8443'),('http://host',None),('https://host/auth/login',None),('https://user@host',None),('https://host:99999',None),('',None)]:
        result=subprocess.run([php,'-n'],input=code,text=True,capture_output=True,env=dict(env,pb_url=value))
        assert (result.returncode,result.stdout)==((0,expected) if expected else (60,'')),result
print('OK fresh repair, FR/EN, origin validation')
