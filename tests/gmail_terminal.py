import os,pty,tempfile,subprocess,select,termios
from pathlib import Path
with tempfile.TemporaryDirectory() as d:
    p=Path(d)
    for folder in ['target/app','target/bin','var']:(p/folder).mkdir(parents=True)
    (p/'var/ready').touch()
    (p/'var/settings.json').write_text('fixture')
    env=dict(os.environ,SYNOPKG_PKGVAR=str(p/'var'),SYNOPKG_PKGDEST=str(p/'target'),wizard_keep='true',SYNOPKG_OLD_PKGVER='5.19.0-0015')
    for s in ['preupgrade','postinst','postupgrade']:
        subprocess.run(['scripts/'+s],env=env,check=True)
    for path,body in [('run',Path('payload/run').read_text().replace('/var/packages/PassboltNative',d)),('bin/php','''#!/bin/sh
[ "$gmail_address" = example@gmail.com ] && [ "$gmail_secret" = "abcd efgh ijkl mnop" ]
''')]:
        f=p/'target'/path
        f.write_text(body)
        f.chmod(0o755)
    master,slave=pty.openpty()
    proc=subprocess.Popen([p/'target/run','gmail-config'],stdin=slave,stdout=slave,stderr=slave)
    out=b''
    for marker,answer in [(b'Adresse Gmail',b'example@gmail.com'),(b'application Google',b'abcd efgh ijkl mnop'),(b'Gmail saved',None)]:
        while marker not in out:
            assert select.select([master],[],[],8)[0],out
            out+=os.read(master,4096)
        if answer: os.write(master,answer+b'\n')
    assert proc.wait(timeout=5)==0 and b'abcd' not in out and termios.tcgetattr(slave)[3]&termios.ECHO
    print('OK terminal, mot de passe masqué, mise à jour seule')
    (p/'target/bin/php').write_text("""#!/bin/sh
[ "$wizard_smtp_host:$wizard_smtp_port:$wizard_smtp_ssl" = posteo.de:587:false ] &&
[ "$wizard_smtp_send:$wizard_smtp_custom" = true:true ] &&
[ "$wizard_smtp_password" = 'abcd $! xyz' ] && [ "$wizard_smtp_to" = example@posteo.de ]
""")
    proc=subprocess.Popen([p/'target/run','posteo-config'],stdin=slave,stdout=slave,stderr=slave)
    out=b''
    for marker,answer in [(b'Adresse principale',b'example@posteo.de'),(b'[o/N]',b'o'),(b'Mot de passe',b'abcd $! xyz'),(b'Code SMTP : 0',None)]:
        while marker not in out:
            assert select.select([master],[],[],8)[0],out
            out+=os.read(master,4096)
        if answer: os.write(master,answer+b'\n')
    assert proc.wait(timeout=5)==0 and b'abcd' not in out and termios.tcgetattr(slave)[3]&termios.ECHO
    print('OK Posteo simulé')
