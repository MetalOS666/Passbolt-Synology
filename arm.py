from pathlib import Path
import sys,shutil,hashlib,tarfile,subprocess,tempfile
sys.path.insert(0,'build/tools')
import lief
from prepare import prepare
root=Path('build/sysroot')
stage=Path(tempfile.mkdtemp(dir='build'))
p=stage/'files'
shutil.copytree('payload',p)
prefix='/var/packages/PassboltNative/target'
for d in ['bin','lib','ext','ini']: (p/d).mkdir()
libs={}
for path in root.glob('**/aarch64-linux-gnu/*.so*'):
    elf=lief.ELF.parse(str(path))
    if elf:
        libs[path.name]=path
        for e in elf.dynamic_entries:
            if isinstance(e,lief.ELF.DynamicSharedObject):libs[e.name]=path
needed=set()
def patch(path,dest,exe):
    elf=lief.ELF.parse(str(path))
    assert elf.header.machine_type==lief.ELF.ARCH.AARCH64
    needed.update(elf.libraries)
    if exe: elf.interpreter=prefix+'/lib/ld-linux-aarch64.so.1'
    elf.add(lief.ELF.DynamicEntryRpath(prefix+'/lib'))
    elf.write(str(dest))
    dest.chmod(0o755)
    test=lief.ELF.parse(str(dest))
    assert test.libraries==elf.libraries
    if exe: assert test.interpreter==elf.interpreter
for name in 'bin/php8.2 sbin/php-fpm8.2 sbin/nginx bin/gpg bin/gpgconf bin/gpg-agent bin/gpgv bin/gpg-connect-agent'.split():
    patch(root/'usr'/name,p/'bin'/Path(name).name.replace('8.2',''),True)
for i,name in enumerate('pdo mysqlnd xml dom mbstring bcmath calendar ctype curl exif fileinfo gd gettext gnupg iconv intl ldap mysqli pdo_mysql phar posix simplexml sockets tokenizer xmlreader xmlwriter xsl zip'.split()):
    patch(root/'usr/lib/php/20220829'/(name+'.so'),p/'ext'/(name+'.so'),False)
    (p/'ini'/('%02d-%s.ini'%(i+10,name))).write_text('extension='+name+'.so\n')
needed.add('ld-linux-aarch64.so.1')
while needed:
    name=needed.pop()
    dst=p/'lib'/name
    if dst.exists():continue
    lib=libs[name]
    needed.update(lief.ELF.parse(str(lib)).libraries)
    shutil.copyfile(lib,dst)
    dst.chmod(0o755)
for name in ('fastcgi_params','mime.types'):shutil.copy(root/'etc/nginx'/name,p/name)
(p/'ca-certificates.crt').write_bytes(b'\n'.join(x.read_bytes() for x in sorted(root.glob('usr/share/ca-certificates/mozilla/*.crt'))))
(p/'php.ini').write_text(Path('build.sh').read_text().split('<<INI\n')[1].split('\nINI')[0].replace('$prefix',prefix)+'\n')
print('runtime',p,flush=True)
subprocess.run(['python3','tests/check.py'],check=True)
app=p/'app'
app.mkdir()
subprocess.run(['tar','-xzf','build/passbolt.tar.gz','--strip-components=1','-C',str(app)],check=True)
prepare(app)
shutil.copytree(root/'usr/share/php/passbolt/vendor',app/'vendor')
for path in root.glob('usr/share/doc/*/copyright'):
    dst=p/'licenses'/path.parent.name
    dst.mkdir(parents=True,exist_ok=True)
    shutil.copy(path,dst)
def pack(target,items,mode):
    def clean(f):
        f.uid=f.gid=0
        f.uname=f.gname='root'
        return f
    with tarfile.open(target,mode,format=tarfile.GNU_FORMAT,**({'compresslevel':1} if mode=='w:gz' else {})) as tar:
        for path in items:tar.add(path,arcname=path.name,filter=clean)
tgz=stage/'package.tgz'
pack(tgz,sorted(p.iterdir()),'w:gz')
(stage/'INFO').write_text(Path('INFO').read_text()+'checksum="'+hashlib.md5(tgz.read_bytes()).hexdigest()+'"\n')
out=Path('dist/PassboltNative-5.19.0-0028-rtd1619b.spk')
out.parent.mkdir(exist_ok=True)
ui=stage/'WIZARD_UIFILES'
ui.mkdir()
for item in Path('WIZARD_UIFILES').iterdir():
    if item.suffix=='.sh' or item.name.startswith('uninstall_uifile'):
        shutil.copy2(item,ui/item.name)
pack(out,[stage/'INFO',tgz,Path('scripts'),Path('conf'),ui,Path('PACKAGE_ICON.PNG'),Path('PACKAGE_ICON_256.PNG')],'w')
Path(str(out)+'.sha256').write_text(hashlib.sha256(out.read_bytes()).hexdigest()+'  '+out.name+'\n')
print(out)
