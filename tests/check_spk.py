import sys,tarfile,json,hashlib,io
from pathlib import Path
sys.path.insert(0,'build/tools')
import lief
out=Path('dist/PassboltNative-5.19.0-0028-rtd1619b.spk')
assert hashlib.sha256(out.read_bytes()).hexdigest()==Path(str(out)+'.sha256').read_text().split()[0]
with tarfile.open(out) as spk:
    for icon,size in [('PACKAGE_ICON.PNG',64),('PACKAGE_ICON_256.PNG',256)]:
        png=spk.extractfile(icon).read()
        assert png==Path(icon).read_bytes() and png.startswith(b'\x89PNG')
        assert png[16:24]==size.to_bytes(4,'big')*2
    info=spk.extractfile('INFO').read().decode()
    assert 'displayname="Passbolt"' in info and 'displayname_fre="Passbolt"' in info
    assert 'maintainer="Passbolt, Synology Comunity, Julien ARNOULD"' in info
    assert 'experimental' not in info and 'expérimental' not in info
    data=spk.extractfile('package.tgz').read()
    assert 'arch="rtd1619b"' in info and hashlib.md5(data).hexdigest() in info
    assert 'install_dep_packages="MariaDB10"' in info
    for suffix in ('','_fre','_enu'):
        name='WIZARD_UIFILES/install_uifile'+suffix
        upgrade=name.replace("install_", "upgrade_")
        assert upgrade not in spk.getnames()
        assert spk.getmember(upgrade+'.sh').mode & 0o111
        assert spk.extractfile(upgrade+'.sh').read()==Path(upgrade+'.sh').read_bytes()
        assert name not in spk.getnames()
        assert spk.getmember(name+'.sh').mode & 0o111
        for part in [name+'.sh',name.replace('install_', 'uninstall_')]:
            assert spk.extractfile(part).read()==Path(part).read_bytes()
    for f in Path('scripts').iterdir(): assert spk.getmember(str(f)).mode & 0o111
needed=set()
files=set()
counts=dict(bin=0,lib=0,ext=0)
with tarfile.open(fileobj=io.BytesIO(data),mode='r|gz') as package:
    for m in package:
        files.add(m.name)
        if m.name=='fpm.conf':
            assert b'php_admin_value[session.save_path] = /var/packages/PassboltNative/var/sessions' in package.extractfile(m).read().splitlines()
        if m.name=='run':
            runner=package.extractfile(m).read()
            assert runner.index(b'mkdir -p "$V/sessions"') < runner.index(b'chmod 700 "$V/sessions"') < runner.index(b'php-fpm -D')
        assert m.name not in ('ui/mail.cgi','ui/site.json','smtp-page.php')
        if m.name in ('php.ini','app/config/passbolt.php','setup.php'):
            src=package.extractfile(m).read()
            assert b'/run/mysqld/mysqld10.sock' in src
            if m.name=='setup.php':
                assert src.count(b'mysql:unix_socket=')==2 and b'@@port' not in src
                assert b"@'localhost'" in src
        group=m.name.split('/')[0]
        if group not in counts or not m.isfile():continue
        elf=lief.ELF.parse(package.extractfile(m).read())
        assert elf and elf.header.machine_type==lief.ELF.ARCH.AARCH64,m.name
        counts[group]+=1
        needed.update('lib/'+x for x in elf.libraries)
        if group=='bin':
            assert m.mode & 0o111
            assert elf.interpreter=='/var/packages/PassboltNative/target/lib/ld-linux-aarch64.so.1'
        if group!='lib':
            assert any(isinstance(x,lief.ELF.DynamicEntryRpath) and x.rpath=='/var/packages/PassboltNative/target/lib' for x in elf.dynamic_entries)
assert not needed-files,needed-files
assert set('archive.php lifecycle.php storage.php fpm.conf smtp.php smtp-env.php site.php ui/config ui/index.html ui/launch.js ui/images/app_64.png php.ini app/config/passbolt.php app/vendor/autoload.php app/webroot/index.php app/config/app.php bin/php bin/php-fpm bin/nginx bin/gpg ext/gnupg.so lib/ld-linux-aarch64.so.1 run setup.php'.split())<=files
print('OK',counts,len(files),'entries')
