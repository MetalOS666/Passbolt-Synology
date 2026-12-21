from pathlib import Path
import tarfile,subprocess,io,hashlib,json,shutil
root=Path('build/sysroot')
for n,(_,sha) in json.loads(Path('arm64.lock.json').read_text()).items():
    deb=Path('build/debs')/(n+'.deb')
    assert hashlib.sha256(deb.read_bytes()).hexdigest()==sha,n
    data=subprocess.check_output(['tar','xOf',str(deb),'data.tar.*'])
    with tarfile.open(fileobj=io.BytesIO(data)) as tar:
        for f in tar:
            if not f.isfile():continue
            path=Path(f.name)
            assert not path.is_absolute() and '..' not in path.parts
            if n=='passbolt' and '/vendor/' not in f.name:continue
            p=root/path
            p.parent.mkdir(exist_ok=True,parents=True)
            p.write_bytes(tar.extractfile(f).read())
            p.chmod(f.mode&0o755)
