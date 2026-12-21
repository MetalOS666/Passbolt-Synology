from pathlib import Path
import lzma,re,hashlib,subprocess,concurrent.futures,json
base=Path('build')
(base/'debs').mkdir(exist_ok=True,parents=True)
lock=json.loads(Path('arm64.lock.json').read_text())
lock['passbolt-source']=['https://codeload.github.com/passbolt/passbolt_api/tar.gz/refs/tags/v5.19.0','b4a2a0f461f34bad3c0de8b47e39dbae38a4985a329c38b1be29b1eea86649f8']
def fetch(n):
    url,h=lock[n]
    p=base/'passbolt.tar.gz' if n=='passbolt-source' else base/'debs'/(n+'.deb')
    if not p.exists() or hashlib.sha256(p.read_bytes()).hexdigest()!=h:
        subprocess.run(['curl','-fsSL','--retry','2','--max-time','90',url,'-o',str(p)])
    if not p.exists() or hashlib.sha256(p.read_bytes()).hexdigest()!=h: raise RuntimeError(n)
if __name__=='__main__':
    print(len(lock),flush=True)
    with concurrent.futures.ThreadPoolExecutor(8) as pool: list(pool.map(fetch,lock))
