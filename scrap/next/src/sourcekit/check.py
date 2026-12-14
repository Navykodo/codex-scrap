"""Require the full source manifest in the *actual ISO*, including final read-back."""
from pathlib import Path
import hashlib
import subprocess as sp
import tarfile
import sys
from pack import HERE, plan, require, sha, checksums


def verify_folder(folder):
    rows, _ = plan()
    bundles = {r['bundle'] for r in rows}
    require({p.name for p in folder.iterdir()} == bundles | {'README.md', 'scrap.tar', 'SHA256SUMS'},
            'incomplete or unexpected ISO sources')
    require((folder / 'SHA256SUMS').read_text() == checksums(folder), 'source checksums')
    with tarfile.open(folder / 'scrap.tar', 'r:') as tar:
        for name in ('inputs.tsv','pins.tsv'):
            require(tar.extractfile('scrap/audit/' + name).read() == (HERE / name).read_bytes(), name)
    for name in bundles:
        expected = {r['path']: r['sha256'] for r in rows if r['bundle'] == name}
        with tarfile.open(folder / name, 'r:') as tar:
            for m in tar:
                require(m.isfile() and m.name in expected, m.name)
                h = hashlib.file_digest(tar.extractfile(m), 'sha256').hexdigest()
                require(h == expected.pop(m.name), 'bad source ' + m.name)
        require(not expected, 'missing source in ' + name)
    print(len(rows), 'locked source inputs and supporting files verified', flush=True)


def verify_image(image, folder):
    expected = {'/sources/' + p.name: p for p in folder.iterdir()}
    listing = sp.check_output(['isoinfo', '-R', '-i', image, '-f'], text=True).splitlines()
    require(sorted(n for n in listing if n.startswith('/sources/')) == sorted(expected), 'ISO source directory')
    for name, src in expected.items():
        with sp.Popen(['isoinfo','-R','-i',image,'-x',name], stdout=sp.PIPE) as p:
            got = hashlib.file_digest(p.stdout, 'sha256').hexdigest()
            require(p.wait() == 0 and got == sha(src), 'ISO read-back ' + name)
    print('ISO /sources verified', image.stat().st_size, 'bytes', flush=True)


if __name__ == '__main__':
    image, folder = map(Path, sys.argv[1:])
    verify_folder(folder)
    verify_image(image, folder)
