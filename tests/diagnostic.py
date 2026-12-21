import os,subprocess,tempfile
from pathlib import Path
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp)
    for d in ['target/app','target/bin','var']: (root/d).mkdir(parents=True)
    run=Path('payload/run').read_text().replace('/var/packages/PassboltNative',tmp)
    for command,body in [('logger','exit 0'),('php','case "$1" in -n|-r) exit 0;; *) exit 43;; esac'),('id','echo 1000')]:
        f=root/'target/bin'/command
        f.write_text('#!/bin/sh\n'+body+'\n')
        f.chmod(0o755)
    log=root/'msg'
    env=dict(os.environ,SYNOPKG_TEMP_LOGFILE=str(log),pb_password='hidden-test-value')
    for expected in ['PB06-MariaDB (code 43)','PB09-reprise (code 2)']:
        r=subprocess.run(['sh','-c',run,'run','install'],env=env,capture_output=True,text=True)
        assert r.returncode and log.read_text().strip()=='Passbolt '+expected,(r,log.read_text())
        assert 'hidden-test-value' not in r.stderr
        (root/'var/settings.json').touch()
print('OK diagnostic')
