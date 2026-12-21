from pathlib import Path
import tempfile,subprocess,os
with tempfile.TemporaryDirectory() as d:
    p=Path(d)
    log=p/'msg'
    env=dict(os.environ,SYNOPKG_PKGVAR=d,SYNOPKG_TEMP_LOGFILE=str(log))
    (p/'jwt').mkdir()
    subprocess.run(['scripts/preupgrade'],env=env,check=True)
    key=p/'jwt/.key'
    key.write_text('fixture')
    assert subprocess.run(['scripts/preupgrade'],env=env).returncode==1
    assert key.read_text()=='fixture' and 'PB14' in log.read_text()
    for folder in ['target/app','target/bin','var']:(p/folder).mkdir(parents=True)
    run=Path('payload/run').read_text().replace('/var/packages/PassboltNative',d)
    for cmd,script in {'id':'echo 1000','logger':'exit 0','php':'case "$1" in -n|-r) exit 0;; *) exit "$TEST_STATUS";; esac'}.items():
        f=p/'target/bin'/cmd
        f.write_text('#!/bin/sh\n'+script+'\n')
        f.chmod(0o755)
    for code in range(60,75):
        result=subprocess.run(['sh','-c',run,'run','install'],env=dict(env,TEST_STATUS=str(code)),capture_output=True)
        assert result.returncode==code and 'PB06 - ' in log.read_text() and str(code) in log.read_text()
print('OK 15 diagnostics simulés et protection des clés')
