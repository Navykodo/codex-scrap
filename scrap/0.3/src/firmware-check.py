"""Prove firmware provenance using only the signed Chimera inputs."""
from pathlib import Path
from tempfile import TemporaryDirectory
import csv, hashlib, os, subprocess as sp
root=Path(__file__).resolve().parents[1]
os.chdir(root/'build')
out=root/'release/audit'
rows=list(csv.DictReader((out/'firmware-licenses.tsv').open(),delimiter='\t'))
assert len(rows)==27
with TemporaryDirectory(dir='test') as tmp:
    d=Path(tmp).absolute()
    for name in sorted({r['source_apk'] for r in rows}):
        folder=d/name
        folder.mkdir()
        sp.run(['bin/apk','--keys-dir',Path('bootstrap/etc/apk/keys').absolute(),'extract','--no-chown','--destination',folder,Path('firmware')/name],check=True,stdout=sp.DEVNULL)
        for r in rows:
            if r['source_apk']!=name:continue
            original=(folder/r['path'].lstrip('/')).resolve()
            assert original.is_relative_to(folder)
            assert hashlib.sha256(original.read_bytes()).hexdigest()==r['sha256'],r['path']
            lic=r['license'].split('/usr/share/g15/licenses/')[1]
            assert (Path('fw/usr/share/licenses')/lic).read_bytes()==(Path('profile-audit')/r['license'].lstrip('/')).read_bytes()
        print(name,'OK')
    print('27 file digests and designated license files matched')
