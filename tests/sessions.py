from pathlib import Path
import tempfile, subprocess, os
with tempfile.TemporaryDirectory() as d:
    p=Path(d)
    for folder in ['target/app','target/bin','var']:(p/folder).mkdir(parents=True)
    v=p/'var'
    (v/'ready').touch()
    for name in ['settings.json','smtp.json']:(v/name).write_text('fixture')
    env=dict(os.environ,SYNOPKG_PKGVAR=str(v),SYNOPKG_PKGDEST=str(p/'target'),wizard_keep='true',SYNOPKG_OLD_PKGVER='5.19.0-0021')
    for s in ['preupgrade','postinst','postupgrade']:
        subprocess.run(['scripts/'+s],env=env,check=True)
    assert (v/'smtp.json').read_text()=='fixture'
    runner=p/'target/run'
    runner.write_text(Path('payload/run').read_text().replace('/var/packages/PassboltNative',d))
    fpm=p/'target/bin/php-fpm'
    fpm.write_text('#!/bin/sh\n[ -w "$HOME/sessions" ] && exit 42\nexit 2\n')
    fpm.chmod(0o755)
    sessions=v/'sessions'
    for i in range(2):
        assert subprocess.run(['sh',runner,'start']).returncode==42
        assert sessions.stat().st_mode & 0o777==0o700
        sessions.chmod(0o755)
    sessions.rmdir()
    sessions.symlink_to(p/'target')
    assert subprocess.run(['sh',runner,'start']).returncode==1
    print('OK 0021 upgrade, SMTP retained, sessions, restart, symlink rejection')
