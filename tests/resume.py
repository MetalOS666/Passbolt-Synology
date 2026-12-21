from pathlib import Path
import tempfile,subprocess,os
def simulate(existing):
    temp = tempfile.TemporaryDirectory()
    d = temp.name
    p=Path(d)
    v=p/'var'
    t=p/'target'
    for folder in [v/'gnupg',v/'jwt', t/'app', t/'bin']: folder.mkdir(parents=True)
    env=dict(os.environ,SYNOPKG_PKGVAR=str(v),SYNOPKG_PKGDEST=str(t),SYNOPKG_TEMP_LOGFILE=str(p/'msg'),wizard_resume_fr='true')
    for f in ['private.asc','server.asc','fingerprint','listen.conf','settings.json']:
        (v/f).write_text('fixture')
    (v/'install.log').write_text('The JWT private key could not be created.')
    for f in ['jwt/jwt.key','activation.log','ready']:
        (v/f).write_text('keep')
        assert subprocess.run(['scripts/preupgrade'],env=env).returncode!=0
        assert (v/f).read_text()=='keep'
        (v/f).unlink()
    subprocess.run(['scripts/preupgrade'],env=env,check=True)
    if existing:
        (v/'resume.log').write_text('Journal localisé sans correspondance textuelle.')
        for name in ['jwt.key','jwt.pem']:
            (v/'jwt'/name).write_text('original')
        subprocess.run(['scripts/preupgrade'],env=env,check=True)
    log=v/('resume-jwt.log' if existing else 'resume.log')
    for name,src in [('run',Path('payload/run').read_text().replace('/var/packages/PassboltNative',d)),('bin/id','#!/bin/sh\necho 1000'),('bin/php','''#!/bin/sh
case "$1" in
*/resume.php) exit "${DB_RESULT:-0}";;
-r) test "$OPENSSL_CONF" = "$HOME/../target/openssl.cnf" || test -n "$OPENSSL_CONF";;
bin/cake.php)
    if [ "$3" = create_jwt_keys ]; then
        [ ! -e "$HOME/jwt/jwt.key" ] || exit 99
        echo generated > "$HOME/jwt/jwt.key"
        echo generated > "$HOME/jwt/jwt.pem"
    else
        [ ! -w "$HOME/jwt" ] || exit 98
        echo "$3"
    fi;;
*) exit 99;;
esac''')]:
        (t/name).write_text(src)
        (t/name).chmod(0o755)
    assert subprocess.run(['scripts/postinst'],env=dict(env,DB_RESULT='83')).returncode==83
    assert not log.exists()
    subprocess.run(['scripts/postinst'],env=env,check=True)
    assert (v/'ready').exists() and log.read_text().strip()=='install'
    assert (v/'private.asc').read_text()=='fixture' and (v/'settings.json').read_text()=='fixture'
    assert (v/'jwt').stat().st_mode & 0o777 == 0o500
    for name in ['jwt.key','jwt.pem']:
        key=v/'jwt'/name
        assert key.stat().st_mode & 0o777 == 0o400
        assert key.read_text().strip()==('original' if existing else 'generated')
    (v/'jwt').chmod(0o700)
    temp.cleanup()
simulate(True)
simulate(False)
print('OK reprise simulée')
