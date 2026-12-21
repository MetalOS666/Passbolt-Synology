"""Simulate DSM, the Passbolt settings lookup and send_test_email. No network."""
import os, subprocess, tempfile, shutil, json
from pathlib import Path
php=Path(shutil.which('php') or 'build/mac/php').resolve()
with tempfile.TemporaryDirectory() as tmp:
    v=Path(tmp)
    (v/'bin').mkdir()
    (v/'app').mkdir()
    smtp=Path('payload/smtp.php').read_text()
    a=smtp.index('function configuredInDatabase()')
    b=smtp.index("if (($argv[1]??'')==='configured')")
    (v/'smtp.php').write_text(smtp[:a]+"function configuredInDatabase(): bool {return getenv('TEST_DB')==='yes';}\n"+smtp[b:])
    (v/'run').write_text(f'''#!/bin/sh
set -eu
if [ "$1" = install ]; then
    [ -z "${{wizard_smtp_password:-}}" ] || exit 77
    touch ready
    exit 0
fi
[ "$1" = smtp-wizard ]
HOME="$PWD" exec "{php}" -n smtp.php wizard
''')
    (v/'run').chmod(0o755)
    cli=v/'bin/php'
    cli.write_text('''#!/bin/sh
set -eu
[ "$PB_TEST_STDIN" = 1 ]
[ -z "${wizard_smtp_password:-}" ]
cat > "$HOME/request"
if [ -f "$HOME/reject" ]; then
  cat "$HOME/reject" >&2
  echo 'private-test-secret' >&2
  exit 1
fi
''')
    cli.chmod(0o755)
    env=dict(os.environ,SYNOPKG_PKGVAR=tmp,SYNOPKG_PKGDEST=tmp,SYNOPKG_TEMP_LOGFILE=tmp+'/msg',
             wizard_pb_url='https://test.invalid',wizard_pb_dbadminpass='fixture')
    def execute(code,**fields):
        (v/'msg').write_text('')
        e={**env,**{'wizard_smtp_'+k:val for k,val in fields.items()}}
        r=subprocess.run(['scripts/postinst'],env=e,capture_output=True,timeout=10)
        output=(v/'msg').read_bytes()+r.stderr+r.stdout
        assert (r.returncode==0)==(code==0),(code,output)
        if code: assert f'SMTP {code}'.encode() in output,output
        assert b'private-test-secret' not in output
    execute(97)
    execute(97,send='true')
    execute(98,skip='true',host='smtp.example.org')
    assert not (v/'ready').exists()
    execute(0,skip='true')
    assert (v/'ready').exists() and not (v/'request').exists()
    fields={'host':'smtp.example.org','port':'587','password':'private-test-secret','from':'admin@example.org'}
    (v/'ready').unlink()
    execute(0,**fields)
    old=(v/'smtp.json').read_bytes()
    assert json.loads(old)['mode']=='starttls' and (v/'smtp.json').stat().st_mode & 0o777==0o600
    (v/'request').unlink()
    env.update(SYNOPKG_PKG_STATUS='UPGRADE',SYNOPKG_OLD_PKGVER='5.19.0-0026')
    execute(0,auto='true',name='Passbolt',port='587',custom='true')
    assert not (v/'request').exists()
    execute(96,host='smtp.example.org')
    execute(93,**{'from':'user@example.org'})
    execute(94,**{**fields,'password':''})
    env['TEST_DB']='yes'
    execute(91,**fields)
    env.pop('TEST_DB')
    for error,code in [('535 invalid credentials',111),('connection refused',112),('certificate verify failed',113),('other',92)]:
        (v/'reject').write_text(error+'\n')
        execute(code,auto='true',ssl='true',**fields)
        assert (v/'smtp.json').read_bytes()==old and (v/'smtp-result').read_text()==str(code)
    (v/'reject').unlink()
    execute(0,auto='true',ssl='true',**{**fields,'port':'465'})
    assert json.loads((v/'smtp.json').read_bytes())['mode']=='ssl'
    assert (v/'smtp-result').read_text()=='0'
    print('OK 0026 update, fresh install, explicit skip, auto detection, private errors, config retention')
