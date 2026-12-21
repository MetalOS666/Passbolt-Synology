from pathlib import Path
import tempfile,subprocess,os,json
for suffix in ('','_fre','_enu'):
    data=json.loads(Path('WIZARD_UIFILES/install_uifile'+suffix).read_text())
    for i in data[2]['items'][-2:]:
        assert i['type']=='password' and i['subitems'][0]['validator']['allowBlank']
code=Path('payload/setup.php').read_text()
assert 'DROP ' not in code and 'ALTER USER' not in code
assert 'ON `$db`.* TO $account' in code and 'WITH GRANT OPTION' not in code
assert '$admin' not in code.split('$config =')[1]
with tempfile.TemporaryDirectory() as d:
    p=Path(d)
    for folder in ['target/app','target/bin','var']:(p/folder).mkdir(parents=True)
    run=Path('payload/run').read_text().replace('/var/packages/PassboltNative',d)
    for cmd,script in {'id':'echo 1000','logger':'exit 0','php':"""
case "$1" in
-n|-r) [ -z "${pb_dbadminpass:-}${pb_password:-}" ] || exit 99 ;;
*) [ "$pb_dbadminpass" = 'dummy$1' ] && [ -z "$pb_password" ] || exit 98
   exit 49 ;;
esac"""}.items():
        f=p/'target/bin'/cmd
        f.write_text('#!/bin/sh\n'+script+'\n')
        f.chmod(0o755)
    r=subprocess.run(['sh','-c',run,'run','install'],capture_output=True,text=True,env=dict(os.environ,pb_dbadminpass='dummy$1'))
    assert r.returncode==49 and 'dummy' not in r.stderr,r
print('OK assistant, SQL static checks, simulated credential handoff')
